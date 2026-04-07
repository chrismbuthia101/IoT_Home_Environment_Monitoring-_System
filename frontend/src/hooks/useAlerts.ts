import { useState, useEffect, useCallback } from 'react';
import { supabase } from '../lib/supabase';
import { Alert } from '../types';

interface UseAlertsReturn {
  alerts: Alert[];
  unacknowledgedCount: number;
  isLoading: boolean;
  error: string | null;
  acknowledge: (alertId: number) => Promise<boolean>;
  refresh: () => Promise<void>;
}

export const useAlerts = (): UseAlertsReturn => {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const apiUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
  
  const fetchAlerts = useCallback(async () => {
    try {
      setError(null);
      
      // Subscribe to alerts table changes
      const channel = supabase
        .channel('alerts_changes')
        .on(
          'postgres_changes',
          {
            event: 'INSERT',
            schema: 'public',
            table: 'alerts'
          },
          (payload) => {
            console.log('New alert received:', payload.new);
            setAlerts(prev => [payload.new as Alert, ...prev.slice(0, 49)]); // Keep latest 50
          }
        )
        .subscribe();
      
      // Load initial alerts
      const response = await fetch(`${apiUrl}/alerts?limit=50`);
      if (!response.ok) {
        throw new Error('Failed to fetch alerts');
      }
      
      const data = await response.json();
      setAlerts(data);
      
      return () => {
        supabase.removeChannel(channel);
      };
      
    } catch (err) {
      console.error('Error fetching alerts:', err);
      setError('Failed to load alerts');
    } finally {
      setIsLoading(false);
    }
  }, [apiUrl]);
  
  const acknowledge = useCallback(async (alertId: number): Promise<boolean> => {
    try {
      const response = await fetch(`${apiUrl}/alerts/${alertId}/ack`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ acknowledged: true }),
      });
      
      if (!response.ok) {
        throw new Error('Failed to acknowledge alert');
      }
      
      // Update local state
      setAlerts(prev => 
        prev.map(alert => 
          alert.id === alertId 
            ? { ...alert, acknowledged: true }
            : alert
        )
      );
      
      return true;
    } catch (err) {
      console.error('Error acknowledging alert:', err);
      return false;
    }
  }, [apiUrl]);
  
  const refresh = useCallback(async () => {
    setIsLoading(true);
    await fetchAlerts();
  }, [fetchAlerts]);
  
  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);
  
  const unacknowledgedCount = alerts.filter(alert => !alert.acknowledged).length;
  
  return {
    alerts,
    unacknowledgedCount,
    isLoading,
    error,
    acknowledge,
    refresh
  };
};
