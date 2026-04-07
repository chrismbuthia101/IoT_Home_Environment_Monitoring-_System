# Adding New Sensors

This guide walks you through adding a new sensor type to the IoT Home Monitoring System.

## Overview

Adding a new sensor involves several components:
1. Sensor module implementation
2. Configuration updates
3. Database schema (if needed)
4. Dashboard components
5. Alert rules (optional)

## Example: Adding a Light Sensor

We'll add a light sensor that measures ambient light levels in lux.

### Step 1: Create Sensor Module

Create `iot_device/sensors/light.py`:

```python
"""
Light Sensor - Simulated ambient light sensor
"""

import random
import time
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class LightSensor:
    """Simulates ambient light sensor with day/night cycles"""
    
    def __init__(self, device_id: str = "edge-living_room"):
        self.device_id = device_id
        self.light_level = 500.0  # Starting light level in lux
        self.time_of_day = 12.0   # Starting at noon
        self.drift_rate = 2.0
        self.noise_range = 10.0
        self.min_light = 0.0
        self.max_light = 2000.0
        self.last_update = time.time()
    
    def read(self) -> Dict[str, Any]:
        """
        Simulates ambient light with day/night cycles
        Returns: {"value": float, "unit": "lux"}
        """
        try:
            current_time = time.time()
            time_delta = current_time - self.last_update
            
            # Simulate time progression (1 hour = 60 seconds)
            self.time_of_day += time_delta / 60.0
            if self.time_of_day >= 24.0:
                self.time_of_day -= 24.0
            
            # Calculate base light level based on time of day
            # 0-6: Night (0-100 lux)
            # 6-12: Morning (100-1500 lux)
            # 12-18: Afternoon (1500-2000 lux)
            # 18-24: Evening (2000-0 lux)
            if 0 <= self.time_of_day < 6:
                base_light = 50
            elif 6 <= self.time_of_day < 12:
                progress = (self.time_of_day - 6) / 6
                base_light = 100 + progress * 1400
            elif 12 <= self.time_of_day < 18:
                progress = (self.time_of_day - 12) / 6
                base_light = 1500 + progress * 500
            else:  # 18-24
                progress = (self.time_of_day - 18) / 6
                base_light = 2000 - progress * 2000
            
            # Add drift and noise
            drift = random.uniform(-self.drift_rate, self.drift_rate) * time_delta
            noise = random.uniform(-self.noise_range, self.noise_range)
            
            self.light_level = base_light + drift + noise
            self.light_level = max(self.min_light, min(self.max_light, self.light_level))
            
            self.last_update = current_time
            
            return {
                "value": round(self.light_level, 1),
                "unit": "lux"
            }
        except Exception as e:
            logger.error(f"Error reading light sensor: {e}")
            return None
```

### Step 2: Register Sensor Module

Update `iot_device/sensors/__init__.py`:

```python
"""
IoT Sensor Package
"""

from .humidity import HumiditySensor
from .temperature import TemperatureSensor
from .motion import MotionSensor
from .air_quality import AirQualitySensor
from .light import LightSensor  # Add this line

__all__ = ['HumiditySensor', 'TemperatureSensor', 'MotionSensor', 'AirQualitySensor', 'LightSensor']
```

### Step 3: Update Configuration

Add light sensor to `edge/config.yaml`:

```yaml
rooms:
  living_room:
    sensors: [humidity, temperature, motion, air_quality, light]  # Add light
  bedroom:
    sensors: [temperature, motion, light]  # Add light
  kitchen:
    sensors: [temperature, air_quality, light]  # Add light

device_mappings:
  living_room: edge-living_room
  bedroom: edge-bedroom  
  kitchen: edge-kitchen

# Light sensor configuration
sensors:
  living_room:
    light:
      enabled: true
      thresholds:
        low: 100
        high: 1500
  bedroom:
    light:
      enabled: true
      thresholds:
        low: 50
        high: 800
  kitchen:
    light:
      enabled: true
      thresholds:
        low: 200
        high: 1200
```

### Step 4: Update TypeScript Types

Add to `frontend/src/types/index.ts`:

```typescript
export interface SensorReading {
  id: number;
  device_id: string;
  room: string;
  sensor_type: 'humidity' | 'temperature' | 'motion' | 'air_quality' | 'light';  // Add light
  value: SensorValue;
  timestamp: string;
  sequence?: number;
  received_at: string;
}

export interface SensorValue {
  value?: number;
  unit?: string;
  humidifier?: boolean;
  detected?: boolean;
  last_trigger?: string;
  co2_ppm?: number;
  voc_ppb?: number;
  ventilation?: boolean;
  light_level?: number;  // Add this
}
```

### Step 5: Create Dashboard Component

Create `frontend/src/components/dashboard/LightCard.tsx`:

```typescript
import React from 'react';
import { SensorReading, Device } from '../../types';

interface LightCardProps {
  reading: SensorReading | null;
  device: Device | null;
  room: string;
  onClick?: () => void;
}

const LightCard: React.FC<LightCardProps> = ({ reading, device, room, onClick }) => {
  const getLightIcon = () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="5"/>
      <line x1="12" y1="1" x2="12" y2="3"/>
      <line x1="12" y1="21" x2="12" y2="23"/>
      <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/>
      <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
      <line x1="1" y1="12" x2="3" y2="12"/>
      <line x1="21" y1="12" x2="23" y2="12"/>
      <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/>
      <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
    </svg>
  );

  const getDisplayValue = () => {
    if (!reading) return 'No data';
    return `${reading.value.value?.toFixed(0)} lux`;
  };

  const getLightStatus = () => {
    if (!reading) return 'unknown';
    const lux = reading.value.value || 0;
    if (lux < 10) return 'dark';
    if (lux < 100) return 'dim';
    if (lux < 500) return 'bright';
    return 'very bright';
  };

  const getStatusColor = () => {
    if (!device || !device.is_online) return '#666';
    if (!reading) return '#666';
    
    const lux = reading.value.value || 0;
    if (lux < 10) return '#ff6b6b';  # Too dark
    if (lux > 1500) return '#ff9800'; # Too bright
    return '#4caf50';  # Good
  };

  // Rest of component implementation similar to SensorCard...
};

export default LightCard;
```

### Step 6: Update Room Overview

Update `frontend/src/components/dashboard/RoomOverview.tsx`:

```typescript
const roomSensors = ['humidity', 'temperature', 'motion', 'air_quality', 'light'];  // Add light
```

### Step 7: Add Alert Rules (Optional)

Add to `supabase/migrations/002_seed_devices.sql`:

```sql
INSERT INTO alert_rules (room, sensor_type, condition, threshold, field, message_template) VALUES
  ('living_room', 'light', 'lt', 50, 'value', 'Living room too dark: {value} lux'),
  ('living_room', 'light', 'gt', 1800, 'value', 'Living room too bright: {value} lux'),
  ('bedroom', 'light', 'lt', 20, 'value', 'Bedroom too dark: {value} lux'),
  ('kitchen', 'light', 'lt', 100, 'value', 'Kitchen too dark: {value} lux');
```

### Step 8: Update Chart Component

Update `frontend/src/components/dashboard/MultiChart.tsx` to handle light sensor:

```typescript
const getSensorColor = (sensorType: string) => {
  switch (sensorType) {
    case 'humidity': return '#00d9ff';
    case 'temperature': return '#ff6b6b';
    case 'co2': return '#4ecdc4';
    case 'voc': return '#95e77e';
    case 'light': return '#ffd700';  // Add this
    default: return '#8884d8';
  }
};
```

### Step 9: Update Edge Publisher

The edge publisher should automatically detect and use the new sensor since it reads from the configuration file. No changes needed if you follow the existing pattern.

### Step 10: Test the New Sensor

#### Unit Test
Create test in `tests/test_new_sensor.py`:

```python
import pytest
from iot_device.sensors.light import LightSensor

def test_light_sensor():
    sensor = LightSensor()
    
    # Test basic reading
    reading = sensor.read()
    assert reading is not None
    assert 'value' in reading
    assert 'unit' in reading
    assert reading['unit'] == 'lux'
    assert 0 <= reading['value'] <= 2000
    
    # Test day/night cycle
    sensor.time_of_day = 0  # Midnight
    reading = sensor.read()
    assert reading['value'] < 200  # Should be dark
    
    sensor.time_of_day = 12  # Noon
    reading = sensor.read()
    assert reading['value'] > 1000  # Should be bright
```

#### Integration Test
1. Start the system with the new sensor
2. Check the dashboard for light readings
3. Verify MQTT messages are published
4. Test alert rules if configured

## Advanced Sensor Features

### Control Capabilities
If your sensor can be controlled (like a smart light), add control methods:

```python
def set_brightness(self, brightness: float):
    """Set light brightness (0-100%)"""
    self.brightness = max(0, min(100, brightness))
    logger.info(f"Light brightness set to {brightness}%")

def toggle_light(self, state: bool):
    """Toggle light on/off"""
    self.is_on = state
    logger.info(f"Light turned {'on' if state else 'off'}")
```

### Calibration
Add calibration support:

```python
def calibrate(self, reference_value: float):
    """Calibrate sensor against reference value"""
    current_reading = self.read()['value']
    self.calibration_offset = reference_value - current_reading
    logger.info(f"Sensor calibrated with offset {self.calibration_offset}")
```

### Multiple Values
For sensors returning multiple values:

```python
def read(self) -> Dict[str, Any]:
    return {
        "illuminance": 500.0,
        "color_temperature": 3000,
        "uv_index": 2.5,
        "unit": "lux"
    }
```

## Best Practices

1. **Error Handling**: Always include try/catch blocks and logging
2. **Type Safety**: Use proper type hints for all functions
3. **Configuration**: Make sensor parameters configurable
4. **Testing**: Write unit tests for all sensor logic
5. **Documentation**: Document sensor behavior and units
6. **Validation**: Validate sensor readings are within expected ranges
7. **Performance**: Avoid blocking operations in sensor reads

## Troubleshooting

### Sensor Not Appearing
1. Check sensor is registered in `__init__.py`
2. Verify configuration includes the sensor
3. Check edge publisher logs for errors
4. Ensure sensor module has no syntax errors

### No Data in Dashboard
1. Verify MQTT messages are being published
2. Check FastAPI logs for message processing
3. Verify Supabase Realtime is enabled
4. Check browser console for WebSocket errors

### Incorrect Values
1. Validate sensor logic and calculations
2. Check unit conversions
3. Verify configuration parameters
4. Test with known good values

This pattern can be followed for any new sensor type you want to add to the system.
