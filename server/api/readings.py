"""
Readings API endpoints
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from ..schemas import ReadingsResponse, LatestReadingsResponse, ReadingStats
from ..supabase_writer import SupabaseWriter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/readings", tags=["readings"])

# Dependency to get Supabase writer
async def get_supabase_writer() -> SupabaseWriter:
    """Get Supabase writer instance"""
    # This will be injected by the main app
    from ..aggregator import app
    return app.state.supabase_writer

@router.get("/", response_model=ReadingsResponse)
async def get_readings(
    room: Optional[str] = Query(None, description="Filter by room"),
    sensor_type: Optional[str] = Query(None, description="Filter by sensor type"),
    from_time: Optional[datetime] = Query(None, description="Start time (ISO format)"),
    to_time: Optional[datetime] = Query(None, description="End time (ISO format)"),
    limit: int = Query(100, ge=1, le=1000, description="Number of results per page"),
    page: int = Query(1, ge=1, description="Page number"),
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """Get sensor readings with filtering and pagination"""
    try:
        result = await supabase_writer.get_readings(
            room=room,
            sensor_type=sensor_type,
            from_time=from_time,
            to_time=to_time,
            limit=limit,
            page=page
        )
        return result
    except Exception as e:
        logger.error(f"Error getting readings: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve readings")

@router.get("/latest", response_model=LatestReadingsResponse)
async def get_latest_readings(
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """Get the most recent reading per sensor_type per room"""
    try:
        data = await supabase_writer.get_latest_readings()
        return LatestReadingsResponse(data=data)
    except Exception as e:
        logger.error(f"Error getting latest readings: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve latest readings")

@router.get("/stats", response_model=ReadingStats)
async def get_reading_stats(
    room: str = Query(..., description="Room name"),
    sensor_type: str = Query(..., description="Sensor type"),
    period: str = Query("24h", description="Time period: 24h, 7d, 30d"),
    supabase_writer: SupabaseWriter = Depends(get_supabase_writer)
):
    """Get statistics for a specific sensor in a room over a time period"""
    try:
        # Calculate time range
        now = datetime.now(timezone.utc)
        if period == "24h":
            from_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "7d":
            from_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
            from_time = from_time.replace(day=from_time.day - 7)
        elif period == "30d":
            from_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
            from_time = from_time.replace(day=1)
            if from_time.month == 1:
                from_time = from_time.replace(year=from_time.year - 1, month=12)
            else:
                from_time = from_time.replace(month=from_time.month - 1)
        else:
            raise HTTPException(status_code=400, detail="Invalid period. Use: 24h, 7d, 30d")
        
        to_time = now
        
        # Get readings for the period
        result = await supabase_writer.get_readings(
            room=room,
            sensor_type=sensor_type,
            from_time=from_time,
            to_time=to_time,
            limit=10000  # Get all readings for the period
        )
        
        if not result['data']:
            return ReadingStats(
                min_value=0.0,
                max_value=0.0,
                avg_value=0.0,
                stddev_value=0.0,
                count=0
            )
        
        # Extract numeric values (assuming single value sensors)
        values = []
        for reading in result['data']:
            value_data = reading['value']
            if 'value' in value_data:
                try:
                    values.append(float(value_data['value']))
                except (ValueError, TypeError):
                    continue
            elif sensor_type == 'air_quality' and 'co2_ppm' in value_data:
                values.append(float(value_data['co2_ppm']))
        
        if not values:
            return ReadingStats(
                min_value=0.0,
                max_value=0.0,
                avg_value=0.0,
                stddev_value=0.0,
                count=0
            )
        
        # Calculate statistics
        import statistics
        
        stats = ReadingStats(
            min_value=min(values),
            max_value=max(values),
            avg_value=statistics.mean(values),
            stddev_value=statistics.stdev(values) if len(values) > 1 else 0.0,
            count=len(values)
        )
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting reading stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to calculate statistics")
