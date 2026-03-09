#!/usr/bin/env python3
"""
Tests for SensorsSimulator

Tests the async sensor simulation functionality including
device management, message generation, and queue operations.
"""

import asyncio
import pytest
import time
from unittest.mock import Mock, patch
from pathlib import Path
import sys
import os

# Add the parent directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from pipeline.sensors_simulator import SensorsSimulator


class TestSensorsSimulator:
    """Test cases for SensorsSimulator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.simulator = SensorsSimulator(
            mode="random",
            seed=42,
            publish_interval=0.1  # Fast for testing
        )
    
    def teardown_method(self):
        """Clean up after tests."""
        if self.simulator and self.simulator.running:
            asyncio.run(self.simulator.stop())
    
    def test_initialization(self):
        """Test simulator initialization."""
        assert self.simulator.mode == "random"
        assert self.simulator.seed == 42
        assert self.simulator.publish_interval == 0.1
        assert self.simulator.running is False
        assert self.simulator.queue is not None
        assert len(self.simulator.devices) > 0
    
    def test_device_creation(self):
        """Test device creation and properties."""
        devices = self.simulator.devices
        
        # Check that we have devices
        assert len(devices) > 0
        
        # Check device properties
        for device in devices:
            assert device.id is not None
            assert device.room_id is not None
            assert device.device_type in ['light', 'ac', 'fan', 'heater']
            assert device.min_power >= 0
            assert device.max_power >= device.min_power
            assert device.base_power >= device.min_power
            assert device.base_power <= device.max_power
    
    def test_device_power_calculation(self):
        """Test device power calculation."""
        devices = self.simulator.devices
        
        for device in devices:
            # Test with different occupancy states
            power_occupied = device.calculate_power(occupancy=1)
            power_unoccupied = device.calculate_power(occupancy=0)
            
            # Occupied should generally use more power than unoccupied
            # (except for some devices like lights that might be off)
            assert power_occupied >= 0
            assert power_unoccupied >= 0
    
    def test_message_generation(self):
        """Test message generation."""
        devices = self.simulator.devices
        device = devices[0]
        
        # Generate a message
        message = self.simulator._generate_message(device)
        
        # Check message structure
        assert 'timestamp' in message
        assert 'room_id' in message
        assert 'device_id' in message
        assert 'device_type' in message
        assert 'power_w' in message
        assert 'occupancy' in message
        assert 'temperature' in message
        assert 'humidity' in message
        
        # Check data types
        assert isinstance(message['timestamp'], str)
        assert isinstance(message['room_id'], str)
        assert isinstance(message['device_id'], str)
        assert isinstance(message['device_type'], str)
        assert isinstance(message['power_w'], (int, float))
        assert isinstance(message['occupancy'], int)
        assert isinstance(message['temperature'], (int, float))
        assert isinstance(message['humidity'], (int, float))
    
    def test_random_mode_occupancy(self):
        """Test random mode occupancy generation."""
        # Test multiple calls to ensure randomness
        occupancies = []
        for _ in range(100):
            occ = self.simulator._generate_occupancy_random()
            occupancies.append(occ)
            assert occ in [0, 1]
        
        # Should have both occupied and unoccupied states
        assert 0 in occupancies
        assert 1 in occupancies
    
    def test_replay_mode_occupancy(self):
        """Test replay mode occupancy generation."""
        simulator = SensorsSimulator(mode="replay", seed=42)
        
        # Test that replay mode produces consistent results
        occupancies1 = []
        occupancies2 = []
        
        for _ in range(10):
            occupancies1.append(simulator._generate_occupancy_replay())
        
        # Reset and generate again
        simulator = SensorsSimulator(mode="replay", seed=42)
        for _ in range(10):
            occupancies2.append(simulator._generate_occupancy_replay())
        
        # Should be identical
        assert occupancies1 == occupancies2
    
    def test_temperature_generation(self):
        """Test temperature generation."""
        temp = self.simulator._generate_temperature()
        assert isinstance(temp, float)
        assert 15.0 <= temp <= 35.0
    
    def test_humidity_generation(self):
        """Test humidity generation."""
        humidity = self.simulator._generate_humidity()
        assert isinstance(humidity, float)
        assert 30.0 <= humidity <= 80.0
    
    @pytest.mark.asyncio
    async def test_start_stop(self):
        """Test starting and stopping the simulator."""
        # Start simulator
        await self.simulator.start()
        assert self.simulator.running is True
        
        # Let it run for a short time
        await asyncio.sleep(0.5)
        
        # Stop simulator
        await self.simulator.stop()
        assert self.simulator.running is False
    
    @pytest.mark.asyncio
    async def test_message_queue(self):
        """Test message queue functionality."""
        await self.simulator.start()
        
        # Let it generate some messages
        await asyncio.sleep(0.5)
        
        # Check that messages were generated
        messages = []
        while not self.simulator.queue.empty():
            try:
                message = self.simulator.queue.get_nowait()
                messages.append(message)
            except:
                break
        
        assert len(messages) > 0
        
        # Check message structure
        for message in messages:
            assert 'timestamp' in message
            assert 'room_id' in message
            assert 'device_id' in message
            assert 'power_w' in message
    
    @pytest.mark.asyncio
    async def test_device_state_tracking(self):
        """Test device state tracking."""
        await self.simulator.start()
        
        # Let it run and collect messages
        await asyncio.sleep(1.0)
        
        # Stop and check state
        await self.simulator.stop()
        
        # Should have tracked some state
        assert len(self.simulator.device_states) > 0
        
        # Check state structure
        for device_id, state in self.simulator.device_states.items():
            assert 'last_power' in state
            assert 'last_occupancy' in state
            assert 'message_count' in state
    
    def test_invalid_mode(self):
        """Test invalid mode handling."""
        with pytest.raises(ValueError):
            SensorsSimulator(mode="invalid_mode")
    
    def test_device_types(self):
        """Test that all device types are represented."""
        devices = self.simulator.devices
        device_types = set(device.device_type for device in devices)
        
        expected_types = {'light', 'ac', 'fan', 'heater'}
        assert expected_types.issubset(device_types)
    
    def test_room_distribution(self):
        """Test room distribution."""
        devices = self.simulator.devices
        room_ids = set(device.room_id for device in devices)
        
        # Should have multiple rooms
        assert len(room_ids) > 1
        
        # Room IDs should follow expected pattern
        for room_id in room_ids:
            assert room_id.startswith('Room_')
            assert room_id[5:].isdigit()
    
    @pytest.mark.asyncio
    async def test_concurrent_device_updates(self):
        """Test concurrent device updates."""
        await self.simulator.start()
        
        # Let multiple devices update concurrently
        await asyncio.sleep(1.0)
        
        # All devices should have been updated
        for device in self.simulator.devices:
            assert device.id in self.simulator.device_states
        
        await self.simulator.stop()
    
    def test_power_bounds(self):
        """Test that power values stay within bounds."""
        devices = self.simulator.devices
        
        for device in devices:
            # Test multiple occupancy states
            for occupancy in [0, 1]:
                power = device.calculate_power(occupancy)
                assert device.min_power <= power <= device.max_power
    
    def test_device_id_uniqueness(self):
        """Test that device IDs are unique."""
        devices = self.simulator.devices
        device_ids = [device.id for device in devices]
        
        # All device IDs should be unique
        assert len(device_ids) == len(set(device_ids))
    
    def test_room_id_uniqueness(self):
        """Test that room IDs are unique."""
        devices = self.simulator.devices
        room_ids = [device.room_id for device in devices]
        
        # Should have multiple unique room IDs
        unique_rooms = set(room_ids)
        assert len(unique_rooms) > 1
    
    @pytest.mark.asyncio
    async def test_queue_size_limit(self):
        """Test queue size limiting."""
        # Create simulator with small queue
        simulator = SensorsSimulator(mode="random", seed=42, publish_interval=0.01)
        simulator.queue = asyncio.Queue(maxsize=5)
        
        await simulator.start()
        await asyncio.sleep(0.1)
        await simulator.stop()
        
        # Queue should not exceed maxsize
        assert simulator.queue.qsize() <= 5
    
    def test_device_power_ranges(self):
        """Test device power ranges are reasonable."""
        devices = self.simulator.devices
        
        for device in devices:
            # Check that power ranges make sense for device type
            if device.device_type == 'light':
                assert device.max_power <= 100  # Lights shouldn't use too much power
            elif device.device_type == 'ac':
                assert device.max_power >= 500  # AC should use significant power
            elif device.device_type == 'heater':
                assert device.max_power >= 1000  # Heaters use a lot of power
    
    @pytest.mark.asyncio
    async def test_performance(self):
        """Test performance under load."""
        # Create simulator with many devices
        simulator = SensorsSimulator(mode="random", seed=42, publish_interval=0.01)
        
        start_time = time.time()
        await simulator.start()
        
        # Run for a short time
        await asyncio.sleep(1.0)
        
        await simulator.stop()
        end_time = time.time()
        
        # Should complete in reasonable time
        assert end_time - start_time < 2.0  # Should be much faster than this
        
        # Should have generated many messages
        assert simulator.queue.qsize() > 50


if __name__ == "__main__":
    pytest.main([__file__, "-v"])