"""
Air Quality Sensor - Simulated CO2 and VOC sensor
"""

import random
import time
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class AirQualitySensor:
    """Simulated CO2/VOC sensor with correlated values and ventilation control"""
    
    def __init__(self, device_id: str = "edge-living_room"):
        self.device_id = device_id
        self.co2_ppm = 450.0    # Starting CO2 level
        self.voc_ppb = 100.0    # Starting VOC level
        self.ventilation_on = False
        self.co2_drift_rate = 2.0
        self.voc_drift_rate = 1.0
        self.noise_range_co2 = 10.0
        self.noise_range_voc = 5.0
        self.min_co2 = 400.0
        self.max_co2 = 2000.0
        self.min_voc = 0.0
        self.max_voc = 500.0
        self.last_update = time.time()
        
        # Ventilation control parameters
        self.ventilation_co2_reduction_rate = 15.0  # CO2 reduction when ventilation is on
        self.ventilation_voc_reduction_rate = 8.0   # VOC reduction when ventilation is on
        self.auto_control_enabled = True
        self.co2_high_threshold = 1000.0
        self.co2_low_threshold = 600.0
    
    def read(self) -> Dict[str, Any]:
        """
        Simulates CO2 and VOC readings with correlation and ventilation control
        Returns: {"co2_ppm": float, "voc_ppb": float, "ventilation": bool}
        """
        try:
            current_time = time.time()
            time_delta = current_time - self.last_update
            
            # Auto-control logic
            if self.auto_control_enabled:
                if self.co2_ppm > self.co2_high_threshold and not self.ventilation_on:
                    self.ventilation_on = True
                    logger.info(f"Auto ventilation ON for {self.device_id} (CO2: {self.co2_ppm:.1f} ppm)")
                elif self.co2_ppm < self.co2_low_threshold and self.ventilation_on:
                    self.ventilation_on = False
                    logger.info(f"Auto ventilation OFF for {self.device_id} (CO2: {self.co2_ppm:.1f} ppm)")
            
            # CO2 drift
            co2_drift = random.uniform(-self.co2_drift_rate, self.co2_drift_rate) * time_delta
            
            # Apply ventilation effect
            if self.ventilation_on:
                co2_drift -= self.ventilation_co2_reduction_rate * time_delta
            
            self.co2_ppm += co2_drift
            
            # VOC drift (correlated with CO2 but with more variation)
            voc_correlation = (co2_drift / self.co2_drift_rate) * 2.0
            voc_drift = random.uniform(-self.voc_drift_rate, self.voc_drift_rate) * time_delta + voc_correlation
            
            # Apply ventilation effect
            if self.ventilation_on:
                voc_drift -= self.ventilation_voc_reduction_rate * time_delta
            
            self.voc_ppb += voc_drift
            
            # Add noise
            self.co2_ppm += random.uniform(-self.noise_range_co2, self.noise_range_co2)
            self.voc_ppb += random.uniform(-self.noise_range_voc, self.noise_range_voc)
            
            # Keep within bounds
            self.co2_ppm = max(self.min_co2, min(self.max_co2, self.co2_ppm))
            self.voc_ppb = max(self.min_voc, min(self.max_voc, self.voc_ppb))
            
            self.last_update = current_time
            
            return {
                "co2_ppm": round(self.co2_ppm, 1),
                "voc_ppb": round(self.voc_ppb, 1),
                "ventilation": self.ventilation_on
            }
        except Exception as e:
            logger.error(f"Error reading air quality sensor: {e}")
            return None
    
    def set_ventilation(self, state: bool):
        """Set ventilation state manually"""
        self.ventilation_on = bool(state)
        logger.info(f"Manual ventilation set to {'ON' if state else 'OFF'} for {self.device_id}")
    
    def get_ventilation_state(self) -> bool:
        """Get current ventilation state"""
        return self.ventilation_on
    
    def set_auto_control(self, enabled: bool):
        """Enable/disable automatic ventilation control"""
        self.auto_control_enabled = enabled
        logger.info(f"Auto ventilation control {'enabled' if enabled else 'disabled'} for {self.device_id}")
    
    def set_thresholds(self, high_threshold: float, low_threshold: float):
        """Set CO2 thresholds for auto-control"""
        self.co2_high_threshold = high_threshold
        self.co2_low_threshold = low_threshold
        logger.info(f"CO2 thresholds updated for {self.device_id}: high={high_threshold}, low={low_threshold}")
