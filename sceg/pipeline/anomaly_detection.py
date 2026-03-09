#!/usr/bin/env python3
"""
Anomaly Detection Module

Provides pure functions for detecting energy waste anomalies in sensor data.
These functions are designed to be unit testable and can be used by the streaming pipeline.
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

@dataclass
class Anomaly:
    """Represents an energy waste anomaly."""
    device_id: str
    room_id: str
    timestamp: str
    anomaly_type: str  # "lights_on_while_empty", "ac_overcool_when_empty", "sustained_device_on", "sudden_power_spike"
    severity: str  # "low", "medium", "high"
    description: str
    estimated_waste_w: float  # Estimated energy waste in watts
    metadata: Dict[str, Any]  # Additional context

class RoomState:
    """Tracks state for a room to detect anomalies."""
    
    def __init__(self, room_id: str):
        self.room_id = room_id
        self.last_occupancy_change: Optional[datetime] = None
        self.last_power_change: Optional[datetime] = None
        self.device_history: Dict[str, List[Dict[str, Any]]] = {}
        self.current_occupancy: Optional[int] = None
        self.power_history: List[float] = []
        self.window_size: int = 50  # Rolling window size
        
    def update_with_event(self, event: Dict[str, Any]):
        """Update room state with a new sensor event."""
        # Update occupancy tracking
        occupancy = event.get("occupancy", 0)
        if self.current_occupancy != occupancy:
            self.current_occupancy = occupancy
            self.last_occupancy_change = datetime.utcnow()
            
        # Update power history
        power = event.get("power_w", 0)
        self.power_history.append(power)
        if len(self.power_history) > self.window_size:
            self.power_history.pop(0)
            
        # Update device history
        device_id = event.get("device_id")
        if device_id:
            if device_id not in self.device_history:
                self.device_history[device_id] = []
                
            self.device_history[device_id].append(event)
            
            # Keep only recent history per device
            if len(self.device_history[device_id]) > self.window_size:
                self.device_history[device_id].pop(0)

def is_light_waste(event: Dict[str, Any], room_state: RoomState) -> Optional[Anomaly]:
    """
    Detect if lights are on while room is empty.
    
    Args:
        event: Sensor event
        room_state: Current room state
        
    Returns:
        Anomaly if detected, None otherwise
        
    Example:
        >>> event = {"device_id": "R101_D1", "room_id": "R101", "light_on": True, "occupancy": 0}
        >>> room_state = RoomState("R101")
        >>> anomaly = is_light_waste(event, room_state)
        >>> anomaly.anomaly_type if anomaly else None
        'lights_on_while_empty'
    """
    light_on = event.get("light_on", False)
    occupancy = event.get("occupancy", 0)
    
    if light_on and occupancy == 0:
        # Calculate estimated waste (lights typically use 50-100W)
        estimated_waste = event.get("power_w", 50.0) * 0.3  # Assume 30% of power is lighting
        
        return Anomaly(
            device_id=event.get("device_id", ""),
            room_id=event.get("room_id", ""),
            timestamp=event.get("timestamp", ""),
            anomaly_type="lights_on_while_empty",
            severity="medium",
            description=f"Lights on in unoccupied room {event.get('room_id', '')}",
            estimated_waste_w=estimated_waste,
            metadata={"light_on": light_on, "occupancy": occupancy}
        )
    
    return None

def is_overcooling(event: Dict[str, Any], room_state: RoomState) -> Optional[Anomaly]:
    """
    Detect if AC is overcooling when room is empty.
    
    Args:
        event: Sensor event
        room_state: Current room state
        
    Returns:
        Anomaly if detected, None otherwise
        
    Example:
        >>> event = {"device_id": "R101_D2", "room_id": "R101", "ac_temp": 18, "occupancy": 0}
        >>> room_state = RoomState("R101")
        >>> anomaly = is_overcooling(event, room_state)
        >>> anomaly.anomaly_type if anomaly else None
        'ac_overcool_when_empty'
    """
    ac_temp = event.get("ac_temp", 25.0)
    occupancy = event.get("occupancy", 0)
    
    # Overcooling: AC set below 20°C when room is empty
    if occupancy == 0 and ac_temp < 20.0:
        # Calculate estimated waste (AC uses more power at lower temps)
        estimated_waste = event.get("power_w", 1000.0) * 0.2  # Assume 20% extra waste
        
        return Anomaly(
            device_id=event.get("device_id", ""),
            room_id=event.get("room_id", ""),
            timestamp=event.get("timestamp", ""),
            anomaly_type="ac_overcool_when_empty",
            severity="high",
            description=f"AC overcooling ({ac_temp}°C) in unoccupied room {event.get('room_id', '')}",
            estimated_waste_w=estimated_waste,
            metadata={"ac_temp": ac_temp, "occupancy": occupancy}
        )
    
    return None

def is_sustained_on(event: Dict[str, Any], device_history: Dict[str, List[Dict[str, Any]]], 
                   min_duration_minutes: int = 10) -> Optional[Anomaly]:
    """
    Detect if a device has been on for an unusually long time.
    
    Args:
        event: Sensor event
        device_history: History of events for this device
        min_duration_minutes: Minimum duration to consider sustained
        
    Returns:
        Anomaly if detected, None otherwise
        
    Example:
        >>> event = {"device_id": "R101_D3", "room_id": "R101", "power_w": 1500}
        >>> device_history = {"R101_D3": [event] * 20}  # Simulated history
        >>> anomaly = is_sustained_on(event, device_history, min_duration_minutes=5)
        >>> anomaly.anomaly_type if anomaly else None
        'sustained_device_on'
    """
    device_id = event.get("device_id")
    if not device_id or device_id not in device_history:
        return None
        
    history = device_history[device_id]
    
    # Check if device has been consistently on
    if len(history) < min_duration_minutes:
        return None
        
    # Check if power has been consistently high
    recent_events = history[-min_duration_minutes:]
    avg_power = sum(e.get("power_w", 0) for e in recent_events) / len(recent_events)
    
    # Threshold: device consuming >100W for extended period might be waste
    if avg_power > 100.0:
        estimated_waste = avg_power * 0.1  # Assume 10% could be saved
        
        return Anomaly(
            device_id=device_id,
            room_id=event.get("room_id", ""),
            timestamp=event.get("timestamp", ""),
            anomaly_type="sustained_device_on",
            severity="medium",
            description=f"Device {device_id} consuming {avg_power:.1f}W for {min_duration_minutes}+ minutes",
            estimated_waste_w=estimated_waste,
            metadata={"avg_power": avg_power, "duration_minutes": min_duration_minutes}
        )
    
    return None

def is_spike(event: Dict[str, Any], room_history: List[float], 
            spike_multiplier: float = 2.0) -> Optional[Anomaly]:
    """
    Detect sudden power spikes in a room.
    
    Args:
        event: Sensor event
        room_history: List of recent power readings for the room
        spike_multiplier: Multiplier for spike detection (mean + spike_multiplier * std)
        
    Returns:
        Anomaly if detected, None otherwise
        
    Example:
        >>> event = {"device_id": "R101_D4", "room_id": "R101", "power_w": 2000}
        >>> room_history = [100, 120, 110, 130, 1000]  # Sudden spike
        >>> anomaly = is_spike(event, room_history, spike_multiplier=2.0)
        >>> anomaly.anomaly_type if anomaly else None
        'sudden_power_spike'
    """
    if len(room_history) < 5:  # Need minimum history
        return None
        
    current_power = event.get("power_w", 0)
    
    # Calculate rolling statistics
    mean_power = sum(room_history) / len(room_history)
    variance = sum((x - mean_power) ** 2 for x in room_history) / len(room_history)
    std_power = variance ** 0.5
    
    # Detect spike
    threshold = mean_power + (spike_multiplier * std_power)
    
    if current_power > threshold:
        estimated_waste = current_power - mean_power
        
        return Anomaly(
            device_id=event.get("device_id", ""),
            room_id=event.get("room_id", ""),
            timestamp=event.get("timestamp", ""),
            anomaly_type="sudden_power_spike",
            severity="high",
            description=f"Power spike: {current_power:.1f}W (threshold: {threshold:.1f}W)",
            estimated_waste_w=estimated_waste,
            metadata={
                "current_power": current_power,
                "mean_power": mean_power,
                "std_power": std_power,
                "threshold": threshold
            }
        )
    
    return None

def detect_all_anomalies(event: Dict[str, Any], room_state: RoomState) -> List[Anomaly]:
    """
    Run all anomaly detection functions on an event.
    
    Args:
        event: Sensor event
        room_state: Current room state
        
    Returns:
        List of detected anomalies
    """
    anomalies = []
    
    # Run all detection functions
    detection_functions = [
        lambda: is_light_waste(event, room_state),
        lambda: is_overcooling(event, room_state),
        lambda: is_sustained_on(event, room_state.device_history),
        lambda: is_spike(event, room_state.power_history)
    ]
    
    for detection_func in detection_functions:
        try:
            anomaly = detection_func()
            if anomaly:
                anomalies.append(anomaly)
        except Exception as e:
            logging.error(f"Error in anomaly detection: {e}")
    
    return anomalies

# Utility functions for testing and analysis

def calculate_room_statistics(room_history: List[float]) -> Dict[str, float]:
    """
    Calculate basic statistics for a room's power history.
    
    Args:
        room_history: List of power readings
        
    Returns:
        Dictionary with mean, std, min, max
    """
    if not room_history:
        return {"mean": 0, "std": 0, "min": 0, "max": 0}
        
    mean_val = sum(room_history) / len(room_history)
    variance = sum((x - mean_val) ** 2 for x in room_history) / len(room_history)
    std_val = variance ** 0.5
    
    return {
        "mean": mean_val,
        "std": std_val,
        "min": min(room_history),
        "max": max(room_history),
        "count": len(room_history)
    }

def get_anomaly_summary(anomalies: List[Anomaly]) -> Dict[str, Any]:
    """
    Get a summary of detected anomalies.
    
    Args:
        anomalies: List of anomalies
        
    Returns:
        Summary dictionary
    """
    if not anomalies:
        return {"total": 0, "by_type": {}, "total_waste_w": 0}
        
    by_type = {}
    total_waste = 0
    
    for anomaly in anomalies:
        anomaly_type = anomaly.anomaly_type
        if anomaly_type not in by_type:
            by_type[anomaly_type] = 0
        by_type[anomaly_type] += 1
        total_waste += anomaly.estimated_waste_w
    
    return {
        "total": len(anomalies),
        "by_type": by_type,
        "total_waste_w": total_waste,
        "avg_waste_per_anomaly": total_waste / len(anomalies) if anomalies else 0
    }