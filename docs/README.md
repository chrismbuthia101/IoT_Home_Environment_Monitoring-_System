# IoT Multi-Sensor Home Monitoring System

A production-grade IoT home monitoring system that extends a single-machine Modbus TCP humidity controller into a comprehensive multi-sensor architecture using MQTT, Supabase, and a modern React dashboard.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│  MACHINE A (Edge Node)                                                │
│                                                                     │
│  ┌─────────────────┐    Modbus TCP    ┌─────────────────┐              │
│  │ Modbus Server   │◄─────────────────►│ Humidity Sensor │              │
│  │ (Port 5020)     │                  │ + Control       │              │
│  └─────────────────┘                  └─────────────────┘              │
│           │                                   │                        │
│           ▼                                   ▼                        │
│  ┌─────────────────┐    Sensor Data   ┌─────────────────┐              │
│  │ Edge Publisher  │◄─────────────────►│ Other Sensors    │              │
│  │ (MQTT Client)   │                  │ • Temperature    │              │
│  │ • Reads Sensors │                  │ • Motion         │              │
│  │ • Buffer DB     │                  │ • Air Quality    │              │
│  │ • MQTT Publish  │                  │ • Ventilation    │              │
│  └─────────────────┘                  └─────────────────┘              │
│           │                                                           │
│           ▼ MQTT (1883)                                              │
└─────────────────│───────────────────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────────────────┐
│  MACHINE B (Server)                                                  │
│                                                                     │
│  ┌─────────────────┐    MQTT Sub     ┌─────────────────┐              │
│  │ MQTT Broker     │◄─────────────────►│ FastAPI Server   │              │
│  │ (Mosquitto)     │                  │ • Aggregator     │              │
│  └─────────────────┘                  │ • REST API       │              │
│           │                           │ • WebSocket      │              │
│           ▼                           │ • Alert Engine   │              │
│  ┌─────────────────┐    HTTP API     └─────────────────┘              │
│  │ Supabase Cloud  │◄─────────────────►           │                  │
│  │ • PostgreSQL    │                  │           ▼                  │
│  │ • Realtime      │    WebSocket     ┌─────────────────┐              │
│  │ • Auth          │◄─────────────────►│ React Dashboard  │              │
│  │ • Edge Functions│                  │ • Multi-room     │              │
│  └─────────────────┘                  │ • Realtime UI    │              │
│                                        │ • Controls       │              │
│                                        └─────────────────┘              │
└─────────────────────────────────────────────────────────────────────────┘
```

## Features

### 🏠 Multi-Room Monitoring

- **Living Room**: Humidity, temperature, motion, air quality with ventilation
- **Bedroom**: Temperature, motion detection
- **Kitchen**: Temperature, air quality with ventilation

### 📡 Real-Time Data Flow

- **MQTT Transport**: Lightweight pub/sub for IoT communication
- **Guaranteed Delivery**: SQLite buffer ensures no data loss during outages
- **Supabase Realtime**: Live updates in the dashboard without polling

### 🎛️ Smart Controls

- **Humidifier Control**: Manual override with threshold management
- **Ventilation System**: Automatic CO2-based control with manual override
- **Two-Way Communication**: Dashboard → MQTT → Edge Device

### 📊 Advanced Dashboard

- **TypeScript**: Type-safe React application
- **Multi-Sensor Charts**: Historical trends with Recharts
- **Real-Time Alerts**: Supabase-powered alert system
- **Responsive Design**: Works on desktop, tablet, and mobile

### 🚨 Alert System

- **Threshold-Based**: Configurable alerts for all sensor types
- **Real-Time Notifications**: Instant alerts via Supabase Realtime
- **Alert Deduplication**: Prevents spam with configurable windows
- **Alert Acknowledgment**: Mark alerts as resolved

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Supabase account (free tier works)
- Git

### 1. Clone and Setup

```bash
git clone <repository-url>
cd IoT_Humidity_Control
```

### 2. Configure Supabase

1. Create a new Supabase project at [supabase.com](https://supabase.com)
2. Run the SQL migrations from `supabase/migrations/`
3. Enable Realtime for `sensor_readings` and `alerts` tables
4. Copy your project URL and publishable key

### 2. Configure Environment

````bash
# Copy environment template
cp .env.example .env
# Edit with your Supabase credentials
# Use SUPABASE_PUBLISHABLE_KEY
```nano .env
````

### 3. Start the System

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 5. Access the Dashboard

Open http://localhost:3000 in your browser

## Development Setup

### Local Development (without Docker)

#### Backend Services

```bash
# Start MQTT broker
docker run -it -p 1883:1883 eclipse-mosquitto:2.0

# Edge Publisher
cd /path/to/project
source venv/bin/activate
python edge/publisher.py

# FastAPI Server
source venv/bin/activate
python server/aggregator.py
```

#### Frontend

```bash
cd frontend
npm install
npm start
```

### Running Tests

```bash
# Stage 1: MQTT infrastructure
python tests/test_stage1.py

# Stage 2: Supabase + FastAPI
python tests/test_stage2.py

# Stage 4: Control feedback
python tests/test_stage4.py
```

## Configuration

### Environment Variables

#### Supabase Configuration

```bash
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

#### MQTT Configuration

```bash
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883
```

#### API Configuration

```bash
API_PORT=8000
CORS_ORIGINS=http://localhost:3000
```

### YAML Configuration Files

#### `config/default.yaml` - Development settings

#### `config/production.yaml` - Production settings

#### `edge/config.yaml` - Room and sensor mappings

## API Documentation

### REST Endpoints

#### Readings

- `GET /readings` - Paginated sensor readings
- `GET /readings/latest` - Latest reading per room/sensor
- `GET /readings/stats` - Statistical summaries

#### Devices

- `GET /devices` - List all devices
- `GET /devices/{id}` - Device details
- `PATCH /devices/{id}` - Update device

#### Alerts

- `GET /alerts` - List alerts with filtering
- `PATCH /alerts/{id}/ack` - Acknowledge alert

#### Controls

- `POST /control/humidifier` - Control humidifier
- `POST /control/threshold` - Update thresholds
- `POST /control/ventilation` - Control ventilation

#### System

- `GET /health` - System health check
- `GET /ws/live` - WebSocket for live data

### MQTT Topics

#### Sensor Data

```
home/{room}/{sensor_type}
```

Examples:

- `home/living_room/humidity`
- `home/kitchen/air_quality`

#### Control Commands

```
home/{room}/control/{command}
```

Examples:

- `home/living_room/control/humidifier`
- `home/kitchen/control/ventilation`

## Adding New Sensors

### 1. Create Sensor Module

```python
# iot_device/sensors/new_sensor.py
class NewSensor:
    def __init__(self, device_id: str):
        self.device_id = device_id

    def read(self) -> Dict[str, Any]:
        # Return sensor data
        return {"value": 42.0, "unit": "unit"}
```

### 2. Register in Package

```python
# iot_device/sensors/__init__.py
from .new_sensor import NewSensor
__all__ = [..., 'NewSensor']
```

### 3. Update Configuration

```yaml
# edge/config.yaml
rooms:
  new_room:
    sensors: [new_sensor]
```

### 4. Add Dashboard Component

Create React component for the new sensor type

### 5. Update Database Schema

Add any new alert rules or data structures

## Troubleshooting

### Common Issues

#### MQTT Connection Issues

```bash
# Check broker status
docker-compose logs mosquitto

# Test connection
mosquitto_pub -h localhost -t test -m "hello"
```

#### Supabase Connection Issues

- Verify URL and API key format
- Check Realtime is enabled for tables
- Test with Supabase client library

#### Dashboard Not Updating

- Check WebSocket connection in browser dev tools
- Verify MQTT messages are being published
- Check Supabase Realtime subscriptions

#### High Memory Usage

- Reduce buffer size in configuration
- Increase cleanup intervals
- Monitor with `docker stats`

### Performance Tuning

#### MQTT Optimization

- Increase QoS for critical messages
- Adjust batch sizes
- Optimize publish intervals

#### Database Optimization

- Add indexes for time-series queries
- Implement data retention policies
- Use connection pooling

#### Frontend Optimization

- Implement virtual scrolling for large datasets
- Use React.memo for expensive components
- Optimize chart rendering

## Security Considerations

### Network Security

- Use TLS for MQTT in production
- Implement VPN for remote access
- Firewall rules for port access

### Data Security

- Enable Row Level Security in Supabase
- Use environment variables for secrets
- Implement authentication for dashboard

### IoT Security

- Change default MQTT credentials
- Use device certificates
- Monitor for unauthorized devices

## Monitoring and Maintenance

### Health Checks

All services include Docker health checks:

- MQTT broker connectivity
- API endpoint availability
- Database connection status

### Logging

- Structured JSON logging
- Centralized log collection
- Log rotation policies

### Backups

- Database backups (Supabase automatic)
- Configuration backups
- Container state backups

## Contributing

### Development Workflow

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

### Code Style

- Python: Follow PEP 8
- TypeScript: Use strict mode
- React: Functional components with hooks
- YAML: Consistent indentation

### Testing Requirements

- Unit tests for all new functions
- Integration tests for API endpoints
- Manual testing checklist for UI changes

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:

1. Check the troubleshooting section
2. Search existing GitHub issues
3. Create new issue with detailed description
4. Include logs and configuration

---

**Built with ❤️ for IoT enthusiasts**
