import React, { useState } from 'react';
import { VentilationControl } from '../../types';

interface VentilationControlProps {
  room: string;
  currentState?: boolean;
  onControl: (room: string, state: boolean) => Promise<boolean>;
}

const VentilationControlComponent: React.FC<VentilationControlProps> = ({
  room,
  currentState = false,
  onControl
}) => {
  const [isLoading, setIsLoading] = useState(false);
  const [state, setState] = useState(currentState);
  
  const handleToggle = async (newState: boolean) => {
    setIsLoading(true);
    try {
      const success = await onControl(room, newState);
      if (success) {
        setState(newState);
      }
    } catch (error) {
      console.error('Failed to control ventilation:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const containerStyle: React.CSSProperties = {
    backgroundColor: '#16213e',
    padding: '20px',
    borderRadius: '10px',
    boxShadow: '0 4px 6px rgba(0,0,0,0.3)'
  };
  
  const titleStyle: React.CSSProperties = {
    color: '#00d9ff',
    fontSize: '16px',
    fontWeight: 'bold',
    marginBottom: '15px'
  };
  
  const buttonGroupStyle: React.CSSProperties = {
    display: 'flex',
    gap: '10px'
  };
  
  const buttonStyle: React.CSSProperties = {
    flex: 1,
    padding: '12px',
    border: 'none',
    borderRadius: '5px',
    cursor: 'pointer',
    fontWeight: 'bold',
    transition: 'all 0.3s ease'
  };
  
  const onButtonStyle: React.CSSProperties = {
    ...buttonStyle,
    backgroundColor: state ? '#4ecdc4' : '#666',
    color: '#fff'
  };
  
  const offButtonStyle: React.CSSProperties = {
    ...buttonStyle,
    backgroundColor: !state && state !== null ? '#ff6b6b' : '#666',
    color: '#fff'
  };
  
  const disabledButtonStyle: React.CSSProperties = {
    ...buttonStyle,
    backgroundColor: '#333',
    color: '#666',
    cursor: 'not-allowed'
  };
  
  const statusStyle: React.CSSProperties = {
    marginTop: '10px',
    fontSize: '14px',
    color: '#999'
  };
  
  return (
    <div style={containerStyle}>
      <h3 style={titleStyle}>Ventilation Control</h3>
      <div style={buttonGroupStyle}>
        <button
          style={isLoading ? disabledButtonStyle : onButtonStyle}
          onClick={() => handleToggle(true)}
          disabled={isLoading}
        >
          {isLoading ? '...' : 'ON'}
        </button>
        <button
          style={isLoading ? disabledButtonStyle : offButtonStyle}
          onClick={() => handleToggle(false)}
          disabled={isLoading}
        >
          {isLoading ? '...' : 'OFF'}
        </button>
      </div>
      <div style={statusStyle}>
        Status: {state ? 'Ventilating' : 'Idle'}
      </div>
    </div>
  );
};

export default VentilationControlComponent;
