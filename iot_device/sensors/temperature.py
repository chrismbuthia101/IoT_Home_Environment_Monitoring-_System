"""
Temperature Sensor - Simulated ambient temperature
"""

import random
import time
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class TemperatureSensor:
    """Simulates ambient temperature 15–30°C with slow drift + noise"""
    
    def __init__(self, device_id: str = "edge-living_room"):
        self.device_id = device_id
        self.temperature = 22.5  # Starting temperature
        self.drift_rate = 0.05    # Slow drift rate
        self.noise_range = 0.3   # Noise amplitude
        self.min_temp = 15.0
        self.max_temp = 30.0
        self.last_update = time.time()
    
    def read(self) -> Dict[str, Any]:
        """
        Simulates ambient temperature with drift and noise
        Returns: {"value": float, "unit": "°C"}
        """
        try:
            current_time = time.time()
            time_delta = current_time - self.last_update
            
            # Apply drift (random walk)
            drift = random.uniform(-self.drift_rate, self.drift_rate) * time_delta
            self.temperature += drift
            
            # Add noise
            noise = random.uniform(-self.noise_range, self.noise_range)
            self.temperature += noise
            
            # Keep within bounds
            self.temperature = max(self.min_temp, min(self.max_temp, self.temperature))
            
            self.last_update = current_time
            
            return {
                "value": round(self.temperature, 1),
                "unit": "°C"
            }
        except Exception as e:
            logger.error(f"Error reading temperature sensor: {e}")
            return None
