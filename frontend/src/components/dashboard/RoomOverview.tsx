import React from 'react';
import { SensorReading, Device } from '../../types';
import SensorCard from './SensorCard';

interface RoomOverviewProps {
  room: string;
  devices: Device[];
  readings: Record<string, SensorReading>;
  onSensorClick?: (sensorType: string) => void;
}

const RoomOverview: React.FC<RoomOverviewProps> = ({
  room,
  devices,
  readings,
  onSensorClick
}) => {
  // Get device for this room
  const roomDevice = devices.find(device => device.room === room);
  
  // Define sensors for this room
  const roomSensors = ['humidity', 'temperature', 'motion', 'air_quality'];
  
  const containerStyle: React.CSSProperties = {
    backgroundColor: '#1a1a2e',
    borderRadius: '10px',
    padding: '20px',
    marginBottom: '20px'
  };
  
  const headerStyle: React.CSSProperties = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '20px'
  };
  
  const titleStyle: React.CSSProperties = {
    color: '#00d9ff',
    fontSize: '24px',
    fontWeight: 'bold',
    textTransform: 'capitalize'
  };
  
  const statusStyle: React.CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    gap: '8px'
  };
  
  const statusDotStyle: React.CSSProperties = {
    width: '12px',
    height: '12px',
    borderRadius: '50%',
    backgroundColor: roomDevice?.is_online ? '#4caf50' : '#f44336'
  };
  
  const statusTextStyle: React.CSSProperties = {
    color: '#fff',
    fontSize: '14px'
  };
  
  const sensorsGridStyle: React.CSSProperties = {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
    gap: '15px'
  };
  
  return (
    <div style={containerStyle}>
      <div style={headerStyle}>
        <h2 style={titleStyle}>{room}</h2>
        <div style={statusStyle}>
          <div style={statusDotStyle} />
          <span style={statusTextStyle}>
            {roomDevice?.is_online ? 'Online' : 'Offline'}
          </span>
        </div>
      </div>
      
      <div style={sensorsGridStyle}>
        {roomSensors.map(sensorType => (
          <SensorCard
            key={sensorType}
            reading={readings[sensorType] || null}
            device={roomDevice || null}
            sensorType={sensorType}
            room={room}
            onClick={() => onSensorClick?.(sensorType)}
          />
        ))}
      </div>
    </div>
  );
};

export default RoomOverview;
