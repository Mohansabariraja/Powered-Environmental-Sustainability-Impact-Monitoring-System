#!/usr/bin/env python3
"""
Sensors Simulator Module

Simulates IoT sensors across a campus environment, publishing JSON messages
to an asyncio.Queue for consumption by the streaming pipeline.

Features:
- Async MQTT-like publisher (no real broker required)
- 20 devices across 5 rooms
- Configurable replay vs random mode
- Seedable randomness for reproducible demos
"""

import asyncio
import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import argparse
import os
from dataclasses import dataclass
from pathlib import Path

# Configuration
DEMO_SEED = int(os.getenv("DEMO_SEED", "42"))
REPLAY_DATA_PATH = Path("data/replay_samples.json")

@dataclass
class DeviceConfig:
    """Configuration for a simulated device."""
    device_id: str
    room_id: str
    base_power: float  # Base power consumption in watts
    occupancy_prob: float  # Probability of being occupied
    ac_temp_range: tuple = (18, 30)
    light_power: float = 50.0

class SensorsSimulator:
    """Async sensor simulator that publishes to an asyncio.Queue."""
    
    def __init__(
        self,
        mode: str = "random",
        seed: Optional[int] = None,
        publish_interval: float = 1.0,
        devices: Optional[List[DeviceConfig]] = None
    ):
        """
        Initialize the simulator.
        
        Args:
            mode: "random" or "replay"
            seed: Random seed for reproducible runs
            publish_interval: Seconds between messages per device
            devices: List of device configurations
        """
        self.mode = mode
        self.publish_interval = publish_interval
        self.queue = asyncio.Queue()
        self.running = False
        self.tasks = []
        
        # Initialize devices
        if devices is None:
            self.devices = self._create_default_devices()
        else:
            self.devices = devices
            
        # Seed randomness
        if seed is not None:
            random.seed(seed)
            
        # Replay data
        self.replay_data = []
        if self.mode == "replay":
            self._load_replay_data()
            
    def _create_default_devices(self) -> List[DeviceConfig]:
        """Create default device configurations for 5 rooms."""
        devices = []
        room_configs = {
            "R101": {"base_power": 100, "occupancy_prob": 0.7, "ac_temp_range": (20, 24)},
            "R102": {"base_power": 80, "occupancy_prob": 0.5, "ac_temp_range": (21, 25)},
            "R103": {"base_power": 120, "occupancy_prob": 0.8, "ac_temp_range": (19, 23)},
            "R104": {"base_power": 90, "occupancy_prob": 0.4, "ac_temp_range": (22, 26)},
            "R105": {"base_power": 110, "occupancy_prob": 0.6, "ac_temp_range": (20, 24)},
        }
        
        for room_id, config in room_configs.items():
            for i in range(4):  # 4 devices per room
                device_id = f"{room_id}_D{i+1}"
                devices.append(DeviceConfig(
                    device_id=device_id,
                    room_id=room_id,
                    base_power=config["base_power"],
                    occupancy_prob=config["occupancy_prob"],
                    ac_temp_range=config["ac_temp_range"]
                ))
                
        return devices
    
    def _load_replay_data(self):
        """Load replay data from file."""
        if not REPLAY_DATA_PATH.exists():
            print(f"Warning: Replay data not found at {REPLAY_DATA_PATH}")
            return
            
        try:
            with open(REPLAY_DATA_PATH, 'r') as f:
                self.replay_data = json.load(f)
            print(f"Loaded {len(self.replay_data)} replay samples")
        except Exception as e:
            print(f"Error loading replay data: {e}")
    
    async def _device_publisher(self, device: DeviceConfig):
        """Async task that publishes messages for a single device."""
        while self.running:
            try:
                if self.mode == "replay":
                    message = await self._generate_replay_message(device)
                else:
                    message = await self._generate_random_message(device)
                    
                await self.queue.put(message)
                
                # Randomize interval slightly per device
                jitter = random.uniform(-0.3, 0.3)
                await asyncio.sleep(max(0.1, self.publish_interval + jitter))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in device {device.device_id}: {e}")
                await asyncio.sleep(1)
    
    async def _generate_random_message(self, device: DeviceConfig) -> Dict[str, Any]:
        """Generate a random sensor message."""
        # Occupancy logic
        occupancy = 1 if random.random() < device.occupancy_prob else 0
        
        # Power consumption with some variance
        power_base = device.base_power
        power_variance = random.uniform(-20, 50)  # Random variance
        power_w = max(0, power_base + power_variance)
        
        # If unoccupied, reduce power significantly for some devices
        if occupancy == 0:
            power_w *= random.uniform(0.1, 0.5)  # 10-50% of normal
        
        # AC temperature
        ac_temp = random.uniform(*device.ac_temp_range)
        
        # Light state (more likely on when occupied)
        light_on = random.random() < (0.8 if occupancy else 0.2)
        
        # Timestamp
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        return {
            "device_id": device.device_id,
            "room_id": device.room_id,
            "timestamp": timestamp,
            "power_w": round(power_w, 2),
            "occupancy": occupancy,
            "ac_temp": round(ac_temp, 1),
            "light_on": light_on
        }
    
    async def _generate_replay_message(self, device: DeviceConfig) -> Dict[str, Any]:
        """Generate a replay message from stored data."""
        if not self.replay_data:
            return await self._generate_random_message(device)
            
        # Find messages for this device
        device_messages = [m for m in self.replay_data if m["device_id"] == device.device_id]
        
        if not device_messages:
            return await self._generate_random_message(device)
            
        # Pick a random message from the replay data
        message = random.choice(device_messages)
        
        # Update timestamp to now
        message["timestamp"] = datetime.utcnow().isoformat() + "Z"
        
        return message
    
    async def start(self):
        """Start the simulator."""
        self.running = True
        print(f"Starting simulator in '{self.mode}' mode with {len(self.devices)} devices...")
        
        # Start a publisher task for each device
        for device in self.devices:
            task = asyncio.create_task(self._device_publisher(device))
            self.tasks.append(task)
    
    async def stop(self):
        """Stop the simulator."""
        self.running = False
        print("Stopping simulator...")
        
        # Cancel all tasks
        for task in self.tasks:
            task.cancel()
            
        # Wait for tasks to complete
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
    
    def get_queue(self) -> asyncio.Queue:
        """Get the message queue for consumption."""
        return self.queue

async def main():
    """Main entry point for standalone execution."""
    parser = argparse.ArgumentParser(description="Sensors Simulator")
    parser.add_argument("--mode", choices=["random", "replay"], default="random",
                       help="Simulation mode")
    parser.add_argument("--seed", type=int, default=DEMO_SEED,
                       help="Random seed for reproducible runs")
    parser.add_argument("--interval", type=float, default=1.0,
                       help="Average seconds between messages per device")
    parser.add_argument("--duration", type=int, default=60,
                       help="Duration to run in seconds (0 for infinite)")
    
    args = parser.parse_args()
    
    # Create simulator
    simulator = SensorsSimulator(
        mode=args.mode,
        seed=args.seed,
        publish_interval=args.interval
    )
    
    try:
        # Start simulator
        await simulator.start()
        
        # Run for specified duration or forever
        if args.duration > 0:
            await asyncio.sleep(args.duration)
        else:
            while True:
                await asyncio.sleep(1)
                
    except KeyboardInterrupt:
        print("\nReceived interrupt, shutting down...")
    finally:
        await simulator.stop()

if __name__ == "__main__":
    asyncio.run(main())