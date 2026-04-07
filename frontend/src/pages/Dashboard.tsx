import React, { useState } from 'react';
import { useRealtimeReadings, useDevices, useAlerts } from '../hooks';
import RoomOverview from '../components/dashboard/RoomOverview';
import MultiChart from '../components/dashboard/MultiChart';
import HumidifierControl from '../components/controls/HumidifierControl';
import VentilationControl from '../components/controls/VentilationControl';
import { SensorReading, Device, Alert, TimePeriod } from '../types';

const Dashboard: React.FC = () => {
  const [selectedRoom, setSelectedRoom] = useState<string>('all');
  const [selectedSensors, setSelectedSensors] = useState<string[]>(['humidity', 'temperature']);
  const [timePeriod, setTimePeriod] = useState<TimePeriod['value']>('24h');

  const { readings, isConnected: realtimeConnected, error: realtimeError } = useRealtimeReadings();
  const { devices, isLoading: devicesLoading } = useDevices();
  const { alerts, unacknowledgedCount } = useAlerts();

  // Get unique rooms from devices
  const rooms = React.useMemo(() => {
    const uniqueRooms = [...new Set(devices.map(device => device.room))];
    return ['all', ...uniqueRooms];
  }, [devices]);

  // Filter readings based on selected room
  const filteredReadings = React.useMemo(() => {
    if (selectedRoom === 'all') {
      return readings;
    }

    const filtered: Record<string, Record<string, SensorReading[]>> = {};
    Object.keys(readings).forEach(room => {
      if (room === selectedRoom) {
        filtered[room] = readings[room];
      }
    });
    return filtered;
  }, [readings, selectedRoom]);

  // Flatten readings for chart
  const chartData = React.useMemo(() => {
    const allReadings: SensorReading[] = [];
    Object.values(filteredReadings).forEach(roomReadings => {
      Object.values(roomReadings).forEach(sensorReadings => {
        if (Array.isArray(sensorReadings)) {
          allReadings.push(...sensorReadings);
        } else {
          allReadings.push(sensorReadings);
        }
      });
    });
    return allReadings;
  }, [filteredReadings]);

  // Handle humidifier control
  const handleHumidifierControl = async (room: string, state: boolean): Promise<boolean> => {
    try {
      const apiUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
      const response = await fetch(`${apiUrl}/control/humidifier`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ room, state }),
      });

      return response.ok;
    } catch (error) {
      console.error('Failed to control humidifier:', error);
      return false;
    }
  };

  // Handle ventilation control
  const handleVentilationControl = async (room: string, state: boolean): Promise<boolean> => {
    try {
      const apiUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
      const response = await fetch(`${apiUrl}/control/ventilation`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ room, state }),
      });

      return response.ok;
    } catch (error) {
      console.error('Failed to control ventilation:', error);
      return false;
    }
  };

  const containerStyle: React.CSSProperties = {
    minHeight: '100vh',
    backgroundColor: '#1a1a2e',
    color: '#fff',
    padding: '20px',
    fontFamily: 'Arial, sans-serif'
  };

  const headerStyle: React.CSSProperties = {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '30px'
  };

  const titleStyle: React.CSSProperties = {
    color: '#00d9ff',
    fontSize: '32px',
    fontWeight: 'bold'
  };

  const statusStyle: React.CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    gap: '15px'
  };

  const statusDotStyle: React.CSSProperties = {
    width: '10px',
    height: '10px',
    borderRadius: '50%',
    backgroundColor: realtimeConnected ? '#4caf50' : '#f44336'
  };

  const alertBadgeStyle: React.CSSProperties = {
    backgroundColor: '#f44336',
    color: '#fff',
    padding: '5px 10px',
    borderRadius: '15px',
    fontSize: '12px',
    fontWeight: 'bold'
  };

  const controlsStyle: React.CSSProperties = {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
    gap: '20px',
    marginBottom: '30px'
  };

  const roomSelectorStyle: React.CSSProperties = {
    display: 'flex',
    gap: '10px',
    marginBottom: '20px',
    flexWrap: 'wrap'
  };

  const roomButtonStyle: React.CSSProperties = {
    padding: '8px 16px',
    border: 'none',
    borderRadius: '5px',
    backgroundColor: '#666',
    color: '#fff',
    cursor: 'pointer',
    transition: 'background-color 0.3s'
  };

  const activeRoomButtonStyle: React.CSSProperties = {
    ...roomButtonStyle,
    backgroundColor: '#00d9ff',
    color: '#000'
  };

  const errorStyle: React.CSSProperties = {
    backgroundColor: '#f44336',
    color: '#fff',
    padding: '15px',
    borderRadius: '5px',
    marginBottom: '20px'
  };

  if (realtimeError) {
    return (
      <div style={containerStyle}>
        <div style={errorStyle}>
          <h3>Connection Error</h3>
          <p>{realtimeError}</p>
        </div>
      </div>
    );
  }

  return (
    <div style={containerStyle}>
      <header style={headerStyle}>
        <h1 style={titleStyle}>IoT Home Monitoring</h1>
        <div style={statusStyle}>
          <div style={statusDotStyle} />
          <span>{realtimeConnected ? 'Connected' : 'Disconnected'}</span>
          {unacknowledgedCount > 0 && (
            <div style={alertBadgeStyle}>
              {unacknowledgedCount} Alerts
            </div>
          )}
        </div>
      </header>

      {/* Room Selector */}
      <div style={roomSelectorStyle}>
        {rooms.map(room => (
          <button
            key={room}
            style={selectedRoom === room ? activeRoomButtonStyle : roomButtonStyle}
            onClick={() => setSelectedRoom(room)}
          >
            {room.charAt(0).toUpperCase() + room.slice(1)}
          </button>
        ))}
      </div>

      {/* Room Overviews */}
      {Object.keys(filteredReadings).map(room => {
        // Extract latest reading from each sensor array
        const latestReadings: Record<string, SensorReading> = {};
        Object.keys(filteredReadings[room]).forEach(sensorType => {
          const readings = filteredReadings[room][sensorType];
          latestReadings[sensorType] = readings[readings.length - 1];
        });

        return (
          <RoomOverview
            key={room}
            room={room}
            devices={devices}
            readings={latestReadings}
            onSensorClick={(sensorType) => {
              setSelectedSensors(prev =>
                prev.includes(sensorType)
                  ? prev.filter(s => s !== sensorType)
                  : [...prev, sensorType]
              );
            }}
          />
        );
      })}

      {/* Controls */}
      <div style={controlsStyle}>
        {(selectedRoom === 'all' ? rooms.slice(1) : [selectedRoom]).map(room => (
          <div key={room} style={{ display: 'flex', gap: '20px', flexDirection: 'column' }}>
            <HumidifierControl
              room={room}
              onControl={handleHumidifierControl}
            />
            {(room === 'living_room' || room === 'kitchen') && (
              <VentilationControl
                room={room}
                onControl={handleVentilationControl}
              />
            )}
          </div>
        ))}
      </div>

      {/* Chart */}
      {chartData.length > 0 && (
        <MultiChart
          data={chartData}
          selectedSensors={selectedSensors}
          timePeriod={timePeriod}
          onPeriodChange={setTimePeriod}
        />
      )}

      {/* Recent Alerts */}
      {alerts.slice(0, 3).map(alert => (
        <div key={alert.id} style={{
          backgroundColor: '#16213e',
          border: '1px solid #f44336',
          borderRadius: '5px',
          padding: '15px',
          marginBottom: '10px'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <div>
              <strong>{alert.room} - {alert.sensor_type}</strong>
              <p>{alert.message}</p>
              <small>{new Date(alert.triggered_at).toLocaleString()}</small>
            </div>
            {!alert.acknowledged && (
              <button style={{
                padding: '5px 10px',
                backgroundColor: '#f44336',
                color: '#fff',
                border: 'none',
                borderRadius: '3px',
                cursor: 'pointer'
              }}>
                Acknowledge
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};

export default Dashboard;
