#!/usr/bin/env python3
"""
Streaming Pipeline Module

Main streaming analytics pipeline that processes sensor events in real-time,
detects anomalies, generates forecasts, and produces alerts for the dashboard.
"""

import asyncio
import logging
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import asdict
import threading
import time

from .anomaly_detection import (
    detect_all_anomalies, RoomState, calculate_room_statistics, 
    get_anomaly_summary, Anomaly
)
from .energy_forecast import EnergyForecaster, format_forecast_for_dashboard
from .rag_recommendation import RAGRecommendationEngine, format_recommendation_for_dashboard
from .pathway_connector import PathwayConnector

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class StreamingPipeline:
    """
    Main streaming analytics pipeline.
    
    Features:
    - Real-time sensor event processing
    - Per-room rolling statistics
    - Anomaly detection
    - Energy forecasting
    - Alert generation and publishing
    - CSV logging
    """
    
    def __init__(
        self,
        pathway_connector: Optional[PathwayConnector] = None,
        forecast_window: int = 100,
        anomaly_window: int = 50,
        log_dir: str = "data"
    ):
        """
        Initialize the streaming pipeline.
        
        Args:
            pathway_connector: Pathway connector for data flow
            forecast_window: Window size for forecasting
            anomaly_window: Window size for anomaly detection
            log_dir: Directory for CSV logs
        """
        self.pathway_connector = pathway_connector
        self.forecast_window = forecast_window
        self.anomaly_window = anomaly_window
        
        # State management
        self.room_states: Dict[str, RoomState] = {}
        self.forecaster = EnergyForecaster(window_size=forecast_window)
        self.rag_engine = RAGRecommendationEngine()
        
        # Alert management
        self.alerts: List[Dict[str, Any]] = []
        self.alert_callbacks: List[Callable] = []
        
        # Statistics
        self.room_stats: Dict[str, Dict[str, float]] = {}
        self.campus_stats: Dict[str, float] = {}
        
        # CSV logging
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.csv_file = None
        self.csv_writer = None
        
        # Threading for non-blocking operations
        self._lock = threading.Lock()
        self._running = False
        
        # Initialize CSV logging
        self._init_csv_logging()
        
        logger.info("Streaming pipeline initialized")
    
    def _init_csv_logging(self):
        """Initialize CSV logging for events."""
        today = datetime.now().strftime("%Y-%m-%d")
        csv_path = self.log_dir / f"events_{today}.csv"
        
        # Check if file exists and needs headers
        file_exists = csv_path.exists()
        
        self.csv_file = open(csv_path, 'a', newline='', encoding='utf-8')
        self.csv_writer = csv.DictWriter(self.csv_file, fieldnames=[
            'timestamp', 'device_id', 'room_id', 'power_w', 'occupancy', 
            'ac_temp', 'light_on', 'anomaly_detected', 'anomaly_type'
        ])
        
        if not file_exists:
            self.csv_writer.writeheader()
        
        logger.info(f"CSV logging initialized: {csv_path}")
    
    def register_alert_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Register a callback to be called when alerts are generated."""
        self.alert_callbacks.append(callback)
    
    def _get_or_create_room_state(self, room_id: str) -> RoomState:
        """Get or create room state for a room."""
        if room_id not in self.room_states:
            self.room_states[room_id] = RoomState(room_id)
        return self.room_states[room_id]
    
    def _update_room_statistics(self, room_id: str, power: float):
        """Update rolling statistics for a room."""
        room_state = self._get_or_create_room_state(room_id)
        
        # Calculate statistics
        stats = calculate_room_statistics(room_state.power_history)
        self.room_stats[room_id] = stats
        
        # Update campus-wide statistics
        self._update_campus_statistics()
    
    def _update_campus_statistics(self):
        """Update campus-wide statistics."""
        all_powers = []
        for room_state in self.room_states.values():
            if room_state.power_history:
                all_powers.extend(room_state.power_history[-10:])  # Last 10 readings per room
        
        if all_powers:
            self.campus_stats = {
                "total_power_w": sum(all_powers),
                "avg_power_w": sum(all_powers) / len(all_powers),
                "max_power_w": max(all_powers),
                "min_power_w": min(all_powers),
                "room_count": len(self.room_states),
                "active_devices": sum(1 for rs in self.room_states.values() 
                                     if rs.power_history and rs.power_history[-1] > 10)
            }
    
    def _log_event(self, event: Dict[str, Any], anomalies: List[Anomaly]):
        """Log event to CSV file."""
        try:
            anomaly_detected = len(anomalies) > 0
            anomaly_type = anomalies[0].anomaly_type if anomalies else ""
            
            log_data = {
                'timestamp': event.get('timestamp', ''),
                'device_id': event.get('device_id', ''),
                'room_id': event.get('room_id', ''),
                'power_w': event.get('power_w', 0),
                'occupancy': event.get('occupancy', 0),
                'ac_temp': event.get('ac_temp', 0),
                'light_on': event.get('light_on', False),
                'anomaly_detected': anomaly_detected,
                'anomaly_type': anomaly_type
            }
            
            with self._lock:
                self.csv_writer.writerow(log_data)
                self.csv_file.flush()
                
        except Exception as e:
            logger.error(f"Error logging event: {e}")
    
    def _publish_alert(self, alert: Dict[str, Any]):
        """Publish alert to callbacks and Pathway connector."""
        # Add timestamp
        alert['alert_timestamp'] = datetime.now().isoformat()
        
        # Store alert
        self.alerts.append(alert)
        
        # Keep only recent alerts (last 100)
        if len(self.alerts) > 100:
            self.alerts.pop(0)
        
        # Notify callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        # Publish to Pathway connector if available
        if self.pathway_connector:
            self.pathway_connector.publish_alert(alert)
        
        logger.info(f"Alert published: {alert['alert_type']} in {alert.get('room_id', 'unknown')}")
    
    def _generate_recommendation(self, anomaly: Anomaly, forecast: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate RAG-based recommendation for an anomaly."""
        try:
            # Convert anomaly to event format for RAG
            event_data = {
                "device_id": anomaly.device_id,
                "room_id": anomaly.room_id,
                "anomaly_type": anomaly.anomaly_type,
                "timestamp": anomaly.timestamp,
                "estimated_waste_w": anomaly.estimated_waste_w
            }
            
            # Generate recommendation
            recommendation = self.rag_engine.generate_recommendation(event_data, forecast)
            
            return format_recommendation_for_dashboard(recommendation)
            
        except Exception as e:
            logger.error(f"Error generating recommendation: {e}")
            return {
                "action": "Review energy usage",
                "explanation": "Unable to generate specific recommendation",
                "estimated_savings_kwh": 0.0,
                "priority": "low",
                "metadata": {"error": str(e)}
            }
    
    async def process_event(self, event: Dict[str, Any]):
        """
        Process a single sensor event through the pipeline.
        
        Args:
            event: Sensor event dictionary
        """
        try:
            # Extract event data
            room_id = event.get('room_id', '')
            power_w = event.get('power_w', 0)
            
            if not room_id:
                logger.warning("Event missing room_id, skipping")
                return
            
            # Get room state
            room_state = self._get_or_create_room_state(room_id)
            
            # Update room state
            room_state.update_with_event(event)
            
            # Update statistics
            self._update_room_statistics(room_id, power_w)
            
            # Add to forecaster
            self.forecaster.add_sample(power_w)
            
            # Detect anomalies
            anomalies = detect_all_anomalies(event, room_state)
            
            # Generate forecast (every 10 events to reduce load)
            forecast = None
            if len(self.room_states[room_id].power_history) % 10 == 0:
                forecast_result = self.forecaster.predict()
                if forecast_result:
                    forecast = format_forecast_for_dashboard(forecast_result)
            
            # Log event
            self._log_event(event, anomalies)
            
            # Generate alerts for anomalies
            for anomaly in anomalies:
                # Generate recommendation
                recommendation = self._generate_recommendation(anomaly, forecast)
                
                # Create alert
                alert = {
                    "alert_type": "energy_waste_anomaly",
                    "room_id": anomaly.room_id,
                    "device_id": anomaly.device_id,
                    "anomaly_type": anomaly.anomaly_type,
                    "severity": anomaly.severity,
                    "description": anomaly.description,
                    "estimated_waste_w": anomaly.estimated_waste_w,
                    "timestamp": anomaly.timestamp,
                    "recommendation": recommendation,
                    "forecast": forecast
                }
                
                # Publish alert
                self._publish_alert(alert)
            
            # Publish metrics periodically
            if len(self.room_states[room_id].power_history) % 20 == 0:
                metrics = {
                    "room_id": room_id,
                    "room_stats": self.room_stats.get(room_id, {}),
                    "campus_stats": self.campus_stats,
                    "anomaly_summary": get_anomaly_summary(anomalies),
                    "forecast": forecast
                }
                
                if self.pathway_connector:
                    self.pathway_connector.publish_metrics(metrics)
                    
        except Exception as e:
            logger.error(f"Error processing event: {e}")
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get current pipeline state for dashboard."""
        return {
            "room_states": {
                room_id: {
                    "current_occupancy": state.current_occupancy,
                    "power_history": state.power_history[-10:],  # Last 10 readings
                    "device_count": len(state.device_history),
                    "stats": self.room_stats.get(room_id, {})
                }
                for room_id, state in self.room_states.items()
            },
            "campus_stats": self.campus_stats,
            "recent_alerts": self.alerts[-10:],  # Last 10 alerts
            "anomaly_summary": get_anomaly_summary(self.alerts)
        }
    
    def get_forecast(self) -> Dict[str, Any]:
        """Get current energy forecast."""
        forecast_result = self.forecaster.predict()
        if forecast_result:
            return format_forecast_for_dashboard(forecast_result)
        return {"status": "insufficient_data"}
    
    def get_recommendations(self) -> List[Dict[str, Any]]:
        """Get recent recommendations."""
        recommendations = []
        for alert in self.alerts[-5:]:  # Last 5 alerts
            if "recommendation" in alert:
                recommendations.append(alert["recommendation"])
        return recommendations
    
    def start(self):
        """Start the streaming pipeline."""
        self._running = True
        logger.info("Streaming pipeline started")
    
    def stop(self):
        """Stop the streaming pipeline."""
        self._running = False
        
        # Close CSV file
        if self.csv_file:
            self.csv_file.close()
            
        logger.info("Streaming pipeline stopped")

# Convenience functions for integration

def create_pipeline_from_config(config: Dict[str, Any], pathway_connector: Optional[PathwayConnector] = None) -> StreamingPipeline:
    """Create pipeline from configuration."""
    return StreamingPipeline(
        pathway_connector=pathway_connector,
        forecast_window=config.get('forecast_window', 100),
        anomaly_window=config.get('anomaly_window', 50),
        log_dir=config.get('log_dir', 'data')
    )

async def run_pipeline_with_simulator(pipeline: StreamingPipeline, simulator_queue: asyncio.Queue):
    """Run pipeline with simulator queue (for standalone testing)."""
    pipeline.start()
    
    try:
        while True:
            try:
                # Get event from queue
                event = await asyncio.wait_for(simulator_queue.get(), timeout=1.0)
                
                # Process event
                await pipeline.process_event(event)
                
            except asyncio.TimeoutError:
                continue
                
    except KeyboardInterrupt:
        logger.info("Pipeline stopped by user")
    finally:
        pipeline.stop()