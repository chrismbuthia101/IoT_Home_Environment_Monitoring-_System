"""
FastAPI Aggregator - Main application that combines MQTT subscriber, Supabase writer, and alert engine
"""

import asyncio
import logging
import signal
import time
from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from server.config import settings
from server.schemas import HealthResponse, WebSocketMessage
from server.mqtt_subscriber import MQTTSubscriber
from server.supabase_writer import SupabaseWriter
from server.alert_engine import AlertEngine

# Import API routers
from server.api import readings, devices, alerts, controls

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="IoT Home Monitoring API",
    description="Multi-sensor IoT home monitoring system with MQTT and Supabase",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(readings.router)
app.include_router(devices.router)
app.include_router(alerts.router)
app.include_router(controls.router)

# Global state
app.state.start_time = time.time()
app.state.mqtt_subscriber = None
app.state.supabase_writer = None
app.state.alert_engine = None
app.state.websocket_connections = set()

@app.on_event("startup")
async def startup_event():
    """Initialize all components on startup"""
    logger.info("Starting IoT Home Monitoring API...")
    
    try:
        # Initialize Supabase writer
        supabase_writer = SupabaseWriter()
        await supabase_writer.connect()
        app.state.supabase_writer = supabase_writer
        
        # Initialize alert engine
        alert_engine = AlertEngine()
        alert_engine.set_supabase_writer(supabase_writer)
        app.state.alert_engine = alert_engine
        
        # Start alert engine cache cleanup task
        asyncio.create_task(alert_engine.start_cache_cleanup_task())
        
        # Initialize MQTT subscriber
        mqtt_subscriber = MQTTSubscriber(supabase_writer, alert_engine)
        app.state.mqtt_subscriber = mqtt_subscriber
        
        # Start MQTT subscriber in background
        asyncio.create_task(mqtt_subscriber.start())
        
        logger.info("All components initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Clean shutdown of all components"""
    logger.info("Shutting down IoT Home Monitoring API...")
    
    try:
        # Close all WebSocket connections
        for websocket in app.state.websocket_connections:
            try:
                await websocket.close()
            except:
                pass
        app.state.websocket_connections.clear()
        
        # Stop MQTT subscriber
        if app.state.mqtt_subscriber:
            await app.state.mqtt_subscriber.stop()
        
        # Disconnect Supabase writer
        if app.state.supabase_writer:
            await app.state.supabase_writer.disconnect()
        
        logger.info("Shutdown complete")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    uptime = time.time() - app.state.start_time
    
    mqtt_connected = False
    if app.state.mqtt_subscriber:
        mqtt_connected = app.state.mqtt_subscriber.connected
    
    database_connected = False
    if app.state.supabase_writer:
        database_connected = app.state.supabase_writer.connected
    
    status = "healthy" if mqtt_connected and database_connected else "degraded"
    
    return HealthResponse(
        status=status,
        mqtt_connected=mqtt_connected,
        database_connected=database_connected,
        uptime_seconds=uptime
    )

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "IoT Home Monitoring API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for live data streaming"""
    await websocket.accept()
    app.state.websocket_connections.add(websocket)
    
    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connection",
            "data": {"status": "connected", "timestamp": datetime.now(timezone.utc).isoformat()}
        })
        
        # Keep connection alive with ping/pong
        while True:
            try:
                # Wait for client message or timeout
                message = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                
                # Handle client messages (could be subscription requests, etc.)
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "data": {"timestamp": datetime.now(timezone.utc).isoformat()}
                    })
                
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({
                    "type": "ping",
                    "data": {"timestamp": datetime.now(timezone.utc).isoformat()}
                })
                
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        app.state.websocket_connections.discard(websocket)

async def broadcast_to_websockets(message: Dict[str, Any]):
    """Broadcast message to all connected WebSocket clients"""
    if not app.state.websocket_connections:
        return
    
    disconnected = set()
    
    for websocket in app.state.websocket_connections:
        try:
            await websocket.send_json(message)
        except:
            disconnected.add(websocket)
    
    # Remove disconnected clients
    app.state.websocket_connections -= disconnected

# Override the alert engine to broadcast alerts via WebSocket
class WebSocketAlertEngine(AlertEngine):
    """Alert engine that also broadcasts via WebSocket"""
    
    def set_fastapi_app(self, fastapi_app):
        """Set reference to FastAPI app for WebSocket broadcasting"""
        self.fastapi_app = fastapi_app
    
    async def trigger_alert(self, rule, reading_data, dedup_key):
        """Trigger alert and broadcast via WebSocket"""
        await super().trigger_alert(rule, reading_data, dedup_key)
        
        # Broadcast alert via WebSocket
        if hasattr(self, 'fastapi_app'):
            try:
                value_data = reading_data['value']
                field_value = value_data.get(rule.field, 'N/A')
                
                message = rule.message_template.format(
                    room=reading_data['room'],
                    sensor_type=reading_data['sensor_type'],
                    value=field_value,
                    threshold=rule.threshold
                )
                
                alert_message = {
                    "type": "alert",
                    "data": {
                        "room": reading_data['room'],
                        "sensor_type": reading_data['sensor_type'],
                        "message": message,
                        "value": reading_data['value'],
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                }
                
                await broadcast_to_websockets(alert_message)
                
            except Exception as e:
                logger.error(f"Error broadcasting alert via WebSocket: {e}")

# Monkey patch the alert engine in the app
async def setup_websocket_alerts():
    """Setup WebSocket alert broadcasting"""
    if app.state.alert_engine and hasattr(app.state.alert_engine, 'trigger_alert'):
        # Create enhanced alert engine
        enhanced_engine = WebSocketAlertEngine()
        enhanced_engine.set_supabase_writer(app.state.supabase_writer)
        enhanced_engine.set_fastapi_app(app)
        
        # Copy state from original engine
        enhanced_engine.rules_cache = app.state.alert_engine.rules_cache
        enhanced_engine.deduplication_cache = app.state.alert_engine.deduplication_cache
        
        app.state.alert_engine = enhanced_engine

# Setup WebSocket alerts after startup
@app.on_event("startup")
async def setup_websocket_alerts_startup():
    await setup_websocket_alerts()

# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        # The shutdown will be handled by the FastAPI shutdown event
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Run the server
    uvicorn.run(
        "server.aggregator:app",
        host="0.0.0.0",
        port=settings.api_port,
        reload=False,
        log_level=settings.log_level.lower()
    )
