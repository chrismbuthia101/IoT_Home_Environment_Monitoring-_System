"""
Alerts API endpoints
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.responses import JSONResponse

from ..schemas import Alert, AlertAcknowledge
from ..alert_engine import AlertEngine

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/alerts", tags=["alerts"])

# Dependency to get alert engine
async def get_alert_engine() -> AlertEngine:
    """Get alert engine instance"""
    from ..aggregator import app
    return app.state.alert_engine

@router.get("/", response_model=List[Alert])
async def get_alerts(
    acknowledged: Optional[bool] = None,
    limit: int = 50,
    alert_engine: AlertEngine = Depends(get_alert_engine)
):
    """Get alerts with optional filtering"""
    try:
        alerts = await alert_engine.get_alerts(acknowledged=acknowledged, limit=limit)
        return alerts
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve alerts")

@router.patch("/{alert_id}/ack")
async def acknowledge_alert(
    alert_id: int = Path(..., description="Alert ID"),
    acknowledge_data: AlertAcknowledge = None,
    alert_engine: AlertEngine = Depends(get_alert_engine)
):
    """Mark alert as acknowledged"""
    try:
        success = await alert_engine.acknowledge_alert(alert_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {"success": True, "acknowledged": True}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert {alert_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to acknowledge alert")
