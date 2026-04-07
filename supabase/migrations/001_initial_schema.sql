-- Devices registry
CREATE TABLE devices (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  device_id TEXT UNIQUE NOT NULL,
  room TEXT NOT NULL,
  description TEXT,
  last_seen TIMESTAMPTZ,
  is_online BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Sensor readings (time-series, append-only)
CREATE TABLE sensor_readings (
  id BIGSERIAL PRIMARY KEY,
  device_id TEXT NOT NULL REFERENCES devices(device_id),
  room TEXT NOT NULL,
  sensor_type TEXT NOT NULL,  -- 'humidity', 'temperature', 'motion', 'air_quality'
  value JSONB NOT NULL,        -- flexible: {"value": 45.2, "unit": "%"} or nested
  timestamp TIMESTAMPTZ NOT NULL,
  sequence BIGINT,
  received_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_readings_device_time ON sensor_readings(device_id, timestamp DESC);
CREATE INDEX idx_readings_room_type   ON sensor_readings(room, sensor_type, timestamp DESC);

-- Alert rules
CREATE TABLE alert_rules (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  room TEXT NOT NULL,
  sensor_type TEXT NOT NULL,
  condition TEXT NOT NULL,         -- 'gt', 'lt', 'eq'
  threshold NUMERIC NOT NULL,
  field TEXT NOT NULL,             -- which field in value JSONB to compare
  message_template TEXT NOT NULL,
  enabled BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Alert log
CREATE TABLE alerts (
  id BIGSERIAL PRIMARY KEY,
  rule_id UUID REFERENCES alert_rules(id),
  reading_id BIGINT REFERENCES sensor_readings(id),
  room TEXT NOT NULL,
  sensor_type TEXT NOT NULL,
  message TEXT NOT NULL,
  value JSONB NOT NULL,
  triggered_at TIMESTAMPTZ DEFAULT NOW(),
  acknowledged BOOLEAN DEFAULT FALSE
);

-- Enable Realtime on sensor_readings and alerts
ALTER PUBLICATION supabase_realtime ADD TABLE sensor_readings;
ALTER PUBLICATION supabase_realtime ADD TABLE alerts;
