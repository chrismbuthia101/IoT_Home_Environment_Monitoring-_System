"""
Devices API endpoints
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.responses import JSONResponse

from ..schemas import Device, DeviceCreate, DeviceUpdate
from ..supabase_writer import SupabaseWriter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/devices", tags=["devices"])

# Dependency to get Supabase writer
async def get_supabase_writer() -> SupabaseWriter:
    """Get Supabase writer instance"""
    from ..aggregator import app
    return app.state.supabase_writer

@router.get("/", response_model=List[Device])
async def get_devices(
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """List all devices with online status"""
    try:
        devices = await supabase_writer.get_devices()
        return devices
    except Exception as e:
        logger.error(f"Error getting devices: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve devices")

@router.get("/{device_id}", response_model=Device)
async def get_device(
    device_id: str = Path(..., description="Device ID"),
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """Get single device detail"""
    try:
        if not supabase_writer or not supabase_writer.connected:
            raise HTTPException(status_code=503, detail="Database not available")
        
        result = await supabase_writer.client.table('devices').select('*').eq('device_id', device_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Device not found")
        
        return result.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting device {device_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve device")

@router.patch("/{device_id}", response_model=Device)
async def update_device(
    device_id: str = Path(..., description="Device ID"),
    device_update: DeviceUpdate = None,
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """Update device description"""
    try:
        if not supabase_writer or not supabase_writer.connected:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Build update data
        update_data = {}
        if device_update.description is not None:
            update_data['description'] = device_update.description
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        result = await supabase_writer.client.table('devices').update(update_data).eq('device_id', device_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Device not found")
        
        return result.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating device {device_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update device")
