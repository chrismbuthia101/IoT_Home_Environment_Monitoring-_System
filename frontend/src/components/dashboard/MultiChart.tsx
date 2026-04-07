import React, { useState, useMemo } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  ReferenceLine
} from 'recharts';
import { SensorReading, TimePeriod, TIME_PERIODS } from '../../types';

interface MultiChartProps {
  data: SensorReading[];
  selectedSensors: string[];
  timePeriod: TimePeriod['value'];
  onPeriodChange: (period: TimePeriod['value']) => void;
  thresholds?: {
    low?: number;
    high?: number;
  };
}

interface ChartDataPoint {
  timestamp: string;
  time: string;
  [key: string]: string | number;
}

const MultiChart: React.FC<MultiChartProps> = ({
  data,
  selectedSensors,
  timePeriod,
  onPeriodChange,
  thresholds
}) => {
  const [hiddenSeries, setHiddenSeries] = useState<Set<string>>(new Set());
  
  // Process data for chart
  const chartData = useMemo(() => {
    const groupedData: Map<string, ChartDataPoint> = new Map();
    
    data.forEach(reading => {
      const timestamp = new Date(reading.timestamp);
      const timeKey = timestamp.toISOString();
      
      if (!groupedData.has(timeKey)) {
        groupedData.set(timeKey, {
          timestamp: timeKey,
          time: timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        });
      }
      
      const point = groupedData.get(timeKey)!;
      
      // Add sensor value based on type
      switch (reading.sensor_type) {
        case 'humidity':
          point.humidity = reading.value.value || 0;
          break;
        case 'temperature':
          point.temperature = reading.value.value || 0;
          break;
        case 'air_quality':
          point.co2 = reading.value.co2_ppm || 0;
          point.voc = reading.value.voc_ppb || 0;
          break;
      }
    });
    
    return Array.from(groupedData.values()).sort((a, b) => 
      new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
    );
  }, [data]);
  
  // Get color for each sensor type
  const getSensorColor = (sensorType: string) => {
    switch (sensorType) {
      case 'humidity': return '#00d9ff';
      case 'temperature': return '#ff6b6b';
      case 'co2': return '#4ecdc4';
      case 'voc': return '#95e77e';
      default: return '#8884d8';
    }
  };
  
  // Get Y-axis domain based on sensor types
  const getYAxisDomain = () => {
    const domains: { [key: string]: [number, number] } = {};
    
    selectedSensors.forEach(sensor => {
      switch (sensor) {
        case 'humidity':
          domains[sensor] = [0, 100];
          break;
        case 'temperature':
          domains[sensor] = [15, 35];
          break;
        case 'co2':
          domains[sensor] = [400, 1500];
          break;
        case 'voc':
          domains[sensor] = [0, 600];
          break;
        default:
          domains[sensor] = [0, 100];
      }
    });
    
    return domains;
  };
  
  const toggleSeries = (sensorType: string) => {
    const newHidden = new Set(hiddenSeries);
    if (newHidden.has(sensorType)) {
      newHidden.delete(sensorType);
    } else {
      newHidden.add(sensorType);
    }
    setHiddenSeries(newHidden);
  };
  
  const containerStyle: React.CSSProperties = {
    backgroundColor: '#16213e',
    padding: '20px',
    borderRadius: '10px',
    boxShadow: '0 4px 6px rgba(0,0,0,0.3)'
  };
  
  const headerStyle: React.CSSProperties = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '20px'
  };
  
  const titleStyle: React.CSSProperties = {
    color: '#fff',
    fontSize: '18px',
    fontWeight: 'bold'
  };
  
  const periodButtonsStyle: React.CSSProperties = {
    display: 'flex',
    gap: '10px'
  };
  
  const buttonStyle: React.CSSProperties = {
    padding: '8px 12px',
    border: 'none',
    borderRadius: '5px',
    backgroundColor: '#00d9ff',
    color: '#000',
    cursor: 'pointer',
    fontSize: '12px',
    fontWeight: 'bold'
  };
  
  const activeButtonStyle: React.CSSProperties = {
    ...buttonStyle,
    backgroundColor: '#fff'
  };
  
  const legendStyle: React.CSSProperties = {
    display: 'flex',
    gap: '15px',
    marginBottom: '15px',
    flexWrap: 'wrap'
  };
  
  const legendItemStyle: React.CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    gap: '5px',
    cursor: 'pointer',
    opacity: 0.7,
    transition: 'opacity 0.3s'
  };
  
  const activeLegendItemStyle: React.CSSProperties = {
    ...legendItemStyle,
    opacity: 1
  };
  
  return (
    <div style={containerStyle}>
      <div style={headerStyle}>
        <h3 style={titleStyle}>Sensor Trends</h3>
        <div style={periodButtonsStyle}>
          {TIME_PERIODS.map(period => (
            <button
              key={period.value}
              style={timePeriod === period.value ? activeButtonStyle : buttonStyle}
              onClick={() => onPeriodChange(period.value)}
            >
              {period.label}
            </button>
          ))}
        </div>
      </div>
      
      {/* Custom Legend */}
      <div style={legendStyle}>
        {selectedSensors.map(sensor => (
          <div
            key={sensor}
            style={hiddenSeries.has(sensor) ? legendItemStyle : activeLegendItemStyle}
            onClick={() => toggleSeries(sensor)}
          >
            <div
              style={{
                width: '12px',
                height: '12px',
                borderRadius: '2px',
                backgroundColor: getSensorColor(sensor)
              }}
            />
            <span style={{ color: '#fff', fontSize: '12px' }}>
              {sensor.charAt(0).toUpperCase() + sensor.slice(1)}
            </span>
          </div>
        ))}
      </div>
      
      <ResponsiveContainer width="100%" height={300}>
        <AreaChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#333" />
          <XAxis 
            dataKey="time" 
            stroke="#999"
            tick={{ fill: '#999', fontSize: 12 }}
          />
          <YAxis 
            stroke="#999"
            tick={{ fill: '#999', fontSize: 12 }}
            domain={getYAxisDomain()[selectedSensors[0]] || [0, 100]}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1a1a2e',
              border: '1px solid #333',
              borderRadius: '5px'
            }}
            labelStyle={{ color: '#fff' }}
          />
          
          {/* Threshold lines */}
          {thresholds?.low !== undefined && (
            <ReferenceLine
              y={thresholds.low}
              stroke="#ff6b6b"
              strokeDasharray="5 5"
              label="Low Threshold"
            />
          )}
          {thresholds?.high !== undefined && (
            <ReferenceLine
              y={thresholds.high}
              stroke="#4ecdc4"
              strokeDasharray="5 5"
              label="High Threshold"
            />
          )}
          
          {/* Sensor areas */}
          {!hiddenSeries.has('humidity') && selectedSensors.includes('humidity') && (
            <Area
              type="monotone"
              dataKey="humidity"
              stackId="1"
              stroke={getSensorColor('humidity')}
              fill={getSensorColor('humidity')}
              fillOpacity={0.6}
              strokeWidth={2}
            />
          )}
          
          {!hiddenSeries.has('temperature') && selectedSensors.includes('temperature') && (
            <Area
              type="monotone"
              dataKey="temperature"
              stackId="2"
              stroke={getSensorColor('temperature')}
              fill={getSensorColor('temperature')}
              fillOpacity={0.6}
              strokeWidth={2}
            />
          )}
          
          {!hiddenSeries.has('co2') && selectedSensors.includes('air_quality') && (
            <Area
              type="monotone"
              dataKey="co2"
              stackId="3"
              stroke={getSensorColor('co2')}
              fill={getSensorColor('co2')}
              fillOpacity={0.6}
              strokeWidth={2}
            />
          )}
          
          {!hiddenSeries.has('voc') && selectedSensors.includes('air_quality') && (
            <Area
              type="monotone"
              dataKey="voc"
              stackId="4"
              stroke={getSensorColor('voc')}
              fill={getSensorColor('voc')}
              fillOpacity={0.6}
              strokeWidth={2}
            />
          )}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default MultiChart;
