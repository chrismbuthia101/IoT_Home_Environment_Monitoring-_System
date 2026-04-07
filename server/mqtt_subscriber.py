"""
MQTT Subscriber - Subscribes to MQTT topics and handles incoming messages
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Callable

try:
    import aiomqtt
except ImportError:
    # Fallback to paho-mqtt for compatibility
    import paho.mqtt.client as mqtt
    aiomqtt = None

from .config import settings
from .supabase_writer import SupabaseWriter
from .alert_engine import AlertEngine

logger = logging.getLogger(__name__)

class MQTTSubscriber:
    """MQTT client for subscribing to sensor data"""
    
    def __init__(self, supabase_writer: SupabaseWriter, alert_engine: AlertEngine):
        self.supabase_writer = supabase_writer
        self.alert_engine = alert_engine
        self.client = None
        self.connected = False
        self.reconnect_delay = 1
        self.max_reconnect_delay = 60
        
    async def connect(self):
        """Connect to MQTT broker with reconnection logic"""
        while True:
            try:
                if aiomqtt:
                    await self._connect_aiomqtt()
                else:
                    await self._connect_paho()
                
                # If we get here, connection was successful
                self.connected = True
                self.reconnect_delay = 1
                logger.info(f"Connected to MQTT broker at {settings.mqtt_host}:{settings.mqtt_port}")
                break
                
            except Exception as e:
                logger.error(f"Failed to connect to MQTT broker: {e}")
                self.connected = False
                
                # Exponential backoff
                await asyncio.sleep(self.reconnect_delay)
                self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
    
    async def _connect_aiomqtt(self):
        """Connect using aiomqtt (async)"""
        client_kwargs = {
            "hostname": settings.mqtt_host,
            "port": settings.mqtt_port,
            "keepalive": settings.mqtt_keepalive,
            "client_id": "server-subscriber"
        }
        
        # Add authentication if configured
        if settings.mqtt_username and settings.mqtt_password:
            client_kwargs["username"] = settings.mqtt_username
            client_kwargs["password"] = settings.mqtt_password
        
        self.client = aiomqtt.Client(**client_kwargs)
        
        async with self.client:
            await self.client.subscribe("sensors/#", qos=settings.mqtt_qos)
            
            async for message in self.client.messages:
                await self.handle_message(message.topic.value, message.payload.decode())
    
    async def _connect_paho(self):
        """Connect using paho-mqtt (sync wrapper)"""
        loop = asyncio.get_event_loop()
        
        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                logger.info("Paho MQTT client connected")
                client.subscribe("sensors/#", qos=settings.mqtt_qos)
            else:
                logger.error(f"Paho MQTT client failed to connect: {rc}")
        
        def on_message(client, userdata, msg):
            asyncio.create_task(self.handle_message(msg.topic, msg.payload.decode()))
        
        def on_disconnect(client, userdata, rc):
            if rc != 0:
                logger.warning(f"Paho MQTT client disconnected: {rc}")
            self.connected = False
        
        self.client = mqtt.Client(client_id="server-subscriber")
        
        # Add authentication if configured
        if settings.mqtt_username and settings.mqtt_password:
            self.client.username_pw_set(settings.mqtt_username, settings.mqtt_password)
        
        self.client.on_connect = on_connect
        self.client.on_message = on_message
        self.client.on_disconnect = on_disconnect
        
        # Connect in thread pool to avoid blocking
        await loop.run_in_executor(None, self.client.connect, settings.mqtt_host, settings.mqtt_port, 60)
        
        # Start network loop in background
        self.client.loop_start()
        
        # Keep connection alive
        while self.connected:
            await asyncio.sleep(1)
    
    async def handle_message(self, topic: str, payload: str):
        """Handle incoming MQTT message"""
        try:
            logger.debug(f"Received message on topic {topic}")
            
            # Parse JSON payload
            data = json.loads(payload)
            
            # Validate message structure
            if not self.validate_message(data):
                logger.error(f"Invalid message structure on topic {topic}: {data}")
                return
            
            # Add to Supabase writer queue
            await self.supabase_writer.write_reading(data)
            
            # Evaluate for alerts
            await self.alert_engine.evaluate(data)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON payload on topic {topic}: {e}")
        except Exception as e:
            logger.error(f"Error handling message on topic {topic}: {e}")
    
    def validate_message(self, data: Dict[str, Any]) -> bool:
        """Validate incoming message structure"""
        required_fields = ['device_id', 'room', 'sensor_type', 'value', 'timestamp']
        
        for field in required_fields:
            if field not in data:
                return False
        
        # Validate timestamp format
        try:
            datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return False
        
        return True
    
    async def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            if aiomqtt:
                # aiomqtt handles cleanup automatically
                pass
            else:
                self.client.loop_stop()
                self.client.disconnect()
        
        self.connected = False
        logger.info("Disconnected from MQTT broker")
    
    async def start(self):
        """Start the MQTT subscriber"""
        logger.info("Starting MQTT subscriber...")
        await self.connect()
    
    async def stop(self):
        """Stop the MQTT subscriber"""
        logger.info("Stopping MQTT subscriber...")
        await self.disconnect()
