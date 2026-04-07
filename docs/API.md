# API Documentation

## Base URL
```
Development: http://localhost:8000
Production: https://your-domain.com
```

## Authentication
Currently uses Supabase anonymous key for development. Production should implement proper authentication.

## Response Format
All endpoints return JSON responses with the following structure:

### Success Response
```json
{
  "data": { ... },
  "message": "Success"
}
```

### Error Response
```json
{
  "detail": "Error description",
  "status_code": 400
}
```

## Endpoints

### Readings

#### GET /readings
Get paginated sensor readings with optional filtering.

**Query Parameters:**
- `room` (string, optional): Filter by room name
- `sensor_type` (string, optional): Filter by sensor type
- `from` (datetime, optional): Start time (ISO 8601 format)
- `to` (datetime, optional): End time (ISO 8601 format)
- `limit` (integer, optional): Results per page (default: 100, max: 1000)
- `page` (integer, optional): Page number (default: 1)

**Example Request:**
```
GET /readings?room=living_room&sensor_type=humidity&limit=50&page=1
```

**Response:**
```json
{
  "data": [
    {
      "id": 12345,
      "device_id": "edge-living_room",
      "room": "living_room",
      "sensor_type": "humidity",
      "value": {
        "value": 45.5,
        "unit": "%",
        "humidifier": true
      },
      "timestamp": "2026-04-07T03:30:00.000Z",
      "sequence": 12345,
      "received_at": "2026-04-07T03:30:01.000Z"
    }
  ],
  "total": 1500,
  "page": 1,
  "limit": 50
}
```

#### GET /readings/latest
Get the most recent reading per sensor type per room.

**Response:**
```json
{
  "data": {
    "living_room": {
      "humidity": {
        "id": 12345,
        "device_id": "edge-living_room",
        "room": "living_room",
        "sensor_type": "humidity",
        "value": {
          "value": 45.5,
          "unit": "%",
          "humidifier": true
        },
        "timestamp": "2026-04-07T03:30:00.000Z",
        "sequence": 12345,
        "received_at": "2026-04-07T03:30:01.000Z"
      },
      "temperature": { ... }
    },
    "kitchen": { ... }
  }
}
```

#### GET /readings/stats
Get statistical summaries for sensor readings.

**Query Parameters:**
- `room` (string, required): Room name
- `sensor_type` (string, required): Sensor type
- `period` (string, optional): Time period - "24h", "7d", "30d" (default: "24h")

**Example Request:**
```
GET /readings/stats?room=living_room&sensor_type=humidity&period=24h
```

**Response:**
```json
{
  "min_value": 35.2,
  "max_value": 68.9,
  "avg_value": 47.8,
  "stddev_value": 8.4,
  "count": 288
}
```

### Devices

#### GET /devices
List all devices with their online status.

**Response:**
```json
{
  "data": [
    {
      "id": "uuid-string",
      "device_id": "edge-living_room",
      "room": "living_room",
      "description": "Living room edge node",
      "last_seen": "2026-04-07T03:30:00.000Z",
      "is_online": true,
      "created_at": "2026-04-01T00:00:00.000Z"
    }
  ]
}
```

#### GET /devices/{device_id}
Get details for a specific device.

**Path Parameters:**
- `device_id` (string): Device identifier

**Response:**
```json
{
  "id": "uuid-string",
  "device_id": "edge-living_room",
  "room": "living_room",
  "description": "Living room edge node",
  "last_seen": "2026-04-07T03:30:00.000Z",
  "is_online": true,
  "created_at": "2026-04-01T00:00:00.000Z"
}
```

#### PATCH /devices/{device_id}
Update device information.

**Path Parameters:**
- `device_id` (string): Device identifier

**Request Body:**
```json
{
  "description": "Updated description"
}
```

**Response:**
```json
{
  "id": "uuid-string",
  "device_id": "edge-living_room",
  "room": "living_room",
  "description": "Updated description",
  "last_seen": "2026-04-07T03:30:00.000Z",
  "is_online": true,
  "created_at": "2026-04-01T00:00:00.000Z"
}
```

### Alerts

#### GET /alerts
Get alerts with optional filtering.

**Query Parameters:**
- `acknowledged` (boolean, optional): Filter by acknowledgment status
- `limit` (integer, optional): Number of results (default: 50)

**Example Request:**
```
GET /alerts?acknowledged=false&limit=20
```

**Response:**
```json
{
  "data": [
    {
      "id": 123,
      "rule_id": "uuid-string",
      "reading_id": 45678,
      "room": "living_room",
      "sensor_type": "humidity",
      "message": "Living room humidity too high: 75.2%",
      "value": {
        "value": 75.2,
        "unit": "%",
        "humidifier": true
      },
      "triggered_at": "2026-04-07T03:30:00.000Z",
      "acknowledged": false
    }
  ]
}
```

#### PATCH /alerts/{alert_id}/ack
Acknowledge an alert.

**Path Parameters:**
- `alert_id` (integer): Alert identifier

**Request Body:**
```json
{
  "acknowledged": true
}
```

**Response:**
```json
{
  "success": true,
  "acknowledged": true
}
```

### Controls

#### POST /control/humidifier
Control humidifier state.

**Request Body:**
```json
{
  "room": "living_room",
  "state": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Humidifier ON command sent to living_room"
}
```

#### POST /control/threshold
Update humidity thresholds.

**Request Body:**
```json
{
  "room": "living_room",
  "low": 35.0,
  "high": 65.0
}
```

**Response:**
```json
{
  "success": true,
  "message": "Thresholds updated for living_room: low=35.0, high=65.0"
}
```

#### POST /control/ventilation
Control ventilation state.

**Request Body:**
```json
{
  "room": "living_room",
  "state": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Ventilation ON command sent to living_room"
}
```

### System

#### GET /health
System health check.

**Response:**
```json
{
  "status": "healthy",
  "mqtt_connected": true,
  "database_connected": true,
  "uptime_seconds": 12345.67
}
```

#### GET /
Root endpoint with system information.

**Response:**
```json
{
  "name": "IoT Home Monitoring API",
  "version": "1.0.0",
  "status": "running",
  "timestamp": "2026-04-07T03:30:00.000Z"
}
```

## WebSocket

### GET /ws/live
WebSocket endpoint for real-time data streaming.

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/live');
```

**Message Format:**
```json
{
  "type": "alert|connection|ping|pong",
  "data": { ... },
  "timestamp": "2026-04-07T03:30:00.000Z"
}
```

**Connection Message:**
```json
{
  "type": "connection",
  "data": {
    "status": "connected",
    "timestamp": "2026-04-07T03:30:00.000Z"
  }
}
```

**Alert Message:**
```json
{
  "type": "alert",
  "data": {
    "room": "living_room",
    "sensor_type": "humidity",
    "message": "Living room humidity too high: 75.2%",
    "value": {
      "value": 75.2,
      "unit": "%",
      "humidifier": true
    },
    "timestamp": "2026-04-07T03:30:00.000Z"
  }
}
```

**Ping/Pong:**
```json
// Client sends ping
{
  "type": "ping",
  "data": {
    "timestamp": "2026-04-07T03:30:00.000Z"
  }
}

// Server responds with pong
{
  "type": "pong",
  "data": {
    "timestamp": "2026-04-07T03:30:00.000Z"
  }
}
```

## Error Codes

| Status Code | Description | Example |
|-------------|-------------|---------|
| 400 | Bad Request | Invalid JSON, missing required fields |
| 401 | Unauthorized | Invalid or missing authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource does not exist |
| 422 | Validation Error | Invalid data format or values |
| 500 | Internal Server Error | Database connection failed |
| 503 | Service Unavailable | MQTT broker not connected |

## Rate Limiting

- **Default**: 100 requests per minute per IP
- **WebSocket**: 10 connections per IP
- **Control Endpoints**: 10 requests per minute per IP

## Pagination

For endpoints returning lists, use the following pagination parameters:

- `page`: Page number (starting from 1)
- `limit`: Items per page (max 1000)

Response includes pagination metadata:
- `total`: Total number of items
- `page`: Current page number
- `limit`: Items per page

## Filtering

### Date/Time Filtering
Use ISO 8601 format for datetime parameters:
```
2026-04-07T03:30:00.000Z
2026-04-07T03:30:00+00:00
```

### String Filtering
String parameters are case-insensitive partial matches:
```
?room=living    # Matches "living_room"
?sensor_type=hum # Matches "humidity"
```

## SDK Examples

### Python
```python
import requests

# Get latest readings
response = requests.get('http://localhost:8000/readings/latest')
data = response.json()

# Control humidifier
response = requests.post(
    'http://localhost:8000/control/humidifier',
    json={'room': 'living_room', 'state': True}
)
```

### JavaScript
```javascript
// Fetch readings
const response = await fetch('/readings/latest');
const data = await response.json();

// Control device
const response = await fetch('/control/humidifier', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ room: 'living_room', state: true })
});
```

### cURL
```bash
# Get latest readings
curl -X GET http://localhost:8000/readings/latest

# Control humidifier
curl -X POST http://localhost:8000/control/humidifier \
  -H "Content-Type: application/json" \
  -d '{"room": "living_room", "state": true}'
```

## OpenAPI Documentation

Interactive API documentation available at:
```
http://localhost:8000/docs
```

This provides:
- Interactive API exploration
- Request/response examples
- Schema validation
- Try-it-out functionality
