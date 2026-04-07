// TypeScript types for the IoT Home Monitoring System

export interface Device {
  id: string;
  device_id: string;
  room: string;
  description?: string;
  last_seen?: string;
  is_online: boolean;
  created_at: string;
}

export interface SensorReading {
  id: number;
  device_id: string;
  room: string;
  sensor_type: 'humidity' | 'temperature' | 'motion' | 'air_quality';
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
}

export interface Alert {
  id: number;
  rule_id: string;
  reading_id: number;
  room: string;
  sensor_type: string;
  message: string;
  value: SensorValue;
  triggered_at: string;
  acknowledged: boolean;
}

export interface AlertRule {
  id: string;
  room: string;
  sensor_type: string;
  condition: 'gt' | 'lt' | 'eq';
  threshold: number;
  field: string;
  message_template: string;
  enabled: boolean;
  created_at: string;
}

export interface ReadingStats {
  min_value: number;
  max_value: number;
  avg_value: number;
  stddev_value: number;
  count: number;
}

export interface LatestReadingsResponse {
  data: Record<string, Record<string, SensorReading>>;
}

export interface ReadingsResponse {
  data: SensorReading[];
  total: number;
  page: number;
  limit: number;
}

export interface HealthResponse {
  status: string;
  mqtt_connected: boolean;
  database_connected: boolean;
  uptime_seconds: number;
}

// Control interfaces
export interface HumidifierControl {
  room: string;
  state: boolean;
}

export interface ThresholdControl {
  room: string;
  low: number;
  high: number;
}

export interface VentilationControl {
  room: string;
  state: boolean;
}

// WebSocket message types
export interface WebSocketMessage {
  type: 'connection' | 'alert' | 'ping' | 'pong';
  data: any;
  timestamp: string;
}

// UI state interfaces
export interface RoomOverview {
  room: string;
  devices: Device[];
  latestReadings: Record<string, SensorReading>;
  alerts: Alert[];
  online: boolean;
}

export interface ChartDataPoint {
  timestamp: string;
  value: number;
  sensorType: string;
}

export interface TimePeriod {
  label: string;
  value: '1h' | '6h' | '24h' | '7d';
}

export const TIME_PERIODS: TimePeriod[] = [
  { label: '1 Hour', value: '1h' },
  { label: '6 Hours', value: '6h' },
  { label: '24 Hours', value: '24h' },
  { label: '7 Days', value: '7d' }
];
