# IoT Environmental Monitoring System

A production-grade IoT environmental monitoring system that extends a single-machine Modbus TCP humidity controller into a comprehensive multi-sensor architecture using MQTT, Supabase, and a modern React dashboard.

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- Supabase account (free tier works)

### 1. Setup Supabase

```bash
# Create a new Supabase project at https://supabase.com
# Run the SQL migrations from supabase/migrations/
# Enable Realtime for sensor_readings and alerts tables
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env
# Edit with your Supabase credentials
```

### 3. Start the System

```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# Access dashboard
open http://localhost:3000
```

## 📚 Documentation

- **[Complete Guide](docs/README.md)** - Full system documentation
- **[Architecture](docs/ARCHITECTURE.md)** - System design and architecture
- **[API Reference](docs/API.md)** - REST API and WebSocket documentation
- **[MQTT Topics](docs/MQTT_TOPICS.md)** - Message format and topic schema
- **[Adding Sensors](docs/ADDING_A_SENSOR.md)** - How to add new sensor types

## 🏗️ Architecture

```
Edge Node (Machine A)           Server (Machine B)
┌─────────────────────┐    MQTT    ┌─────────────────────┐
│  Sensors + Modbus   │◄──────────►│  MQTT Broker      │
│  Edge Publisher     │            │  FastAPI Server   │
│  SQLite Buffer      │            │  Supabase Cloud   │
└─────────────────────┘            │  React Dashboard  │
                                 └─────────────────────┘
```

## ✨ Features

- **Multi-Room Environmental Monitoring**: Living room, bedroom, kitchen with temperature, humidity, and air quality sensors
- **Real-Time Data**: Sub-second latency via MQTT + Supabase Realtime
- **Smart Environmental Controls**: Automated humidifier, ventilation, and climate control systems
- **Advanced Alerts**: Configurable environmental thresholds with intelligent deduplication
- **TypeScript Dashboard**: Type-safe React with real-time environmental data visualization
- **Production Ready**: Docker deployment with comprehensive health checks

## 🛠️ Development

### Local Development

```bash
# Start MQTT broker
docker run -it -p 1883:1883 eclipse-mosquitto:2.0

# Edge Publisher
python edge/publisher.py

# FastAPI Server
python server/aggregator.py

# Frontend
cd frontend && npm start
```

### Running Tests

```bash
# Test MQTT infrastructure
python tests/test_stage1.py

# Test Supabase + FastAPI
python tests/test_stage2.py

# Test control feedback
python tests/test_stage4.py
```

## 🐳 Docker Services

- **mosquitto**: MQTT message broker
- **edge-publisher**: IoT sensor data aggregation and publishing
- **modbus-server**: Environmental sensor simulator with Modbus TCP
- **aggregator**: FastAPI server with WebSocket for data processing
- **dashboard**: React TypeScript frontend

## 📊 System Overview

This system transforms a single-sensor environmental controller into a comprehensive IoT monitoring platform:

1. **Edge Layer**: Collects data from multiple sensors with guaranteed delivery
2. **Transport Layer**: MQTT provides reliable, lightweight communication
3. **Aggregation Layer**: FastAPI processes data and manages alerts
4. **Database Layer**: Supabase provides storage and real-time synchronization
5. **Presentation Layer**: Modern React dashboard with TypeScript

## 🔧 Configuration

- **YAML Configuration**: `config/default.yaml` and `config/production.yaml`
- **Environment Variables**: See `.env.example` for template
- **Room Configuration**: `edge/config.yaml` for sensor mappings

## 📈 Scalability

The architecture supports:

- **Horizontal Scaling**: Multiple edge nodes
- **High Availability**: Redundant MQTT brokers and database
- **Data Retention**: Configurable time-series data policies
- **Performance**: Batched writes and connection pooling

## 🛡️ Security

- **TLS/SSL**: Encrypted communication channels
- **Authentication**: Supabase Auth integration
- **Authorization**: Row-level security policies
- **Input Validation**: Type-safe API endpoints

## 📞 Support

For issues and questions:

1. Check the troubleshooting section in docs
2. Search existing GitHub issues
3. Create new issue with detailed description

---

**Built with ❤️ for IoT enthusiasts**
