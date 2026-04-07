import { useState, useEffect, useCallback } from 'react';
import { SensorReading, ReadingStats, TimePeriod } from '../types';

interface UseHistoricalDataProps {
  room: string;
  sensorType: string;
  period?: TimePeriod['value'];
}

interface UseHistoricalDataReturn {
  data: SensorReading[];
  stats: ReadingStats | null;
  isLoading: boolean;
  error: string | null;
  fetchMore: () => Promise<void>;
  hasMore: boolean;
}

export const useHistoricalData = ({ 
  room, 
  sensorType, 
  period = '24h' 
}: UseHistoricalDataProps): UseHistoricalDataReturn => {
  const [data, setData] = useState<SensorReading[]>([]);
  const [stats, setStats] = useState<ReadingStats | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  
  const apiUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
  
  const calculateTimeRange = useCallback((period: TimePeriod['value']) => {
    const now = new Date();
    let fromTime: Date;
    
    switch (period) {
      case '1h':
        fromTime = new Date(now.getTime() - 60 * 60 * 1000);
        break;
      case '6h':
        fromTime = new Date(now.getTime() - 6 * 60 * 60 * 1000);
        break;
      case '24h':
        fromTime = new Date(now.getTime() - 24 * 60 * 60 * 1000);
        break;
      case '7d':
        fromTime = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
        break;
      default:
        fromTime = new Date(now.getTime() - 24 * 60 * 60 * 1000);
    }
    
    return {
      from: fromTime.toISOString(),
      to: now.toISOString()
    };
  }, []);
  
  const fetchData = useCallback(async (pageNum: number = 1, reset: boolean = false) => {
    try {
      setIsLoading(true);
      setError(null);
      
      const timeRange = calculateTimeRange(period);
      const limit = 100;
      
      const readingsResponse = await fetch(
        `${apiUrl}/readings?room=${room}&sensor_type=${sensorType}&` +
        `from=${timeRange.from}&to=${timeRange.to}&limit=${limit}&page=${pageNum}`
      );
      
      if (!readingsResponse.ok) {
        throw new Error('Failed to fetch readings');
      }
      
      const readingsData = await readingsResponse.json();
      
      if (reset) {
        setData(readingsData.data);
      } else {
        setData(prev => [...prev, ...readingsData.data]);
      }
      
      setHasMore(readingsData.data.length === limit && readingsData.total > pageNum * limit);
      
      // Fetch stats
      const statsResponse = await fetch(
        `${apiUrl}/readings/stats?room=${room}&sensor_type=${sensorType}&period=${period}`
      );
      
      if (statsResponse.ok) {
        const statsData = await statsResponse.json();
        setStats(statsData);
      }
      
    } catch (err) {
      console.error('Error fetching historical data:', err);
      setError('Failed to load historical data');
    } finally {
      setIsLoading(false);
    }
  }, [room, sensorType, period, apiUrl, calculateTimeRange]);
  
  const fetchMore = useCallback(async () => {
    if (!hasMore || isLoading) return;
    
    const nextPage = page + 1;
    setPage(nextPage);
    await fetchData(nextPage, false);
  }, [hasMore, isLoading, page, fetchData]);
  
  const refresh = useCallback(async () => {
    setPage(1);
    await fetchData(1, true);
  }, [fetchData]);
  
  useEffect(() => {
    refresh();
  }, [room, sensorType, period, refresh]);
  
  return {
    data,
    stats,
    isLoading,
    error,
    fetchMore,
    hasMore
  };
};
