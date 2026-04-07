"""
Pydantic schemas for FastAPI request/response models
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

# Base schemas
class BaseSchema(BaseModel):
    """Base schema with common fields"""
    pass

# Device schemas
class DeviceCreate(BaseSchema):
    device_id: str
    room: str
    description: Optional[str] = None

class DeviceUpdate(BaseSchema):
    description: Optional[str] = None

class Device(BaseSchema):
    id: str
    device_id: str
    room: str
    description: Optional[str]
    last_seen: Optional[datetime]
    is_online: bool
    created_at: datetime

# Sensor reading schemas
class SensorReadingCreate(BaseSchema):
    device_id: str
    room: str
    sensor_type: str
    value: Dict[str, Any]
    timestamp: datetime
    sequence: Optional[int] = None

class SensorReading(BaseSchema):
    id: int
    device_id: str
    room: str
    sensor_type: str
    value: Dict[str, Any]
    timestamp: datetime
    sequence: Optional[int]
    received_at: datetime

class LatestReadingsResponse(BaseSchema):
    """Response for latest readings per room/sensor"""
    data: Dict[str, Dict[str, SensorReading]]

class ReadingStats(BaseSchema):
    min_value: float
    max_value: float
    avg_value: float
    stddev_value: float
    count: int

class ReadingsResponse(BaseSchema):
    data: List[SensorReading]
    total: int
    page: int
    limit: int

# Alert rule schemas
class AlertRuleCreate(BaseSchema):
    room: str
    sensor_type: str
    condition: str  # 'gt', 'lt', 'eq'
    threshold: float
    field: str
    message_template: str
    enabled: bool = True

class AlertRule(BaseSchema):
    id: str
    room: str
    sensor_type: str
    condition: str
    threshold: float
    field: str
    message_template: str
    enabled: bool
    created_at: datetime

# Alert schemas
class AlertCreate(BaseSchema):
    rule_id: str
    reading_id: int
    room: str
    sensor_type: str
    message: str
    value: Dict[str, Any]

class Alert(BaseSchema):
    id: int
    rule_id: str
    reading_id: int
    room: str
    sensor_type: str
    message: str
    value: Dict[str, Any]
    triggered_at: datetime
    acknowledged: bool

class AlertAcknowledge(BaseSchema):
    acknowledged: bool = True

# Control schemas
class HumidifierControl(BaseSchema):
    room: str
    state: bool

class ThresholdControl(BaseSchema):
    room: str
    low: float
    high: float

class VentilationControl(BaseSchema):
    room: str
    state: bool

# Health check schemas
class HealthResponse(BaseSchema):
    status: str
    mqtt_connected: bool
    database_connected: bool
    uptime_seconds: float

# WebSocket schemas
class WebSocketMessage(BaseSchema):
    type: str
    data: Dict[str, Any]
    timestamp: datetime
