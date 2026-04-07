"""
Edge Publisher - Collects sensor data and publishes to MQTT
Handles buffering for offline scenarios and manages sensor lifecycle
"""

import asyncio
import json
import logging
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List

import yaml
import paho.mqtt.client as mqtt
from sensors import HumiditySensor, TemperatureSensor, MotionSensor, AirQualitySensor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EdgeBuffer:
    """SQLite buffer for storing sensor data when offline"""
    
    def __init__(self, db_path: str, max_rows: int = 50000):
        self.db_path = Path(db_path)
        self.max_rows = max_rows
        self.init_db()
    
    def init_db(self):
        """Initialize SQLite database for buffering"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sensor_buffer (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    room TEXT NOT NULL,
                    sensor_type TEXT NOT NULL,
                    data JSON NOT NULL,
                    timestamp TEXT NOT NULL,
                    published BOOLEAN DEFAULT FALSE
                )
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_buffer_published 
                ON sensor_buffer(published, timestamp)
            ''')
            conn.commit()
    
    def store(self, device_id: str, room: str, sensor_type: str, data: Dict[str, Any]):
        """Store sensor reading in buffer"""
        timestamp = datetime.now(timezone.utc).isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO sensor_buffer 
                (device_id, room, sensor_type, data, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (device_id, room, sensor_type, json.dumps(data), timestamp))
            conn.commit()
            
            # Clean up old published records if we exceed max rows
            conn.execute('''
                DELETE FROM sensor_buffer 
                WHERE published = TRUE 
                AND id NOT IN (
                    SELECT id FROM sensor_buffer 
                    WHERE published = TRUE 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                )
            ''', (self.max_rows,))
            conn.commit()
    
    def get_unpublished(self, limit: int = 100) -> List[Dict]:
        """Get unpublished sensor readings"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute('''
                SELECT * FROM sensor_buffer 
                WHERE published = FALSE 
                ORDER BY timestamp 
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_published(self, ids: List[int]):
        """Mark readings as published"""
        if not ids:
            return
            
        with sqlite3.connect(self.db_path) as conn:
            placeholders = ','.join('?' * len(ids))
            conn.execute(f'''
                UPDATE sensor_buffer 
                SET published = TRUE 
                WHERE id IN ({placeholders})
            ''', ids)
            conn.commit()


class EdgePublisher:
    """Main edge publisher class"""
    
    def __init__(self, config_path: str):
        self.config = self.load_config(config_path)
        self.buffer = EdgeBuffer(
            self.config['edge']['buffer']['db_path'],
            self.config['edge']['buffer']['max_unpublished_rows']
        )
        
        # MQTT setup
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.on_connect = self.on_mqtt_connect
        self.mqtt_client.on_disconnect = self.on_mqtt_disconnect
        self.mqtt_client.on_publish = self.on_mqtt_publish
        
        # Initialize sensors
        self.sensors = {}
        self.init_sensors()
        
        # State
        self.running = False
        self.mqtt_connected = False
        
    def load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def init_sensors(self):
        """Initialize sensors based on configuration"""
        for room, room_config in self.config.get('sensors', {}).items():
            device_id = f"edge-{room}"
            self.sensors[room] = {}
            
            if room_config.get('humidity', {}).get('enabled', False):
                thresholds = room_config['humidity'].get('thresholds', {})
                self.sensors[room]['humidity'] = HumiditySensor(
                    device_id=device_id,
                    room=room,
                    low_threshold=thresholds.get('low', 30),
                    high_threshold=thresholds.get('high', 70)
                )
            
            if room_config.get('temperature', {}).get('enabled', False):
                self.sensors[room]['temperature'] = TemperatureSensor(
                    device_id=device_id,
                    room=room
                )
            
            if room_config.get('motion', {}).get('enabled', False):
                motion_config = room_config['motion']
                self.sensors[room]['motion'] = MotionSensor(
                    device_id=device_id,
                    room=room,
                    detection_window=motion_config.get('detection_window_seconds', 30),
                    trigger_probability=motion_config.get('trigger_probability', 0.15)
                )
            
            if room_config.get('air_quality', {}).get('enabled', False):
                air_config = room_config['air_quality']
                co2_thresholds = air_config.get('ventilation', {}).get('co2_thresholds', {})
                self.sensors[room]['air_quality'] = AirQualitySensor(
                    device_id=device_id,
                    room=room,
                    co2_high_threshold=co2_thresholds.get('high', 1000),
                    co2_low_threshold=co2_thresholds.get('low', 600)
                )
    
    def on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            logger.info("Connected to MQTT broker")
            self.mqtt_connected = True
        else:
            logger.error(f"Failed to connect to MQTT broker: {rc}")
            self.mqtt_connected = False
    
    def on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        logger.warning(f"Disconnected from MQTT broker: {rc}")
        self.mqtt_connected = False
    
    def on_mqtt_publish(self, client, userdata, mid):
        """MQTT publish callback"""
        logger.debug(f"Message {mid} published")
    
    async def connect_mqtt(self):
        """Connect to MQTT broker with retry logic"""
        mqtt_config = self.config['edge']['mqtt']
        
        # Set authentication if available
        username = self.config.get('mqtt_username')
        password = self.config.get('mqtt_password')
        if username and password:
            self.mqtt_client.username_pw_set(username, password)
        
        while self.running:
            try:
                self.mqtt_client.connect(
                    mqtt_config['host'],
                    mqtt_config['port'],
                    mqtt_config.get('keepalive', 60)
                )
                self.mqtt_client.loop_start()
                break
            except Exception as e:
                logger.error(f"Failed to connect to MQTT: {e}")
                await asyncio.sleep(5)
    
    async def collect_and_publish(self):
        """Collect sensor data and publish to MQTT"""
        while self.running:
            try:
                # Collect data from all sensors
                for room, room_sensors in self.sensors.items():
                    for sensor_type, sensor in room_sensors.items():
                        try:
                            data = sensor.get_reading()
                            if data:
                                # Store in buffer
                                self.buffer.store(
                                    device_id=data['device_id'],
                                    room=room,
                                    sensor_type=sensor_type,
                                    data=data
                                )
                                
                                # Try to publish immediately if connected
                                if self.mqtt_connected:
                                    await self.publish_reading(data)
                        except Exception as e:
                            logger.error(f"Error reading {sensor_type} in {room}: {e}")
                
                # Try to publish buffered data
                await self.publish_buffered_data()
                
                # Wait for next collection cycle
                await asyncio.sleep(self.config['edge']['publish_interval_seconds'])
                
            except Exception as e:
                logger.error(f"Error in collection loop: {e}")
                await asyncio.sleep(5)
    
    async def publish_reading(self, reading: Dict[str, Any]):
        """Publish a single reading to MQTT"""
        topic = f"sensors/{reading['room']}/{reading['sensor_type']}"
        payload = json.dumps(reading)
        
        try:
            result = self.mqtt_client.publish(
                topic, 
                payload,
                qos=self.config['edge']['mqtt'].get('qos', 1)
            )
            logger.debug(f"Published to {topic}: {reading}")
            return result.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            logger.error(f"Failed to publish to {topic}: {e}")
            return False
    
    async def publish_buffered_data(self):
        """Publish buffered sensor data"""
        if not self.mqtt_connected:
            return
        
        # Get unpublished readings
        unpublished = self.buffer.get_unpublished()
        if not unpublished:
            return
        
        logger.info(f"Publishing {len(unpublished)} buffered readings")
        
        published_ids = []
        for row in unpublished:
            try:
                reading = {
                    'device_id': row['device_id'],
                    'room': row['room'],
                    'sensor_type': row['sensor_type'],
                    **json.loads(row['data'])
                }
                
                if await self.publish_reading(reading):
                    published_ids.append(row['id'])
                    
            except Exception as e:
                logger.error(f"Failed to publish buffered reading {row['id']}: {e}")
        
        # Mark successfully published readings
        if published_ids:
            self.buffer.mark_published(published_ids)
            logger.info(f"Marked {len(published_ids)} readings as published")
    
    async def run(self):
        """Main run loop"""
        self.running = True
        logger.info("Starting Edge Publisher")
        
        # Start MQTT connection
        mqtt_task = asyncio.create_task(self.connect_mqtt())
        
        # Start collection loop
        collection_task = asyncio.create_task(self.collect_and_publish())
        
        try:
            await asyncio.gather(mqtt_task, collection_task)
        except KeyboardInterrupt:
            logger.info("Shutting down Edge Publisher")
        finally:
            self.running = False
            if self.mqtt_connected:
                self.mqtt_client.loop_stop()
                self.mqtt_client.disconnect()


async def main():
    """Main entry point"""
    import os
    
    config_path = os.getenv('CONFIG_PATH', 'config/production.yaml')
    publisher = EdgePublisher(config_path)
    await publisher.run()


if __name__ == "__main__":
    asyncio.run(main())
