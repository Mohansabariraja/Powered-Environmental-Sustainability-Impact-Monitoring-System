#!/usr/bin/env python3
"""
Main Orchestrator for SCEG

Coordinates all components of the Smart Campus Energy Guardian system:
- Sensors Simulator
- Pathway Connector
- Streaming Pipeline
- Energy Forecaster
- RAG Recommendation Engine
- Dashboard

Provides a unified entry point for running the complete system.
"""

import asyncio
import logging
import sys
import os
import signal
import time
from pathlib import Path
from typing import Dict, Any, Optional
import argparse

# Import all components
from pipeline.sensors_simulator import SensorsSimulator
from pipeline.pathway_connector import PathwayConnector
from pipeline.streaming_pipeline import StreamingPipeline
from pipeline.energy_forecast import EnergyForecaster
from pipeline.rag_recommendation import RAGRecommendationEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('sceg.log')
    ]
)
logger = logging.getLogger(__name__)

class SCEGOrchestrator:
    """Main orchestrator for the SCEG system."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the SCEG orchestrator.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.running = False
        
        # Components
        self.simulator: Optional[SensorsSimulator] = None
        self.connector: Optional[PathwayConnector] = None
        self.pipeline: Optional[StreamingPipeline] = None
        self.forecaster: Optional[EnergyForecaster] = None
        self.rag_engine: Optional[RAGRecommendationEngine] = None
        
        # Tasks
        self.tasks: list = []
        
        # Statistics
        self.start_time = None
        self.events_processed = 0
        self.alerts_generated = 0
        
        logger.info("SCEG Orchestrator initialized")
    
    async def start(self):
        """Start the complete SCEG system."""
        if self.running:
            logger.warning("System already running")
            return
        
        logger.info("Starting SCEG system...")
        self.start_time = time.time()
        self.running = True
        
        try:
            # Initialize components
            await self._initialize_components()
            
            # Start components
            await self._start_components()
            
            # Start monitoring task
            monitor_task = asyncio.create_task(self._monitor_system())
            self.tasks.append(monitor_task)
            
            logger.info("SCEG system started successfully!")
            logger.info(self._get_startup_summary())
            
        except Exception as e:
            logger.error(f"Error starting SCEG system: {e}")
            await self.stop()
            raise
    
    async def stop(self):
        """Stop the SCEG system."""
        if not self.running:
            return
        
        logger.info("Stopping SCEG system...")
        self.running = False
        
        try:
            # Stop components in reverse order
            await self._stop_components()
            
            # Cancel tasks
            for task in self.tasks:
                task.cancel()
            
            if self.tasks:
                await asyncio.gather(*self.tasks, return_exceptions=True)
            
            logger.info("SCEG system stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping SCEG system: {e}")
    
    async def _initialize_components(self):
        """Initialize all system components."""
        logger.info("Initializing components...")
        
        # Initialize RAG Engine
        self.rag_engine = RAGRecommendationEngine(
            docs_path=self.config.get('docs_path', 'docs/knowledge'),
            openai_api_key=self.config.get('openai_api_key')
        )
        logger.info("✓ RAG Recommendation Engine initialized")
        
        # Initialize Forecaster
        self.forecaster = EnergyForecaster(
            window_size=self.config.get('forecast_window', 100),
            prediction_horizon=self.config.get('prediction_horizon', 10),
            retrain_interval=self.config.get('retrain_interval', 50),
            model_path=self.config.get('model_path', 'data/energy_model.pkl')
        )
        logger.info("✓ Energy Forecaster initialized")
        
        # Initialize Pathway Connector
        self.connector = PathwayConnector()
        logger.info("✓ Pathway Connector initialized")
        
        # Initialize Streaming Pipeline
        self.pipeline = StreamingPipeline(
            pathway_connector=self.connector,
            forecast_window=self.config.get('forecast_window', 100),
            anomaly_window=self.config.get('anomaly_window', 50),
            log_dir=self.config.get('log_dir', 'data')
        )
        logger.info("✓ Streaming Pipeline initialized")
        
        # Initialize Simulator
        self.simulator = SensorsSimulator(
            mode=self.config.get('simulator_mode', 'random'),
            seed=self.config.get('simulator_seed', 42),
            publish_interval=self.config.get('simulator_interval', 1.0)
        )
        logger.info("✓ Sensors Simulator initialized")
    
    async def _start_components(self):
        """Start all system components."""
        logger.info("Starting components...")
        
        # Start Simulator
        await self.simulator.start()
        logger.info("✓ Sensors Simulator started")
        
        # Start Pathway Connector
        self.connector.start_pathway_connector(self.simulator.get_queue())
        logger.info("✓ Pathway Connector started")
        
        # Start Streaming Pipeline
        self.pipeline.start()
        logger.info("✓ Streaming Pipeline started")
        
        # Register callbacks
        self.pipeline.register_alert_callback(self._on_alert)
        logger.info("✓ Alert callbacks registered")
    
    async def _stop_components(self):
        """Stop all system components."""
        logger.info("Stopping components...")
        
        # Stop Pipeline
        if self.pipeline:
            self.pipeline.stop()
            logger.info("✓ Streaming Pipeline stopped")
        
        # Stop Connector
        if self.connector:
            await self.connector.stop()
            logger.info("✓ Pathway Connector stopped")
        
        # Stop Simulator
        if self.simulator:
            await self.simulator.stop()
            logger.info("✓ Sensors Simulator stopped")
    
    def _on_alert(self, alert: Dict[str, Any]):
        """Handle new alerts."""
        self.alerts_generated += 1
        
        # Log alert
        logger.info(f"Alert generated: {alert.get('anomaly_type', 'unknown')} in {alert.get('room_id', 'unknown')}")
        
        # Print summary every 10 alerts
        if self.alerts_generated % 10 == 0:
            uptime = time.time() - self.start_time
            logger.info(f"System stats: {self.events_processed} events, {self.alerts_generated} alerts, {uptime:.1f}s uptime")
    
    async def _monitor_system(self):
        """Monitor system health and performance."""
        while self.running:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                if self.running:
                    # Get system status
                    if self.pipeline:
                        state = self.pipeline.get_current_state()
                        campus_stats = state.get('campus_stats', {})
                        
                        logger.debug(f"System status: {campus_stats.get('room_count', 0)} rooms, "
                                   f"{campus_stats.get('active_devices', 0)} devices, "
                                   f"{self.alerts_generated} alerts")
                    
            except Exception as e:
                logger.error(f"Error in system monitor: {e}")
    
    def _get_startup_summary(self) -> str:
        """Get startup summary for display."""
        summary = f"""
        ================================
        SCEG System Startup Summary
        ================================
        Components:
        ✓ Sensors Simulator: {self.config.get('simulator_mode', 'random')} mode, seed={self.config.get('simulator_seed', 42)}
        ✓ Pathway Connector: {'Native' if self.connector and hasattr(self.connector, 'PATHWAY_AVAILABLE') else 'Fallback'} mode
        ✓ Streaming Pipeline: Window sizes {self.config.get('anomaly_window', 50)}/{self.config.get('forecast_window', 100)}
        ✓ Energy Forecaster: {self.config.get('prediction_horizon', 10)} min horizon
        ✓ RAG Engine: {'LLM' if self.rag_engine and self.rag_engine.llm_available else 'Template'} mode
        
        Configuration:
        - Log directory: {self.config.get('log_dir', 'data')}
        - Model path: {self.config.get('model_path', 'data/energy_model.pkl')}
        - OpenAI API: {'Enabled' if self.config.get('openai_api_key') else 'Disabled (template fallback)'}
        
        Dashboard:
        - Streamlit app: http://localhost:8501
        - Auto-refresh: Every 2 seconds
        
        Commands:
        - Start dashboard: streamlit run dashboard/app.py
        - View logs: tail -f sceg.log
        ================================
        """
        return summary
    
    async def run(self):
        """Run the SCEG system until interrupted."""
        try:
            await self.start()
            
            # Keep running until interrupted
            while self.running:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            await self.stop()

def create_default_config() -> Dict[str, Any]:
    """Create default configuration."""
    return {
        # Simulator configuration
        'simulator_mode': 'random',  # 'random' or 'replay'
        'simulator_seed': 42,
        'simulator_interval': 1.0,  # seconds between messages per device
        
        # Pipeline configuration
        'anomaly_window': 50,
        'forecast_window': 100,
        'prediction_horizon': 10,  # minutes
        'retrain_interval': 50,    # samples
        
        # Paths
        'log_dir': 'data',
        'model_path': 'data/energy_model.pkl',
        'docs_path': 'docs/knowledge',
        
        # External services
        'openai_api_key': os.getenv('OPENAI_API_KEY'),
        
        # System behavior
        'demo_mode': True,
        'auto_start_dashboard': False
    }

async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Smart Campus Energy Guardian (SCEG)")
    parser.add_argument('--config', type=str, help='Path to config file')
    parser.add_argument('--mode', choices=['random', 'replay'], default='random', help='Simulator mode')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--dashboard', action='store_true', help='Start dashboard after system')
    parser.add_argument('--demo', action='store_true', help='Run in demo mode with reduced intervals')
    
    args = parser.parse_args()
    
    # Create configuration
    config = create_default_config()
    
    # Override with command line args
    if args.mode:
        config['simulator_mode'] = args.mode
    if args.seed:
        config['simulator_seed'] = args.seed
    if args.dashboard:
        config['auto_start_dashboard'] = True
    if args.demo:
        config['simulator_interval'] = 0.5  # Faster for demo
    
    # Create orchestrator
    orchestrator = SCEGOrchestrator(config)
    
    try:
        # Run system
        await orchestrator.run()
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Set up signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Run main
    asyncio.run(main())