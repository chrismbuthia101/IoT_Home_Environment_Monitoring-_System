INSERT INTO devices (device_id, room, description) VALUES
  ('edge-living_room', 'living_room', 'Living room edge node'),
  ('edge-bedroom',     'bedroom',     'Bedroom edge node'),
  ('edge-kitchen',     'kitchen',     'Kitchen edge node')
ON CONFLICT DO NOTHING;

INSERT INTO alert_rules (room, sensor_type, condition, threshold, field, message_template) VALUES
  ('living_room', 'humidity',    'gt', 70, 'value',   'Living room humidity too high: {value}%'),
  ('living_room', 'humidity',    'lt', 30, 'value',   'Living room humidity too low: {value}%'),
  ('living_room', 'air_quality', 'gt', 1000, 'co2_ppm', 'CO2 level elevated: {value} ppm'),
  ('kitchen',     'air_quality', 'gt', 800,  'co2_ppm', 'Kitchen CO2 elevated: {value} ppm');
