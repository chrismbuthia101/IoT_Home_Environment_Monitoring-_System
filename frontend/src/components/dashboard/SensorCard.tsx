import React from 'react';
import { SensorReading, Device } from '../../types';

interface SensorCardProps {
  reading: SensorReading | null;
  device: Device | null;
  sensorType: string;
  room: string;
  onClick?: () => void;
}

const SensorCard: React.FC<SensorCardProps> = ({ 
  reading, 
  device, 
  sensorType, 
  room,
  onClick 
}) => {
  const getSensorIcon = (type: string) => {
    switch (type) {
      case 'humidity':
        return (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/>
          </svg>
        );
      case 'temperature':
        return (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>
          </svg>
        );
      case 'motion':
        return (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"/>
            <path d="M12 6v6l4 2"/>
          </svg>
        );
      case 'air_quality':
        return (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7z"/>
            <circle cx="12" cy="12" r="3"/>
          </svg>
        );
      default:
        return (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="8" x2="12" y2="12"/>
            <line x1="12" y1="16" x2="12.01" y2="16"/>
          </svg>
        );
    }
  };
  
  const getDisplayValue = () => {
    if (!reading) return 'No data';
    
    switch (sensorType) {
      case 'humidity':
        return `${reading.value.value?.toFixed(1)}%`;
      case 'temperature':
        return `${reading.value.value?.toFixed(1)}°C`;
      case 'motion':
        return reading.value.detected ? 'Motion' : 'Clear';
      case 'air_quality':
        return `CO2: ${reading.value.co2_ppm?.toFixed(0)}ppm`;
      default:
        return 'Unknown';
    }
  };
  
  const getStatusColor = () => {
    if (!device || !device.is_online) return '#666'; // Gray for offline
    if (!reading) return '#666'; // Gray for no data
    
    // Check for alerts based on sensor type and value
    switch (sensorType) {
      case 'humidity':
        const humidity = reading.value.value || 0;
        if (humidity > 70 || humidity < 30) return '#f44336'; // Red for alert
        if (humidity > 60 || humidity < 40) return '#ff9800'; // Amber for warning
        return '#4caf50'; // Green for normal
      case 'temperature':
        const temp = reading.value.value || 0;
        if (temp > 28 || temp < 18) return '#f44336';
        if (temp > 25 || temp < 20) return '#ff9800';
        return '#4caf50';
      case 'motion':
        return reading.value.detected ? '#ff9800' : '#4caf50';
      case 'air_quality':
        const co2 = reading.value.co2_ppm || 0;
        if (co2 > 1000) return '#f44336';
        if (co2 > 800) return '#ff9800';
        return '#4caf50';
      default:
        return '#4caf50';
    }
  };
  
  const getLastUpdated = () => {
    if (!reading) return 'Never';
    
    const now = new Date();
    const readingTime = new Date(reading.timestamp);
    const diffMs = now.getTime() - readingTime.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    
    return `${Math.floor(diffHours / 24)}d ago`;
  };
  
  const getTrend = () => {
    // This would require historical data - simplified for now
    return null;
  };
  
  const cardStyle: React.CSSProperties = {
    backgroundColor: '#16213e',
    border: `2px solid ${getStatusColor()}`,
    borderRadius: '10px',
    padding: '20px',
    cursor: onClick ? 'pointer' : 'default',
    transition: 'all 0.3s ease',
    boxShadow: '0 4px 6px rgba(0,0,0,0.3)',
    minHeight: '150px'
  };
  
  const headerStyle: React.CSSProperties = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '15px'
  };
  
  const titleStyle: React.CSSProperties = {
    fontSize: '14px',
    fontWeight: 'bold',
    textTransform: 'capitalize',
    color: '#00d9ff'
  };
  
  const valueStyle: React.CSSProperties = {
    fontSize: '28px',
    fontWeight: 'bold',
    margin: '10px 0',
    color: '#fff'
  };
  
  const metaStyle: React.CSSProperties = {
    fontSize: '12px',
    color: '#999'
  };
  
  return (
    <div style={cardStyle} onClick={onClick}>
      <div style={headerStyle}>
        <div style={titleStyle}>
          {getSensorIcon(sensorType)}
          <span style={{ marginLeft: '8px' }}>{sensorType.replace('_', ' ')}</span>
        </div>
        <div style={{ 
          width: '8px', 
          height: '8px', 
          borderRadius: '50%', 
          backgroundColor: getStatusColor() 
        }} />
      </div>
      
      <div style={valueStyle}>
        {getDisplayValue()}
      </div>
      
      <div style={metaStyle}>
        <div>{room}</div>
        <div>{getLastUpdated()}</div>
        {device && !device.is_online && <div style={{ color: '#f44336' }}>Offline</div>}
      </div>
    </div>
  );
};

export default SensorCard;
