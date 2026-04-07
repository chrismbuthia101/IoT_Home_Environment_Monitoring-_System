import { useState, useEffect, useCallback } from 'react';
import { Device } from '../types';

interface UseDevicesReturn {
  devices: Device[];
  isLoading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

export const useDevices = (): UseDevicesReturn => {
  const [devices, setDevices] = useState<Device[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const apiUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
  
  const fetchDevices = useCallback(async () => {
    try {
      setError(null);
      
      const response = await fetch(`${apiUrl}/devices`);
      if (!response.ok) {
        throw new Error('Failed to fetch devices');
      }
      
      const data = await response.json();
      setDevices(data);
      
    } catch (err) {
      console.error('Error fetching devices:', err);
      setError('Failed to load devices');
    } finally {
      setIsLoading(false);
    }
  }, [apiUrl]);
  
  const refresh = useCallback(async () => {
    setIsLoading(true);
    await fetchDevices();
  }, [fetchDevices]);
  
  useEffect(() => {
    fetchDevices();
    
    // Poll devices every 15 seconds for status updates
    const interval = setInterval(fetchDevices, 15000);
    
    return () => clearInterval(interval);
  }, [fetchDevices]);
  
  return {
    devices,
    isLoading,
    error,
    refresh
  };
};
