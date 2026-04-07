"""
Modbus Client - Connects to the Modbus server to read sensor data
"""

import logging
import time
from typing import Dict, Any, Optional
from pymodbus.client import ModbusTcpClient

logger = logging.getLogger(__name__)

class ModbusClient:
    """Modbus TCP client for reading sensor data"""
    
    def __init__(self, host: str = "localhost", port: int = 5020):
        self.host = host
        self.port = port
        self.client = ModbusTcpClient(host, port)
        self.connected = False
        self.last_connection_attempt = 0
        self.connection_retry_interval = 5  # seconds
    
    def connect(self) -> bool:
        """Connect to Modbus server"""
        try:
            if self.client.connect():
                self.connected = True
                logger.info(f"Connected to Modbus server at {self.host}:{self.port}")
                return True
            else:
                self.connected = False
                logger.error(f"Failed to connect to Modbus server at {self.host}:{self.port}")
                return False
        except Exception as e:
            self.connected = False
            logger.error(f"Error connecting to Modbus server: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from Modbus server"""
        try:
            self.client.close()
            self.connected = False
            logger.info("Disconnected from Modbus server")
        except Exception as e:
            logger.error(f"Error disconnecting from Modbus server: {e}")
    
    def ensure_connected(self) -> bool:
        """Ensure connection is active, reconnect if needed"""
        current_time = time.time()
        
        if not self.connected:
            if current_time - self.last_connection_attempt > self.connection_retry_interval:
                self.last_connection_attempt = current_time
                return self.connect()
            return False
        
        # Test connection with a simple read
        try:
            result = self.client.read_holding_registers(0, 1, slave=1)
            if result.isError():
                self.connected = False
                logger.warning("Modbus connection test failed")
                return False
        except Exception:
            self.connected = False
            logger.warning("Modbus connection test failed")
            return False
        
        return True
    
    def get_data(self) -> Optional[Dict[str, Any]]:
        """Read sensor data from Modbus server"""
        if not self.ensure_connected():
            return None
        
        try:
            # Read humidity and thresholds from holding registers (address 3)
            humidity_result = self.client.read_holding_registers(0, 3, slave=1)
            if humidity_result.isError():
                logger.error("Failed to read humidity registers")
                return None
            
            humidity_values = humidity_result.registers
            if len(humidity_values) < 3:
                logger.error("Insufficient humidity data received")
                return None
            
            # Read humidifier state from coil (address 1)
            humidifier_result = self.client.read_coils(0, 1, slave=1)
            if humidifier_result.isError():
                logger.error("Failed to read humidifier coil")
                return None
            
            humidifier_state = humidifier_result.bits[0] if humidifier_result.bits else False
            
            return {
                'humidity': humidity_values[0],
                'low_threshold': humidity_values[1],
                'high_threshold': humidity_values[2],
                'humidifier': humidifier_state
            }
            
        except Exception as e:
            logger.error(f"Error reading data from Modbus server: {e}")
            self.connected = False
            return None
    
    def set_humidifier(self, state: bool) -> bool:
        """Set humidifier state via Modbus"""
        if not self.ensure_connected():
            return False
        
        try:
            result = self.client.write_coil(0, state, slave=1)
            if result.isError():
                logger.error(f"Failed to set humidifier state to {state}")
                return False
            
            logger.info(f"Humidifier state set to {state}")
            return True
            
        except Exception as e:
            logger.error(f"Error setting humidifier state: {e}")
            return False
    
    def set_thresholds(self, low: int, high: int) -> bool:
        """Set humidity thresholds via Modbus"""
        if not self.ensure_connected():
            return False
        
        try:
            # Write thresholds to holding registers 1 and 2
            result_low = self.client.write_register(1, low, slave=1)
            result_high = self.client.write_register(2, high, slave=1)
            
            if result_low.isError() or result_high.isError():
                logger.error(f"Failed to set thresholds: low={low}, high={high}")
                return False
            
            logger.info(f"Humidity thresholds set: low={low}, high={high}")
            return True
            
        except Exception as e:
            logger.error(f"Error setting thresholds: {e}")
            return False


# Global client instance
_client = None

def get_client(host: str = "localhost", port: int = 5020) -> ModbusClient:
    """Get or create Modbus client instance"""
    global _client
    if _client is None:
        _client = ModbusClient(host, port)
    return _client
