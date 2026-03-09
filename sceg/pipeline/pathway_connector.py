#!/usr/bin/env python3
"""
Pathway Connector Module

Provides a wrapper to connect the sensors simulator to Pathway streaming pipeline.
Includes a fallback implementation for environments where Pathway is not available.
"""

import asyncio
import json
import logging
from typing import Any, Dict, Optional, Callable, List
from dataclasses import dataclass
from pathlib import Path
import os

# Try to import Pathway, but provide fallback if not available
try:
    import pathway as pw
    PATHWAY_AVAILABLE = True
    logging.info("Pathway is available, using native Pathway connector")
except ImportError:
    PATHWAY_AVAILABLE = False
    logging.warning("Pathway not available, using fallback connector")

@dataclass
class PathwayConfig:
    """Configuration for Pathway connector."""
    window_size: int = 100  # Rolling window size for analytics
    update_interval: float = 2.0  # Seconds between updates
    output_path: str = "data/pathway_output"

class PathwayTable:
    """Fallback implementation of Pathway table operations."""
    
    def __init__(self, name: str):
        self.name = name
        self.data = []
        self.callbacks = []
        
    def register_callback(self, callback: Callable):
        """Register a callback to be called when data is updated."""
        self.callbacks.append(callback)
        
    def append(self, row: Dict[str, Any]):
        """Append a row to the table."""
        self.data.append(row)
        # Notify callbacks
        for callback in self.callbacks:
            try:
                callback(row)
            except Exception as e:
                logging.error(f"Error in callback for {self.name}: {e}")
                
    def get_data(self) -> List[Dict[str, Any]]:
        """Get current table data."""
        return self.data.copy()
        
    def clear(self):
        """Clear table data."""
        self.data.clear()

class PathwayConnector:
    """Connector that bridges simulator queue to Pathway or fallback implementation."""
    
    def __init__(self, config: Optional[PathwayConfig] = None):
        """
        Initialize the connector.
        
        Args:
            config: Pathway configuration
        """
        self.config = config or PathwayConfig()
        self.running = False
        self.queue = None
        self.tasks = []
        
        # Pathway or fallback tables
        self.sensor_events_table = None
        self.alerts_table = None
        self.metrics_table = None
        
        # Initialize tables
        self._init_tables()
        
    def _init_tables(self):
        """Initialize Pathway tables or fallback implementations."""
        if PATHWAY_AVAILABLE:
            # Native Pathway implementation
            self.sensor_events_table = pw.io.csv.read(
                self.config.output_path,
                schema=pw.schema.Schema({
                    "device_id": str,
                    "room_id": str,
                    "timestamp": str,
                    "power_w": float,
                    "occupancy": int,
                    "ac_temp": float,
                    "light_on": bool
                }),
                mode="streaming"
            )
            self.alerts_table = pw.Table.empty()
            self.metrics_table = pw.Table.empty()
        else:
            # Fallback implementation
            self.sensor_events_table = PathwayTable("sensor_events")
            self.alerts_table = PathwayTable("alerts")
            self.metrics_table = PathwayTable("metrics")
            
    def start_pathway_connector(self, queue: asyncio.Queue):
        """
        Start the Pathway connector.
        
        Args:
            queue: Asyncio queue from sensors simulator
        """
        self.queue = queue
        self.running = True
        
        # Create output directory if using Pathway
        if PATHWAY_AVAILABLE:
            Path(self.config.output_path).mkdir(parents=True, exist_ok=True)
            
        # Start consumer task
        task = asyncio.create_task(self._consume_queue())
        self.tasks.append(task)
        
        logging.info(f"Pathway connector started (fallback: {not PATHWAY_AVAILABLE})")
        
    async def _consume_queue(self):
        """Consume messages from the simulator queue."""
        while self.running:
            try:
                # Get message from queue with timeout
                try:
                    message = await asyncio.wait_for(
                        self.queue.get(), 
                        timeout=self.config.update_interval
                    )
                except asyncio.TimeoutError:
                    continue
                    
                # Process message
                await self._process_message(message)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logging.error(f"Error consuming queue: {e}")
                await asyncio.sleep(1)
    
    async def _process_message(self, message: Dict[str, Any]):
        """Process a single sensor message."""
        try:
            # Add to sensor events table
            if PATHWAY_AVAILABLE:
                # For Pathway, we'd typically write to a file or use pw.io.write
                # For simplicity in this demo, we'll just log
                logging.debug(f"Pathway event: {message}")
            else:
                # Fallback: append to table
                self.sensor_events_table.append(message)
                
        except Exception as e:
            logging.error(f"Error processing message: {e}")
    
    def get_sensor_events(self) -> List[Dict[str, Any]]:
        """Get current sensor events (fallback mode only)."""
        if not PATHWAY_AVAILABLE and hasattr(self.sensor_events_table, 'get_data'):
            return self.sensor_events_table.get_data()
        return []
    
    def publish_alert(self, alert: Dict[str, Any]):
        """Publish an alert to the alerts table."""
        if PATHWAY_AVAILABLE:
            logging.info(f"Pathway alert: {alert}")
        else:
            self.alerts_table.append(alert)
            
    def publish_metrics(self, metrics: Dict[str, Any]):
        """Publish metrics to the metrics table."""
        if PATHWAY_AVAILABLE:
            logging.info(f"Pathway metrics: {metrics}")
        else:
            self.metrics_table.append(metrics)
    
    def register_sensor_callback(self, callback: Callable):
        """Register a callback for sensor events."""
        if not PATHWAY_AVAILABLE:
            self.sensor_events_table.register_callback(callback)
    
    def register_alert_callback(self, callback: Callable):
        """Register a callback for alerts."""
        if not PATHWAY_AVAILABLE:
            self.alerts_table.register_callback(callback)
    
    def register_metrics_callback(self, callback: Callable):
        """Register a callback for metrics."""
        if not PATHWAY_AVAILABLE:
            self.metrics_table.register_callback(callback)
    
    async def stop(self):
        """Stop the connector."""
        self.running = False
        logging.info("Stopping Pathway connector...")
        
        # Cancel tasks
        for task in self.tasks:
            task.cancel()
            
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
            
        # Clean up Pathway if available
        if PATHWAY_AVAILABLE:
            try:
                pw.run()
            except Exception as e:
                logging.error(f"Error stopping Pathway: {e}")

def create_pathway_connector(config: Optional[PathwayConfig] = None) -> PathwayConnector:
    """
    Factory function to create a Pathway connector.
    
    Args:
        config: Pathway configuration
        
    Returns:
        PathwayConnector instance
    """
    return PathwayConnector(config)

# Example usage and testing
async def test_connector():
    """Test the connector with a mock queue."""
    import sensors_simulator
    
    # Create simulator
    simulator = sensors_simulator.SensorsSimulator(mode="random", seed=42)
    
    # Create connector
    connector = PathwayConnector()
    
    # Start both
    await simulator.start()
    connector.start_pathway_connector(simulator.get_queue())
    
    # Register callbacks to see data
    def on_sensor_event(event):
        print(f"Sensor event: {event}")
        
    def on_alert(alert):
        print(f"Alert: {alert}")
        
    connector.register_sensor_callback(on_sensor_event)
    connector.register_alert_callback(on_alert)
    
    # Run for a short time
    await asyncio.sleep(5)
    
    # Stop
    await connector.stop()
    await simulator.stop()

if __name__ == "__main__":
    asyncio.run(test_connector())