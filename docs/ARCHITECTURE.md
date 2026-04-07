# Architecture Documentation

## System Architecture

The IoT Home Monitoring System follows a 5-layer architecture designed for scalability, reliability, and maintainability.

### Layer 1: Edge Sensors (Machine A)
**Purpose**: Data collection and local control

**Components**:
- **Modbus Server** (`modbus_server.py`): Simulates humidity sensor and humidifier
- **Sensor Modules**: Temperature, motion, air quality with ventilation control
- **Edge Publisher** (`publisher.py`): Aggregates sensor data and publishes via MQTT

**Key Features**:
- Local SQLite buffer for guaranteed delivery
- MQTT QoS 1 for message reliability
- Two-way control via MQTT subscriptions
- Graceful degradation during network outages

### Layer 2: Message Transport (MQTT)
**Purpose**: Lightweight, reliable IoT communication

**Components**:
- **Mosquitto Broker**: MQTT message broker
- **Topic Schema**: `home/{room}/{sensor_type}` for data, `home/{room}/control/{command}` for control
- **QoS Levels**: QoS 1 for guaranteed delivery

**Key Features**:
- Pub/sub pattern for scalability
- Retained messages for last known state
- Will messages for device status
- Bridge support for multi-site deployments

### Layer 3: Aggregation Server (Machine B)
**Purpose**: Data processing, storage, and API services

**Components**:
- **FastAPI Aggregator**: REST API, WebSocket server, alert engine
- **MQTT Subscriber**: Real-time message ingestion
- **Supabase Writer**: Batched database writes
- **Alert Engine**: Rule evaluation and alert generation

**Key Features**:
- Async/await for high concurrency
- Batched database operations
- Real-time WebSocket broadcasting
- Configurable alert rules

### Layer 4: Cloud Database (Supabase)
**Purpose**: Persistent storage and real-time synchronization

**Components**:
- **PostgreSQL**: Time-series data storage
- **Realtime Engine**: Live data subscriptions
- **Edge Functions**: Serverless alert processing
- **Authentication**: User management and security

**Key Features**:
- Automatic scaling and backups
- Row-level security
- Real-time change data capture
- Built-in API and authentication

### Layer 5: Frontend Dashboard
**Purpose**: User interface and control panel

**Components**:
- **React Dashboard**: TypeScript-based UI
- **Supabase Client**: Real-time data subscriptions
- **Recharts**: Historical data visualization
- **Control Components**: Device control interfaces

**Key Features**:
- Real-time updates without polling
- Responsive design for all devices
- Historical trend analysis
- Two-way device control

## Data Flow Architecture

### Sensor Data Flow
```
Sensor → Edge Publisher → MQTT → Aggregator → Supabase → Dashboard
```

1. **Collection**: Sensors read data at configured intervals
2. **Buffering**: Data stored in local SQLite buffer
3. **Publishing**: Messages published to MQTT with QoS 1
4. **Aggregation**: Server receives and validates messages
5. **Storage**: Batched writes to Supabase database
6. **Broadcasting**: Realtime updates to dashboard clients

### Control Flow
```
Dashboard → FastAPI → MQTT → Edge Publisher → Sensor Actuator
```

1. **User Action**: Dashboard control interface
2. **API Call**: REST endpoint receives control command
3. **MQTT Publish**: Command published to control topic
4. **Device Action**: Edge device receives and executes command
5. **State Update**: New sensor state published back to system

## Technology Choices

### MQTT for IoT Transport
**Why MQTT?**
- Lightweight protocol ideal for constrained devices
- Built-in QoS levels for message reliability
- Pub/sub pattern enables scalable architecture
- Low bandwidth overhead
- Wide industry adoption and tooling

**Alternatives Considered:**
- HTTP/REST: Too heavy for IoT devices
- WebSocket: No built-in QoS or pub/sub
- CoAP: Limited tooling and adoption
- Custom TCP: Reinventing the wheel

### Supabase for Backend
**Why Supabase?**
- Managed PostgreSQL with automatic scaling
- Built-in real-time subscriptions
- Edge Functions for serverless processing
- Authentication and security features
- Excellent TypeScript support

**Alternatives Considered:**
- Firebase: Limited to NoSQL, less flexible
- AWS Amplify: More complex setup
- Self-hosted PostgreSQL: Higher operational overhead
- DynamoDB: No real-time subscriptions

### FastAPI for Server
**Why FastAPI?**
- Native async/await support
- Automatic OpenAPI documentation
- Type hints for better development experience
- High performance with Starlette
- WebSocket support built-in

**Alternatives Considered:**
- Flask: Limited async support
- Django: Too heavyweight for microservices
- Express.js: Less type safety
- Go: Steeper learning curve for team

### React with TypeScript for Frontend
**Why React + TypeScript?**
- Component-based architecture
- Large ecosystem and community
- TypeScript for type safety
- Excellent real-time data handling
- Reusable component library

**Alternatives Considered:**
- Angular: More complex learning curve
- Vue.js: Smaller ecosystem
- Svelte: Less mature tooling
- Vanilla JavaScript: No type safety

## Scalability Considerations

### Horizontal Scaling
- **MQTT Broker**: Can be clustered for high availability
- **FastAPI**: Can be load-balanced across multiple instances
- **Supabase**: Automatic scaling with managed service
- **Frontend**: CDN distribution for static assets

### Performance Optimizations
- **Batched Database Writes**: Reduce database load
- **Connection Pooling**: Efficient resource usage
- **Message Queuing**: Handle burst traffic
- **Caching**: Reduce redundant computations

### Data Retention
- **Time-Series Data**: Configurable retention policies
- **Alert History**: Archive old alerts
- **Log Rotation**: Prevent disk space issues
- **Data Compression**: Optimize storage usage

## Security Architecture

### Network Security
- **TLS/SSL**: Encrypted communication channels
- **VPN**: Secure remote access
- **Firewall**: Port-based access control
- **Network Segmentation**: Isolate IoT devices

### Application Security
- **Authentication**: Supabase Auth integration
- **Authorization**: Row-level security policies
- **Input Validation**: Pydantic schemas for API
- **Rate Limiting**: Prevent abuse and DoS

### Data Security
- **Encryption**: Data at rest and in transit
- **Access Controls**: Principle of least privilege
- **Audit Logging**: Track all system changes
- **Backup Security**: Encrypted backup storage

## Reliability Patterns

### Fault Tolerance
- **Message Buffering**: SQLite buffer for network outages
- **Automatic Reconnection**: Exponential backoff retry logic
- **Health Checks**: Service monitoring and alerting
- **Graceful Degradation**: Limited functionality during outages

### High Availability
- **Redundant Services**: Multiple broker instances
- **Database Replication**: Multi-region deployment
- **Load Balancing**: Distribute traffic evenly
- **Failover Mechanisms**: Automatic service recovery

### Data Consistency
- **Eventual Consistency**: Acceptable for IoT data
- **Idempotent Operations**: Safe message retries
- **Transaction Boundaries**: Atomic database operations
- **Conflict Resolution**: Handle concurrent updates

## Monitoring and Observability

### Metrics Collection
- **System Metrics**: CPU, memory, disk usage
- **Application Metrics**: Request rates, error rates
- **Business Metrics**: Sensor readings, alert counts
- **Custom Metrics**: Device uptime, message latency

### Logging Strategy
- **Structured Logging**: JSON format for parsing
- **Log Levels**: Debug, Info, Warning, Error
- **Log Aggregation**: Centralized log collection
- **Log Retention**: Configurable retention policies

### Alerting
- **System Alerts**: Service health, resource usage
- **Application Alerts**: Error rates, performance issues
- **Business Alerts**: Sensor failures, threshold violations
- **Escalation Policies**: Multi-level alert routing

## Deployment Architecture

### Development Environment
- **Docker Compose**: Local development setup
- **Hot Reloading**: Fast development iteration
- **Mock Services**: External service simulation
- **Debug Tools**: Comprehensive debugging setup

### Staging Environment
- **Production-like**: Identical to production
- **Automated Testing**: CI/CD pipeline integration
- **Performance Testing**: Load and stress testing
- **Security Testing**: Vulnerability scanning

### Production Environment
- **Container Orchestration**: Kubernetes or Docker Swarm
- **Infrastructure as Code**: Terraform or CloudFormation
- **Automated Deployments**: Blue-green or canary deployments
- **Rollback Capability**: Quick failure recovery

## Future Architecture Evolution

### Microservices Transition
- **Service Decomposition**: Split into focused services
- **Service Mesh**: Inter-service communication
- **API Gateway**: Centralized entry point
- **Service Discovery**: Dynamic service routing

### Edge Computing
- **Local Processing**: Reduce cloud dependency
- **Edge Analytics**: Process data locally
- **Offline Capability**: Function without internet
- **Edge Security**: Local data protection

### AI/ML Integration
- **Predictive Analytics**: Forecast sensor trends
- **Anomaly Detection**: Identify unusual patterns
- **Automated Controls**: AI-driven device management
- **Energy Optimization**: Smart resource usage

This architecture provides a solid foundation for current needs while allowing for future growth and evolution.
