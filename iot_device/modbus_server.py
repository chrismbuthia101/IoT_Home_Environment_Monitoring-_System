"""
Modbus TCP Server - Simulated IoT Humidity Device
Runs on localhost:5020
"""

import random
import logging
import threading
import time

from pymodbus.server import StartTcpServer
from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusDeviceContext,
    ModbusServerContext,
)

# 👇 Pylance fix (dynamic import fallback)
try:
    from pymodbus.server import ServerDeviceIdentification
except ImportError:  # fallback for type checker
    ServerDeviceIdentification = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HumiditySimulator:
    """Simulates humidity sensor and humidifier control logic"""

    def __init__(self):
        self.humidity = 50.0
        self.low_threshold = 40
        self.high_threshold = 60
        self.humidifier_on = False
        self.running = True
        self.lock = threading.Lock()

        # Environmental behavior
        self.drying_rate = 0.8
        self.humidifier_strength = 1.5
        self.noise_range = 1.5
        self.update_interval = 2.0

    def update_humidity(self):
        while self.running:
            with self.lock:
                change = -self.drying_rate

                if self.humidifier_on:
                    change += self.humidifier_strength

                change += random.uniform(-self.noise_range, self.noise_range)

                self.humidity += change
                self.humidity = max(20.0, min(90.0, self.humidity))

                if self.humidity < self.low_threshold:
                    self.humidifier_on = True
                elif self.humidity > self.high_threshold:
                    self.humidifier_on = False

                logger.info(
                    f"Humidity: {self.humidity:.1f}%, "
                    f"Humidifier: {'ON' if self.humidifier_on else 'OFF'}"
                )

            time.sleep(self.update_interval)

    def get_humidity(self):
        with self.lock:
            return int(round(self.humidity))

    def get_humidifier_state(self):
        with self.lock:
            return 1 if self.humidifier_on else 0

    def set_humidifier_state(self, state):
        with self.lock:
            self.humidifier_on = bool(state)

    def get_thresholds(self):
        with self.lock:
            return self.low_threshold, self.high_threshold

    def set_thresholds(self, low, high):
        with self.lock:
            self.low_threshold = low
            self.high_threshold = high


# Global simulator
simulator = HumiditySimulator()


def create_server_context():
    """Create Modbus datastore"""

    store = ModbusDeviceContext(
        hr=ModbusSequentialDataBlock(0, [50, 40, 60]),
        co=ModbusSequentialDataBlock(0, [0]),
    )

    return ModbusServerContext(devices=store, single=True)


def update_registers_from_simulator(context):
    """Sync simulator with Modbus registers safely"""
    while simulator.running:
        time.sleep(0.5)

        try:
            store = context[0]

            # Read thresholds safely
            registers = store.getValues(3, 1, count=2)

            if isinstance(registers, list) and len(registers) == 2:
                current_low, current_high = simulator.get_thresholds()
                new_low, new_high = registers

                if new_low != current_low or new_high != current_high:
                    simulator.set_thresholds(new_low, new_high)
                    logger.info(
                        f"Thresholds updated: low={new_low}, high={new_high}"
                    )

            # Get simulator values
            humidity = simulator.get_humidity()
            humidifier = simulator.get_humidifier_state()
            low, high = simulator.get_thresholds()

            # Write to Modbus safely
            try:
                store.setValues(3, 0, [humidity, low, high])
                store.setValues(1, 0, [humidifier])
            except Exception as e:
                logger.warning(f"Failed to write to Modbus registers: {e}")

        except Exception as e:
            logger.warning(f"Register sync error: {e}")


def run_server():
    logger.info("Starting Modbus TCP Server on localhost:5020...")

    context = create_server_context()

    # 👇 Only create identity if available
    identity = None
    if ServerDeviceIdentification:
        identity = ServerDeviceIdentification()
        identity.VendorName = "IoT_Humidity"
        identity.ProductCode = "HM"
        identity.ModelName = "Humidity_Sensor"
        identity.MajorMinorRevision = "1.0"

    # Threads
    threading.Thread(
        target=update_registers_from_simulator,
        args=(context,),
        daemon=True,
    ).start()

    threading.Thread(
        target=simulator.update_humidity,
        daemon=True,
    ).start()

    try:
        StartTcpServer(
            context=context,
            identity=identity,
            address=("localhost", 5020),
        )
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
        simulator.running = False
    except Exception as e:
        logger.error(f"Server error: {e}")
        simulator.running = False


if __name__ == "__main__":
    run_server()