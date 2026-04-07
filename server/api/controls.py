"""
Controls API endpoints
"""

import json
import logging
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from ..schemas import HumidifierControl, ThresholdControl, VentilationControl
from ..mqtt_subscriber import MQTTSubscriber

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/control", tags=["controls"])

# Dependency to get MQTT subscriber
async def get_mqtt_subscriber() -> MQTTSubscriber:
    """Get MQTT subscriber instance"""
    from ..aggregator import app
    return app.state.mqtt_subscriber

async def publish_mqtt_control(mqtt_subscriber: MQTTSubscriber, topic: str, payload: Dict[str, Any]):
    """Publish control message via MQTT"""
    try:
        if not mqtt_subscriber.connected:
            raise HTTPException(status_code=503, detail="MQTT not connected")
        
        if mqtt_subscriber.client:
            import paho.mqtt.client as mqtt
            message = json.dumps(payload)
            result = mqtt_subscriber.client.publish(topic, message, qos=1)
            
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                raise HTTPException(status_code=500, detail="Failed to publish control message")
            
            logger.info(f"Published control message to {topic}: {payload}")
        else:
            raise HTTPException(status_code=503, detail="MQTT client not available")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error publishing control message: {e}")
        raise HTTPException(status_code=500, detail="Failed to send control command")

@router.post("/humidifier")
async def control_humidifier(
    control: HumidifierControl,
    mqtt_subscriber: MQTTSubscriber = Depends(get_mqtt_subscriber)
):
    """Control humidifier state"""
    try:
        topic = f"home/{control.room}/control/humidifier"
        payload = {"state": control.state}
        
        await publish_mqtt_control(mqtt_subscriber, topic, payload)
        
        return {"success": True, "message": f"Humidifier {'ON' if control.state else 'OFF'} command sent to {control.room}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error controlling humidifier: {e}")
        raise HTTPException(status_code=500, detail="Failed to control humidifier")

@router.post("/threshold")
async def control_thresholds(
    control: ThresholdControl,
    mqtt_subscriber: MQTTSubscriber = Depends(get_mqtt_subscriber)
):
    """Update humidity thresholds"""
    try:
        topic = f"home/{control.room}/control/threshold"
        payload = {"low": control.low, "high": control.high}
        
        await publish_mqtt_control(mqtt_subscriber, topic, payload)
        
        return {"success": True, "message": f"Thresholds updated for {control.room}: low={control.low}, high={control.high}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating thresholds: {e}")
        raise HTTPException(status_code=500, detail="Failed to update thresholds")

@router.post("/ventilation")
async def control_ventilation(
    control: VentilationControl,
    mqtt_subscriber: MQTTSubscriber = Depends(get_mqtt_subscriber)
):
    """Control ventilation state"""
    try:
        topic = f"home/{control.room}/control/ventilation"
        payload = {"state": control.state}
        
        await publish_mqtt_control(mqtt_subscriber, topic, payload)
        
        return {"success": True, "message": f"Ventilation {'ON' if control.state else 'OFF'} command sent to {control.room}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error controlling ventilation: {e}")
        raise HTTPException(status_code=500, detail="Failed to control ventilation")
