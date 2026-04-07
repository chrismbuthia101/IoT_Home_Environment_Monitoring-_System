"""
Alert Engine - Evaluates sensor readings against alert rules and triggers alerts
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from .config import settings
from .schemas import AlertCreate, AlertRule

logger = logging.getLogger(__name__)

class AlertEngine:
    """Evaluates sensor readings and triggers alerts based on rules"""
    
    def __init__(self):
        self.rules_cache: Dict[str, List[AlertRule]] = {}
        self.deduplication_cache: Dict[str, datetime] = {}
        self.cache_last_update: datetime = None
        self.supabase_writer = None  # Will be set by aggregator
    
    def set_supabase_writer(self, supabase_writer):
        """Set reference to Supabase writer for database operations"""
        self.supabase_writer = supabase_writer
    
    async def evaluate(self, reading_data: Dict[str, Any]):
        """Evaluate a reading against alert rules"""
        try:
            room = reading_data['room']
            sensor_type = reading_data['sensor_type']
            
            # Get relevant rules
            rules = await self.get_rules_for_room_sensor(room, sensor_type)
            
            if not rules:
                return
            
            # Evaluate each rule
            for rule in rules:
                if not rule.enabled:
                    continue
                
                # Check deduplication
                dedup_key = f"{rule.id}_{reading_data['device_id']}"
                if self.is_deduplicated(dedup_key):
                    continue
                
                # Evaluate condition
                if await self.evaluate_rule(rule, reading_data):
                    await self.trigger_alert(rule, reading_data, dedup_key)
                    
        except Exception as e:
            logger.error(f"Error evaluating reading for alerts: {e}")
    
    async def get_rules_for_room_sensor(self, room: str, sensor_type: str) -> List[AlertRule]:
        """Get alert rules for a specific room and sensor type"""
        try:
            # Check cache
            cache_key = f"{room}_{sensor_type}"
            now = datetime.now(timezone.utc)
            
            if (self.cache_last_update and 
                (now - self.cache_last_update).total_seconds() < settings.alert_rule_cache_ttl_seconds and
                cache_key in self.rules_cache):
                return self.rules_cache[cache_key]
            
            # Fetch from database
            if not self.supabase_writer or not self.supabase_writer.connected:
                logger.warning("Supabase writer not connected, using empty rules cache")
                return []
            
            result = await self.supabase_writer.client.table('alert_rules').select('*').eq('room', room).eq('sensor_type', sensor_type).eq('enabled', True).execute()
            
            rules = [AlertRule(**rule_data) for rule_data in result.data or []]
            
            # Update cache
            self.rules_cache[cache_key] = rules
            self.cache_last_update = now
            
            return rules
            
        except Exception as e:
            logger.error(f"Error getting alert rules for {room}/{sensor_type}: {e}")
            return []
    
    def is_deduplicated(self, dedup_key: str) -> bool:
        """Check if alert should be deduplicated (recently fired)"""
        try:
            if dedup_key in self.deduplication_cache:
                time_since_last = (datetime.now(timezone.utc) - self.deduplication_cache[dedup_key]).total_seconds()
                return time_since_last < settings.alert_deduplication_window_seconds
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking deduplication: {e}")
            return False
    
    async def evaluate_rule(self, rule: AlertRule, reading_data: Dict[str, Any]) -> bool:
        """Evaluate a single rule against a reading"""
        try:
            # Extract the field value from the reading
            value_data = reading_data['value']
            
            if rule.field not in value_data:
                logger.warning(f"Field '{rule.field}' not found in reading value for {reading_data['room']}/{reading_data['sensor_type']}")
                return False
            
            field_value = float(value_data[rule.field])
            threshold = float(rule.threshold)
            
            # Evaluate condition
            if rule.condition == 'gt':
                return field_value > threshold
            elif rule.condition == 'lt':
                return field_value < threshold
            elif rule.condition == 'eq':
                return abs(field_value - threshold) < 0.001  # Small tolerance for float comparison
            else:
                logger.warning(f"Unknown condition '{rule.condition}' in rule {rule.id}")
                return False
                
        except (ValueError, TypeError) as e:
            logger.error(f"Error evaluating rule {rule.id}: {e}")
            return False
    
    async def trigger_alert(self, rule: AlertRule, reading_data: Dict[str, Any], dedup_key: str):
        """Trigger an alert"""
        try:
            # Format message
            value_data = reading_data['value']
            field_value = value_data.get(rule.field, 'N/A')
            
            message = rule.message_template.format(
                room=reading_data['room'],
                sensor_type=reading_data['sensor_type'],
                value=field_value,
                threshold=rule.threshold
            )
            
            # Create alert
            alert_data = AlertCreate(
                rule_id=rule.id,
                reading_id=reading_data.get('id'),  # Will be available after database write
                room=reading_data['room'],
                sensor_type=reading_data['sensor_type'],
                message=message,
                value=reading_data['value']
            )
            
            # Write to database
            if self.supabase_writer and self.supabase_writer.connected:
                await self.supabase_writer.client.table('alerts').insert({
                    'rule_id': alert_data.rule_id,
                    'reading_id': alert_data.reading_id,
                    'room': alert_data.room,
                    'sensor_type': alert_data.sensor_type,
                    'message': alert_data.message,
                    'value': alert_data.value
                }).execute()
            
            # Update deduplication cache
            self.deduplication_cache[dedup_key] = datetime.now(timezone.utc)
            
            # Log alert
            logger.warning(f"Alert triggered: {message}")
            
        except Exception as e:
            logger.error(f"Error triggering alert: {e}")
    
    async def acknowledge_alert(self, alert_id: int) -> bool:
        """Acknowledge an alert"""
        try:
            if not self.supabase_writer or not self.supabase_writer.connected:
                return False
            
            result = await self.supabase_writer.client.table('alerts').update({
                'acknowledged': True
            }).eq('id', alert_id).execute()
            
            if result.data:
                logger.info(f"Alert {alert_id} acknowledged")
                return True
            else:
                logger.warning(f"Alert {alert_id} not found")
                return False
                
        except Exception as e:
            logger.error(f"Error acknowledging alert {alert_id}: {e}")
            return False
    
    async def get_alerts(self, acknowledged: Optional[bool] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Get alerts with optional filtering"""
        try:
            if not self.supabase_writer or not self.supabase_writer.connected:
                return []
            
            query = self.supabase_writer.client.table('alerts').select('*').order('triggered_at', desc=True).limit(limit)
            
            if acknowledged is not None:
                query = query.eq('acknowledged', acknowledged)
            
            result = await query.execute()
            return result.data or []
            
        except Exception as e:
            logger.error(f"Error getting alerts: {e}")
            return []
    
    async def cleanup_cache(self):
        """Clean up old deduplication entries"""
        try:
            now = datetime.now(timezone.utc)
            cutoff = now.timestamp() - settings.alert_deduplication_window_seconds
            
            keys_to_remove = []
            for key, timestamp in self.deduplication_cache.items():
                if timestamp.timestamp() < cutoff:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.deduplication_cache[key]
            
            if keys_to_remove:
                logger.debug(f"Cleaned up {len(keys_to_remove)} deduplication cache entries")
                
        except Exception as e:
            logger.error(f"Error cleaning up alert cache: {e}")
    
    async def start_cache_cleanup_task(self):
        """Start background task for cache cleanup"""
        while True:
            try:
                await asyncio.sleep(300)  # Clean up every 5 minutes
                await self.cleanup_cache()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cache cleanup task: {e}")
