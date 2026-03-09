#!/usr/bin/env python3
"""
Basic test script to verify SCEG core functionality without ML dependencies.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test basic imports without ML dependencies."""
    print("Testing basic imports...")
    
    try:
        # Test core modules
        from pipeline.sensors_simulator import SensorsSimulator
        print("✓ SensorsSimulator imported successfully")
        
        from pipeline.pathway_connector import PathwayConnector
        print("✓ PathwayConnector imported successfully")
        
        from pipeline.anomaly_detection import detect_all_anomalies, RoomState
        print("✓ Anomaly detection functions imported successfully")
        
        # Test dashboard
        from dashboard.app import create_dashboard
        print("✓ Dashboard imported successfully")
        
        print("✓ All basic imports successful!")
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

async def test_sensor_simulation():
    """Test sensor simulation without ML components."""
    print("\nTesting sensor simulation...")
    
    try:
        from pipeline.sensors_simulator import SensorsSimulator
        
        # Create simulator with minimal config
        simulator = SensorsSimulator(
            mode="random",
            seed=42,
            publish_interval=0.1  # Fast for testing
        )
        
        # Start simulation
        await simulator.start()
        print("✓ Sensor simulation started")
        
        # Test queue access
        queue = simulator.get_queue()
        print("✓ Queue access successful")
        
        # Generate a few messages by starting and stopping quickly
        await asyncio.sleep(0.5)  # Let some messages be generated
        
        # Check if messages are in queue
        message_count = 0
        while not queue.empty() and message_count < 5:
            try:
                message = queue.get_nowait()
                message_count += 1
                print(f"✓ Generated message {message_count}: {message['device_id']}")
            except asyncio.QueueEmpty:
                break
        
        # Stop simulation
        await simulator.stop()
        print("✓ Sensor simulation stopped")
        
        return True
        
    except Exception as e:
        print(f"✗ Sensor simulation error: {e}")
        return False

def test_anomaly_detection():
    """Test anomaly detection with sample data."""
    print("\nTesting anomaly detection...")
    
    try:
        from pipeline.anomaly_detection import detect_all_anomalies, RoomState
        
        # Create room state
        room_state = RoomState("test_room")
        
        # Test with sample events
        sample_events = [
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 100, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 110, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 105, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 120, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 115, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 108, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 125, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 130, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 118, "occupancy": 1, "light_on": True},
            {"device_id": "test_D1", "room_id": "test_room", "power_w": 1000, "occupancy": 0, "light_on": True}  # Anomaly: lights on while empty
        ]
        
        for i, event in enumerate(sample_events):
            # Update room state
            room_state.update_with_event(event)
            
            # Detect anomalies
            anomalies = detect_all_anomalies(event, room_state)
            
            if anomalies:
                print(f"✓ Detected {len(anomalies)} anomaly/anomalies at event {i+1}")
                for anomaly in anomalies:
                    print(f"  - {anomaly.anomaly_type}: {anomaly.description}")
            else:
                print(f"✓ Normal event {i+1}: {event['power_w']}W")
        
        print("✓ Anomaly detection test completed")
        return True
        
    except Exception as e:
        print(f"✗ Anomaly detection error: {e}")
        return False

def test_dashboard_components():
    """Test dashboard components."""
    print("\nTesting dashboard components...")
    
    try:
        from dashboard.app import create_dashboard
        
        # Test dashboard creation (without running)
        dashboard = create_dashboard()
        print("✓ Dashboard created successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Dashboard error: {e}")
        return False

async def main():
    """Run all basic tests."""
    print("=== SCEG Basic Functionality Test ===\n")
    
    tests = [
        ("Import Test", test_imports),
        ("Anomaly Detection Test", test_anomaly_detection),
        ("Dashboard Test", test_dashboard_components),
        ("Sensor Simulation Test", test_sensor_simulation),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"Running: {test_name}")
        print('='*50)
        
        if asyncio.iscoroutinefunction(test_func):
            result = await test_func()
        else:
            result = test_func()
        
        results.append((test_name, result))
    
    # Summary
    print(f"\n{'='*50}")
    print("TEST SUMMARY")
    print('='*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All basic tests passed! SCEG core functionality is working.")
        return True
    else:
        print("❌ Some tests failed. Check the errors above.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)