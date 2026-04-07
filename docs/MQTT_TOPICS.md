# MQTT Topics Reference

## Topic Schema

The MQTT broker uses a hierarchical topic structure for organizing sensor data and control commands.

## Data Topics (Sensor Readings)

### Format
```
home/{room}/{sensor_type}
```

### Examples
```
home/living_room/humidity
home/living_room/temperature
home/living_room/motion
home/living_room/air_quality
home/bedroom/temperature
home/bedroom/motion
home/kitchen/temperature
home/kitchen/air_quality
```

### Payload Format
```json
{
  "device_id": "edge-living_room",
  "room": "living_room",
  "sensor_type": "humidity",
  "value": {
    "value": 45.5,
    "unit": "%",
    "humidifier": true
  },
  "timestamp": "2026-04-07T03:30:00.000Z",
  "sequence": 12345
}
```

### Sensor-Specific Value Formats

#### Humidity Sensor
```json
{
  "value": 45.5,
  "unit": "%",
  "humidifier": true
}
```

#### Temperature Sensor
```json
{
  "value": 22.5,
  "unit": "°C"
}
```

#### Motion Sensor
```json
{
  "detected": true,
  "last_trigger": "2026-04-07T03:30:00.000Z"
}
```

#### Air Quality Sensor
```json
{
  "co2_ppm": 450.0,
  "voc_ppb": 120.5,
  "ventilation": true
}
```

## Control Topics (Commands)

### Format
```
home/{room}/control/{command}
```

### Examples
```
home/living_room/control/humidifier
home/living_room/control/threshold
home/living_room/control/ventilation
home/kitchen/control/ventilation
```

### Control Commands

#### Humidifier Control
**Topic**: `home/{room}/control/humidifier`

**Payload**:
```json
{
  "state": true
}
```

**Response**: No direct response - state change reflected in next sensor reading

#### Threshold Control
**Topic**: `home/{room}/control/threshold`

**Payload**:
```json
{
  "low": 35.0,
  "high": 65.0
}
```

**Response**: No direct response - new thresholds applied immediately

#### Ventilation Control
**Topic**: `home/{room}/control/ventilation`

**Payload**:
```json
{
  "state": true
}
```

**Response**: No direct response - state change reflected in next sensor reading

## Quality of Service (QoS)

### Data Topics
- **QoS 1**: At least once delivery
- Ensures no sensor readings are lost
- Automatic retry on failed delivery

### Control Topics
- **QoS 1**: At least once delivery
- Ensures control commands are not lost
- Prevents missed device state changes

## Message Retention

### Data Topics
- **No Retention**: Messages are not retained
- Latest state comes from live sensor readings
- Historical data stored in database

### Control Topics
- **No Retention**: Commands are not retained
- Device state maintained locally
- Commands are actioned immediately

## Wildcard Subscriptions

### Server Subscription
```
home/+/+        # All sensor data
home/+/control/+ # All control commands
home/#          # All topics (data + control)
```

### Room-Specific Subscriptions
```
home/living_room/+        # All living room sensor data
home/living_room/control/+ # All living room control commands
```

### Sensor-Type Subscriptions
```
home/+/humidity        # All humidity sensors
home/+/air_quality     # All air quality sensors
```

## Message Size Limits

- **Maximum Payload**: 256 KB (default Mosquitto limit)
- **Typical Sensor Reading**: ~200 bytes
- **Typical Control Command**: ~50 bytes
- **Recommended**: Keep payloads under 1 KB for reliability

## Security Considerations

### Authentication
- **Development**: Allow anonymous connections
- **Production**: Implement username/password authentication
- **TLS**: Use SSL/TLS for encrypted communication

### Authorization
- **Topic ACLs**: Restrict access to specific topics
- **Device Isolation**: Each device can only publish to its topics
- **Control Protection**: Restrict who can send control commands

### Example ACL Configuration
```
# Allow edge devices to publish sensor data
user edge_publisher
topic write home/+/+
topic read home/+/control/+

# Allow server to subscribe to all topics
user server_subscriber
topic read home/#

# Allow dashboard to send control commands
user dashboard
topic write home/+/control/+
topic read home/+/+
```

## Error Handling

### Connection Errors
- **Automatic Reconnect**: Exponential backoff (1s, 2s, 4s, max 60s)
- **Message Buffering**: Local SQLite buffer during outages
- **State Recovery**: Replay buffered messages on reconnection

### Message Errors
- **Invalid JSON**: Log error and continue
- **Missing Fields**: Log warning and discard
- **Type Errors**: Log error and discard
- **Validation Errors**: Log warning and use defaults

## Performance Considerations

### Message Rate
- **Sensor Readings**: 5-second intervals (configurable)
- **Control Commands**: Event-driven
- **Maximum Rate**: ~20 messages/second per room
- **Broker Capacity**: Thousands of concurrent connections

### Network Optimization
- **Message Compression**: Not needed for small payloads
- **Batch Publishing**: Not applicable (real-time requirements)
- **Connection Pooling**: Reuse MQTT connections
- **Keepalive**: 60-second keepalive packets

## Monitoring and Debugging

### Topic Monitoring
```bash
# Subscribe to all topics
mosquitto_sub -h localhost -t "home/#" -v

# Subscribe to specific room
mosquitto_sub -h localhost -t "home/living_room/#" -v

# Subscribe to control topics only
mosquitto_sub -h localhost -t "home/+/control/+" -v
```

### Message Publishing
```bash
# Test control command
mosquitto_pub -h localhost -t "home/living_room/control/humidifier" -m '{"state": true}'

# Test with QoS
mosquitto_pub -h localhost -t "home/living_room/control/humidifier" -m '{"state": true}' -q 1
```

### Broker Statistics
```bash
# Get broker stats
mosquitto_ctrl stats

# List connected clients
mosquitto_ctrl list clients

# Get broker status
mosquitto_ctrl status
```

## Troubleshooting

### Common Issues

#### Messages Not Received
- Check topic subscriptions match published topics
- Verify QoS levels are compatible
- Check broker ACLs if authentication enabled
- Monitor broker logs for connection issues

#### Control Commands Not Working
- Verify topic format is correct
- Check device is subscribed to control topics
- Monitor device logs for command processing
- Test with mosquitto_pub directly

#### Performance Issues
- Reduce message frequency if broker overloaded
- Check network latency between components
- Monitor broker memory and CPU usage
- Consider broker clustering for high load

### Debug Commands
```bash
# Enable verbose logging
mosquitto -v -c mosquitto.conf

# Test message flow
mosquitto_sub -h localhost -t "home/#" -v &
mosquitto_pub -h localhost -t "home/test/topic" -m "test message"

# Check broker configuration
mosquitto_conf -c mosquitto.conf
```
