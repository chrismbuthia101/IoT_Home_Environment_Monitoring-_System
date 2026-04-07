"""
Humidity Sensor - Wraps existing Modbus client
"""

import logging
from typing import Dict, Any
from backend.modbus_client import get_client

logger = logging.getLogger(__name__)

class HumiditySensor:
    """Reads humidity and humidifier state from existing modbus_server"""
    
    def __init__(self, device_id: str = "edge-living_room"):
        self.device_id = device_id
        self.client = get_client()
    
    def read(self) -> Dict[str, Any]:
        """
        Reads humidity and humidifier state from existing modbus_server
        Returns: {"value": float, "unit": "%", "humidifier": bool}
        """
        try:
            data = self.client.get_data()
            if data:
                return {
                    "value": float(data['humidity']),
                    "unit": "%",
                    "humidifier": bool(data['humidifier'])
                }
            else:
                logger.error("Failed to read data from Modbus server")
                return None
        except Exception as e:
            logger.error(f"Error reading humidity sensor: {e}")
            return None
