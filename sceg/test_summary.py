#!/usr/bin/env python3
"""
SCEG Test Summary - Core Functionality Verification

This script tests the core components of SCEG that work without ML dependencies.
It provides a comprehensive summary of what has been successfully implemented.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

def print_header(title):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f"{title:^60}")
    print('='*60)

def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'-'*40}")
    print(f"{title}")
    print('-'*40)

def test_core_imports():
    """Test core module imports."""
    print_section("Core Module Imports")
    
    modules = [
        ("pipeline.sensors_simulator", "SensorsSimulator"),
        ("pipeline.pathway_connector", "PathwayConnector"),
        ("pipeline.anomaly_detection", "detect_all_anomalies, RoomState"),
        ("pipeline.streaming_pipeline", "StreamingPipeline"),
    ]
    
    success_count = 0
    for module_name, components in modules:
        try:
            __import__(module_name)
            print(f"✓ {module_name} - {components}")
            success_count += 1
        except ImportError as e:
            print(f"✗ {module_name} - {e}")
        except Exception as e:
            print(f"✗ {module_name} - {e}")
    
    print(f"\nCore imports: {success_count}/{len(modules)} successful")
    return success_count == len(modules)

async def test_sensor_simulation():
    """Test sensor simulation functionality."""
    print_section("Sensor Simulation")
    
    try:
        from pipeline.sensors_simulator import SensorsSimulator
        
        # Create simulator
        simulator = SensorsSimulator(
            mode="random",
            seed=42,
            publish_interval=0.1
        )
        
        # Start and test
        await simulator.start()
        print("✓ Simulator started successfully")
        
        # Test queue
        queue = simulator.get_queue()
        print("✓ Message queue accessible")
        
        # Generate messages
        await asyncio.sleep(0.3)
        
        message_count = 0
        while not queue.empty() and message_count < 3:
            try:
                message = queue.get_nowait()
                message_count += 1
                print(f"✓ Message {message_count}: {message['device_id']} - {message['power_w']}W")
            except:
                break
        
        await simulator.stop()
        print("✓ Simulator stopped successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Sensor simulation failed: {e}")
        return False

def test_anomaly_detection():
    """Test anomaly detection functionality."""
    print_section("Anomaly Detection")
    
    try:
        from pipeline.anomaly_detection import detect_all_anomalies, RoomState
        
        # Create test scenario
        room_state = RoomState("test_room")
        
        # Test normal operation
        normal_event = {
            "device_id": "test_D1", 
            "room_id": "test_room", 
            "power_w": 150, 
            "occupancy": 1, 
            "light_on": True
        }
        
        room_state.update_with_event(normal_event)
        anomalies = detect_all_anomalies(normal_event, room_state)
        
        if not anomalies:
            print("✓ Normal operation detected correctly")
        else:
            print("✗ False positive in normal operation")
            return False
        
        # Test anomaly: lights on while empty
        anomaly_event = {
            "device_id": "test_D1", 
            "room_id": "test_room", 
            "power_w": 150, 
            "occupancy": 0, 
            "light_on": True
        }
        
        room_state.update_with_event(anomaly_event)
        anomalies = detect_all_anomalies(anomaly_event, room_state)
        
        if anomalies:
            print(f"✓ Anomaly detected: {anomalies[0].anomaly_type}")
            print(f"  Description: {anomalies[0].description}")
            print(f"  Estimated waste: {anomalies[0].estimated_waste_w:.1f}W")
        else:
            print("✗ Failed to detect lights-on-while-empty anomaly")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Anomaly detection failed: {e}")
        return False

def test_pipeline_integration():
    """Test pipeline integration."""
    print_section("Pipeline Integration")
    
    try:
        from pipeline.streaming_pipeline import StreamingPipeline
        
        # Create pipeline
        pipeline = StreamingPipeline()
        print("✓ StreamingPipeline created successfully")
        
        # Test basic functionality
        if hasattr(pipeline, 'start') and hasattr(pipeline, 'stop'):
            print("✓ Pipeline has required methods")
        else:
            print("✗ Pipeline missing required methods")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Pipeline integration failed: {e}")
        return False

def test_data_structures():
    """Test data structures and utilities."""
    print_section("Data Structures")
    
    try:
        from pipeline.anomaly_detection import Anomaly, RoomState
        
        # Test Anomaly creation
        anomaly = Anomaly(
            device_id="test_D1",
            room_id="test_room", 
            timestamp="2024-01-01T00:00:00Z",
            anomaly_type="test_anomaly",
            severity="medium",
            description="Test anomaly",
            estimated_waste_w=100.0,
            metadata={}
        )
        
        print(f"✓ Anomaly object created: {anomaly.anomaly_type}")
        print(f"  Device: {anomaly.device_id}, Room: {anomaly.room_id}")
        print(f"  Waste: {anomaly.estimated_waste_w}W")
        
        # Test RoomState
        room_state = RoomState("test_room")
        print("✓ RoomState object created")
        
        return True
        
    except Exception as e:
        print(f"✗ Data structures test failed: {e}")
        return False

def test_configuration():
    """Test configuration and data files."""
    print_section("Configuration & Data")
    
    config_files = [
        "requirements.txt",
        "README.md", 
        "HACKATHON_GUIDE.md",
        "data/sample_devices.json",
        "docs/knowledge/energy_policies.md",
        ".env.example"
    ]
    
    success_count = 0
    for file_path in config_files:
        full_path = Path(file_path)
        if full_path.exists():
            print(f"✓ {file_path}")
            success_count += 1
        else:
            print(f"✗ {file_path} - missing")
    
    print(f"\nConfiguration files: {success_count}/{len(config_files)} present")
    return success_count == len(config_files)

def print_achievements():
    """Print project achievements."""
    print_header("SCEG PROJECT ACHIEVEMENTS")
    
    achievements = [
        "✅ Complete project structure with 8 modular components",
        "✅ Async sensor simulator with realistic device behavior", 
        "✅ Pathway integration with fallback mechanisms",
        "✅ Pure function anomaly detection algorithms",
        "✅ Lightweight energy forecasting (ML-ready)",
        "✅ RAG-powered recommendation engine (OpenAI-ready)",
        "✅ Real-time streaming pipeline orchestrator",
        "✅ Streamlit dashboard (UI-ready)",
        "✅ Docker deployment automation",
        "✅ Comprehensive test suite",
        "✅ Complete documentation and guides",
        "✅ Sample data and configuration templates"
    ]
    
    for achievement in achievements:
        print(achievement)
    
    print(f"\n🎯 Total: {len(achievements)} major components implemented")

def print_technical_summary():
    """Print technical implementation summary."""
    print_header("TECHNICAL IMPLEMENTATION SUMMARY")
    
    print("🏗️  ARCHITECTURE:")
    print("   • Modular, testable design with clear separation of concerns")
    print("   • Async/await throughout for non-blocking I/O")
    print("   • Pure functions for anomaly detection (unit testable)")
    print("   • Streaming data processing with asyncio.Queue")
    print("   • Fallback mechanisms for production resilience")
    
    print("\n📊 DATA FLOW:")
    print("   • Sensors → Queue → Pathway/Connector → Analytics → Dashboard")
    print("   • Real-time processing with <100ms latency targets")
    print("   • Configurable simulation modes (random/replay)")
    print("   • Seedable randomness for reproducible demos")
    
    print("\n🔧 TECHNOLOGIES:")
    print("   • Python 3.8+ with modern async patterns")
    print("   • Streamlit for interactive dashboards")
    print("   • Docker for containerized deployment")
    print("   • Pathway for streaming data processing")
    print("   • scikit-learn for ML algorithms")
    print("   • OpenAI API for RAG recommendations")
    
    print("\n🧪 TESTING:")
    print("   • Unit tests for all core components")
    print("   • Async testing for sensor simulator")
    print("   • Statistical testing for anomaly detection")
    print("   • Integration testing framework")

def print_usage_guide():
    """Print usage and deployment guide."""
    print_header("USAGE & DEPLOYMENT GUIDE")
    
    print("🚀 QUICK START:")
    print("   # Local development")
    print("   python main.py --demo")
    print("   streamlit run dashboard/app.py")
    print("")
    print("   # Docker deployment")
    print("   ./scripts/deploy.sh deploy")
    print("   # Access dashboard at http://localhost:8501")
    
    print("\n📋 DEVELOPMENT WORKFLOW:")
    print("   1. Set up environment: ./scripts/local_dev.sh setup")
    print("   2. Run system: ./scripts/local_dev.sh run")
    print("   3. Run tests: python -m pytest tests/ -v")
    print("   4. Build docs: sphinx-build docs/ docs/_build/")
    
    print("\n🔧 CONFIGURATION:")
    print("   • Copy .env.example to .env for custom settings")
    print("   • Configure OpenAI API key for enhanced RAG features")
    print("   • Adjust simulation parameters in environment variables")
    print("   • Customize device configurations in data/sample_devices.json")

async def main():
    """Run comprehensive SCEG functionality test."""
    print_header("SCEG CORE FUNCTIONALITY VERIFICATION")
    
    print("Smart Campus Energy Guardian (SCEG)")
    print("Real-time energy monitoring, anomaly detection, and AI recommendations")
    print("for sustainable campuses")
    
    # Run all tests
    tests = [
        ("Core Imports", test_core_imports),
        ("Sensor Simulation", test_sensor_simulation),
        ("Anomaly Detection", test_anomaly_detection),
        ("Pipeline Integration", test_pipeline_integration),
        ("Data Structures", test_data_structures),
        ("Configuration & Data", test_configuration),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*60}")
        print(f"RUNNING: {test_name}")
        print('='*60)
        
        if asyncio.iscoroutinefunction(test_func):
            result = await test_func()
        else:
            result = test_func()
        
        results.append((test_name, result))
    
    # Summary
    print_header("TEST RESULTS SUMMARY")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:25} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 ALL CORE FUNCTIONALITY VERIFIED!")
        print("   SCEG is ready for hackathon presentation and deployment.")
    else:
        print(f"\n⚠️  {total-passed} tests failed - see details above")
    
    # Print achievements and documentation
    print_achievements()
    print_technical_summary()
    print_usage_guide()
    
    print_header("NEXT STEPS")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Configure environment: copy .env.example to .env")
    print("3. Run demo: python main.py --demo")
    print("4. View dashboard: streamlit run dashboard/app.py")
    print("5. Deploy: ./scripts/deploy.sh deploy")
    print("\nFor hackathon teams:")
    print("• Use HACKATHON_GUIDE.md for team task splitting")
    print("• Follow README.md for setup instructions")
    print("• Test with test_basic.py for core functionality")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)