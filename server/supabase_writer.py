"""
Supabase Writer - Async batched writes to Supabase database
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any
from collections import deque

try:
    from supabase import AsyncClient, create_async_client
except ImportError:
    AsyncClient = None
    create_async_client = None

from .config import settings

logger = logging.getLogger(__name__)

class SupabaseWriter:
    """Async Supabase client with batched writes"""
    
    def __init__(self):
        self.client: AsyncClient = None
        self.write_queue = deque()
        self.batch_task = None
        self.device_status_task = None
        self.connected = False
        
    async def connect(self):
        """Connect to Supabase"""
        if not create_async_client:
            raise ImportError("supabase package not installed. Install with: pip install supabase")
        
        try:
            self.client = create_async_client(
                settings.supabase_url,
                settings.supabase_key
            )
            
            # Test connection
            result = await self.client.table('devices').select('count').execute()
            self.connected = True
            logger.info("Connected to Supabase")
            
            # Start background tasks
            self.batch_task = asyncio.create_task(self._batch_writer())
            self.device_status_task = asyncio.create_task(self._device_status_updater())
            
        except Exception as e:
            logger.error(f"Failed to connect to Supabase: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from Supabase"""
        if self.batch_task:
            self.batch_task.cancel()
            try:
                await self.batch_task
            except asyncio.CancelledError:
                pass
        
        if self.device_status_task:
            self.device_status_task.cancel()
            try:
                await self.device_status_task
            except asyncio.CancelledError:
                pass
        
        if self.client:
            await self.client.aclose()
        
        self.connected = False
        logger.info("Disconnected from Supabase")
    
    async def write_reading(self, reading_data: Dict[str, Any]):
        """Queue a reading for batched write"""
        try:
            # Validate reading data
            reading = SensorReadingCreate(**reading_data)
            
            # Add to queue
            self.write_queue.append(reading_data)
            
            # Update device status immediately
            await self._update_device_status(reading_data['device_id'], reading_data['room'])
            
            logger.debug(f"Queued reading for {reading_data['room']}/{reading_data['sensor_type']}")
            
        except Exception as e:
            logger.error(f"Failed to queue reading: {e}")
    
    async def _batch_writer(self):
        """Background task for batched writes"""
        while True:
            try:
                await asyncio.sleep(settings.writer_batch_window_ms / 1000)
                
                if self.write_queue:
                    # Get batch of readings
                    batch = []
                    while self.write_queue and len(batch) < 100:  # Max batch size
                        batch.append(self.write_queue.popleft())
                    
                    if batch:
                        await self._write_batch(batch)
                        
            except asyncio.CancelledError:
                # Flush remaining queue before exit
                if self.write_queue:
                    batch = list(self.write_queue)
                    self.write_queue.clear()
                    await self._write_batch(batch)
                break
            except Exception as e:
                logger.error(f"Error in batch writer: {e}")
    
    async def _write_batch(self, batch: List[Dict[str, Any]]):
        """Write a batch of readings to Supabase"""
        try:
            # Convert to Supabase format
            readings_data = []
            for reading in batch:
                readings_data.append({
                    'device_id': reading['device_id'],
                    'room': reading['room'],
                    'sensor_type': reading['sensor_type'],
                    'value': reading['value'],
                    'timestamp': reading['timestamp'],
                    'sequence': reading.get('sequence')
                })
            
            # Batch insert
            result = await self.client.table('sensor_readings').insert(readings_data).execute()
            
            if result.data:
                logger.debug(f"Wrote {len(batch)} readings to Supabase")
            else:
                logger.error(f"Failed to write batch: {result}")
                
        except Exception as e:
            logger.error(f"Error writing batch to Supabase: {e}")
    
    async def _update_device_status(self, device_id: str, room: str):
        """Update device last_seen and online status"""
        try:
            await self.client.table('devices').upsert({
                'device_id': device_id,
                'room': room,
                'last_seen': datetime.now(timezone.utc).isoformat(),
                'is_online': True
            }).execute()
            
        except Exception as e:
            logger.error(f"Error updating device status for {device_id}: {e}")
    
    async def _device_status_updater(self):
        """Background task to mark devices as offline if not seen recently"""
        while True:
            try:
                await asyncio.sleep(15)  # Check every 15 seconds
                
                # Get all devices
                result = await self.client.table('devices').select('device_id, last_seen').execute()
                
                if result.data:
                    cutoff_time = datetime.now(timezone.utc).timestamp() - settings.writer_device_offline_timeout_seconds
                    
                    for device in result.data:
                        if device['last_seen']:
                            last_seen = datetime.fromisoformat(device['last_seen'].replace('Z', '+00:00')).timestamp()
                            
                            if last_seen < cutoff_time:
                                # Mark as offline
                                await self.client.table('devices').update({
                                    'is_online': False
                                }).eq('device_id', device['device_id']).execute()
                                
                                logger.debug(f"Marked device {device['device_id']} as offline")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in device status updater: {e}")
    
    async def get_latest_readings(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """Get latest reading per sensor_type per room"""
        try:
            # Use a window function to get latest readings
            result = await self.client.rpc(
                'get_latest_readings',
                {}
            ).execute()
            
            return result.data or {}
            
        except Exception as e:
            logger.error(f"Error getting latest readings: {e}")
            return {}
    
    async def get_readings(self, room: str = None, sensor_type: str = None, 
                          from_time: datetime = None, to_time: datetime = None,
                          limit: int = 100, page: int = 1) -> Dict[str, Any]:
        """Get readings with filtering and pagination"""
        try:
            query = self.client.table('sensor_readings').select('*')
            
            # Apply filters
            if room:
                query = query.eq('room', room)
            if sensor_type:
                query = query.eq('sensor_type', sensor_type)
            if from_time:
                query = query.gte('timestamp', from_time.isoformat())
            if to_time:
                query = query.lte('timestamp', to_time.isoformat())
            
            # Order and paginate
            query = query.order('timestamp', desc=True).range(
                (page - 1) * limit, page * limit - 1
            )
            
            result = await query.execute()
            
            # Get total count
            count_query = self.client.table('sensor_readings').select('count', count='exact')
            if room:
                count_query = count_query.eq('room', room)
            if sensor_type:
                count_query = count_query.eq('sensor_type', sensor_type)
            if from_time:
                count_query = count_query.gte('timestamp', from_time.isoformat())
            if to_time:
                count_query = count_query.lte('timestamp', to_time.isoformat())
            
            count_result = await count_query.execute()
            total = count_result.count or 0
            
            return {
                'data': result.data or [],
                'total': total,
                'page': page,
                'limit': limit
            }
            
        except Exception as e:
            logger.error(f"Error getting readings: {e}")
            return {'data': [], 'total': 0, 'page': page, 'limit': limit}
    
    async def get_devices(self) -> List[Dict[str, Any]]:
        """Get all devices with status"""
        try:
            result = await self.client.table('devices').select('*').execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Error getting devices: {e}")
            return []
