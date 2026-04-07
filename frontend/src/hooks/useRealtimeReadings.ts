import { useState, useEffect, useRef, useCallback } from 'react';
import { RealtimeChannel } from '@supabase/supabase-js';
import { supabase } from '../lib/supabase';
import { SensorReading, WebSocketMessage } from '../types';

interface UseRealtimeReadingsReturn {
  readings: Record<string, Record<string, SensorReading[]>>;
  isConnected: boolean;
  error: string | null;
}

export const useRealtimeReadings = (): UseRealtimeReadingsReturn => {
  const [readings, setReadings] = useState<Record<string, Record<string, SensorReading[]>>>({});
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Use refs to avoid re-renders for every message
  const readingsRef = useRef(readings);
  const debounceTimerRef = useRef<NodeJS.Timeout>();
  const channelRef = useRef<RealtimeChannel>();

  readingsRef.current = readings;

  // Batch state updates to avoid excessive re-renders
  const batchUpdateReadings = useCallback((newReadings: Record<string, Record<string, SensorReading[]>>) => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    debounceTimerRef.current = setTimeout(() => {
      setReadings(prev => ({ ...prev, ...newReadings }));
    }, 200);
  }, []);

  // Maintain rolling buffer of last 50 readings per room+sensor_type
  const addToBuffer = useCallback((reading: SensorReading) => {
    const { room, sensor_type } = reading;

    setReadings(prev => {
      const roomReadings = { ...prev[room] };
      const sensorReadings = roomReadings[sensor_type] || [];

      // Add new reading and keep only last 50
      const updatedReadings = [...sensorReadings, reading].slice(-50);
      roomReadings[sensor_type] = updatedReadings;

      return {
        ...prev,
        [room]: roomReadings
      };
    });
  }, []);

  useEffect(() => {
    const setupSubscription = async () => {
      try {
        setError(null);

        // Subscribe to sensor_readings table changes
        const channel = supabase
          .channel('sensor_readings_changes')
          .on(
            'postgres_changes',
            {
              event: 'INSERT',
              schema: 'public',
              table: 'sensor_readings'
            },
            (payload) => {
              console.log('New reading received:', payload.new);
              addToBuffer(payload.new as SensorReading);
            }
          )
          .subscribe((status) => {
            if (status === 'SUBSCRIBED') {
              setIsConnected(true);
              console.log('Connected to Supabase Realtime');
            } else if (status === 'CHANNEL_ERROR') {
              setError('Failed to connect to Supabase Realtime');
              setIsConnected(false);
            }
          });

        channelRef.current = channel;

        // Load initial latest readings
        const { data, error } = await supabase.rpc('get_latest_readings');
        if (error) {
          console.error('Error loading latest readings:', error);
          setError('Failed to load initial data');
        } else if (data) {
          // Transform the data to match our expected structure
          const transformedData: Record<string, Record<string, SensorReading[]>> = {};
          Object.keys(data).forEach(room => {
            transformedData[room] = {};
            Object.keys(data[room]).forEach(sensorType => {
              transformedData[room][sensorType] = [data[room][sensorType]];
            });
          });
          setReadings(transformedData);
        }

      } catch (err) {
        console.error('Error setting up subscription:', err);
        setError('Failed to setup real-time connection');
        setIsConnected(false);
      }
    };

    setupSubscription();

    // Cleanup
    return () => {
      if (channelRef.current) {
        supabase.removeChannel(channelRef.current);
      }
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }
    };
  }, [addToBuffer]);

  return {
    readings,
    isConnected,
    error
  };
};
