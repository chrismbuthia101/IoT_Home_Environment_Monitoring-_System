"""
Motion Sensor - Simulated PIR motion detector
"""

import random
import time
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class MotionSensor:
    """Simulated PIR motion sensor with 15% trigger probability and 30-second active window"""
    
    def __init__(self, device_id: str = "edge-living_room"):
        self.device_id = device_id
        self.detected = False
        self.last_trigger: Optional[datetime] = None
        self.active_window_seconds = 30
        self.trigger_probability = 0.15
        self.last_update = time.time()
    
    def read(self) -> Dict[str, Any]:
        """
        Simulates PIR motion detection
        Returns: {"detected": bool, "last_trigger": ISO8601 string or null}
        """
        try:
            current_time = time.time()
            time_delta = current_time - self.last_update
            
            # Check if we're still in active window
            if self.detected and self.last_trigger:
                time_since_trigger = (datetime.now(timezone.utc) - self.last_trigger).total_seconds()
                if time_since_trigger > self.active_window_seconds:
                    self.detected = False
            
            # Random motion detection if not currently detected
            if not self.detected and random.random() < self.trigger_probability:
                self.detected = True
                self.last_trigger = datetime.now(timezone.utc)
                logger.info(f"Motion detected for device {self.device_id}")
            
            self.last_update = current_time
            
            return {
                "detected": self.detected,
                "last_trigger": self.last_trigger.isoformat() if self.last_trigger else None
            }
        except Exception as e:
            logger.error(f"Error reading motion sensor: {e}")
            return None
