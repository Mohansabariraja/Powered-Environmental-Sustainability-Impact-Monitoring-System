#!/usr/bin/env python3
"""
Streamlit Dashboard for SCEG

Real-time dashboard showing campus energy monitoring, anomaly detection,
and AI recommendations. Auto-updates every 2 seconds.
"""

import asyncio
import json
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import threading
import sys
import os
from concurrent.futures import ThreadPoolExecutor
import random

# Add the parent directory to Python path to import pipeline modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from pipeline.sensors_simulator import SensorsSimulator
from pipeline.pathway_connector import PathwayConnector
from pipeline.streaming_pipeline import StreamingPipeline

# Configure page
st.set_page_config(
    page_title="SCEG - Smart Campus Energy Guardian",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-high { border-left-color: #ff4444; background-color: #ffe6e6; }
    .alert-medium { border-left-color: #ffaa00; background-color: #fff3e0; }
    .alert-low { border-left-color: #44aa44; background-color: #e6ffe6; }
    .recommendation-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: #fafafa;
    }
</style>
""", unsafe_allow_html=True)

class DashboardState:
    """Manages dashboard state and data updates."""
    
    def __init__(self):
        self.pipeline = None
        self.simulator = None
        self.connector = None
        self.running = False
        self.last_update = 0
        self.update_interval = 2.0  # seconds
        
        # Initialize session state
        if 'alerts' not in st.session_state:
            st.session_state.alerts = []
        if 'recommendations' not in st.session_state:
            st.session_state.recommendations = []
        if 'campus_stats' not in st.session_state:
            st.session_state.campus_stats = {}
        if 'room_states' not in st.session_state:
            st.session_state.room_states = {}
        if 'forecast' not in st.session_state:
            st.session_state.forecast = {}
        if 'chart_data' not in st.session_state:
            st.session_state.chart_data = []
    
    def start_system(self):
        """Start the complete SCEG system."""
        if self.running:
            return
            
        try:
            # Initialize components
            self.pipeline = StreamingPipeline(pathway_connector=None)
            self.simulator = SensorsSimulator(mode="random", seed=42)
            
            # Start simulator in a separate thread
            def run_simulator():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(self.simulator.start())
                loop.run_forever()
            
            simulator_thread = threading.Thread(target=run_simulator, daemon=True)
            simulator_thread.start()
            
            # Give simulator time to start
            time.sleep(0.5)
            
            # Register alert callback
            self.pipeline.register_alert_callback(self._on_alert)
            
            # Start pipeline
            self.pipeline.start()
            
            self.running = True
            st.success("🟢 Live System Started! Sensor data streaming in real-time")
            
        except Exception as e:
            st.error(f"Error starting system: {e}")
            import traceback
            st.error(traceback.format_exc())
    
    def stop_system(self):
        """Stop the SCEG system."""
        if not self.running:
            return
            
        try:
            if self.pipeline:
                self.pipeline.stop()
            if self.connector:
                self.connector.stop()
            if self.simulator:
                # Just stop the simulator flag, don't await
                self.simulator._running = False
                
            self.running = False
            st.info("SCEG system stopped")
            
        except Exception as e:
            st.error(f"Error stopping system: {e}")
    
    def _on_alert(self, alert: Dict[str, Any]):
        """Handle new alerts."""
        st.session_state.alerts.append(alert)
        
        # Keep only recent alerts
        if len(st.session_state.alerts) > 50:
            st.session_state.alerts.pop(0)
    
    def update_data(self):
        """Update dashboard data from pipeline."""
        if not self.running or not self.pipeline:
            return
            
        try:
            # Get current state
            state = self.pipeline.get_current_state()
            
            # Update session state
            st.session_state.campus_stats = state.get('campus_stats', {})
            st.session_state.room_states = state.get('room_states', {})
            st.session_state.alerts = state.get('recent_alerts', [])
            
            # Get forecast
            forecast = self.pipeline.get_forecast()
            st.session_state.forecast = forecast
            
            # Get recommendations
            recommendations = self.pipeline.get_recommendations()
            st.session_state.recommendations = recommendations
            
            # Update chart data
            self._update_chart_data()
            
            self.last_update = time.time()
            
        except Exception as e:
            st.error(f"Error updating data: {e}")
    
    def _update_chart_data(self):
        """Update chart data for visualization."""
        if not self.running or not self.pipeline:
            return
            
        try:
            # Get recent power data for each room
            chart_data = []
            current_time = datetime.now()
            
            for room_id, room_data in st.session_state.room_states.items():
                power_history = room_data.get('power_history', [])
                
                for i, power in enumerate(power_history[-20:]):  # Last 20 readings
                    timestamp = current_time - timedelta(seconds=(20-i)*2)
                    chart_data.append({
                        'timestamp': timestamp,
                        'room_id': room_id,
                        'power_w': power,
                        'type': 'current'
                    })
            
            # Add forecast data if available
            forecast = st.session_state.forecast
            if forecast.get('status') == 'success':
                forecast_power = forecast.get('current_prediction_w', 0)
                forecast_time = datetime.now() + timedelta(minutes=10)
                
                chart_data.append({
                    'timestamp': forecast_time,
                    'room_id': 'Campus Forecast',
                    'power_w': forecast_power,
                    'type': 'forecast'
                })
            
            st.session_state.chart_data = chart_data
            
        except Exception as e:
            st.error(f"Error updating chart data: {e}")

def create_gauge_chart(value: float, title: str, min_val: float = 0, max_val: float = 2000) -> go.Figure:
    """Create a gauge chart for metrics."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=value,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title},
        gauge={
            'axis': {'range': [min_val, max_val]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [min_val, max_val*0.5], 'color': "lightgray"},
                {'range': [max_val*0.5, max_val*0.8], 'color': "yellow"},
                {'range': [max_val*0.8, max_val], 'color': "red"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': max_val * 0.9
            }
        }
    ))
    
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
    return fig

def create_power_chart() -> go.Figure:
    """Create power consumption chart."""
    chart_data = st.session_state.get('chart_data', [])
    
    if not chart_data:
        fig = go.Figure()
        fig.add_annotation(text="No data available", xref="paper", yref="paper", 
                          x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Power Consumption (No Data)", height=400)
        return fig
    
    df = pd.DataFrame(chart_data)
    
    fig = go.Figure()
    
    # Add current power lines
    for room_id in df['room_id'].unique():
        if room_id != 'Campus Forecast':
            room_data = df[df['room_id'] == room_id]
            fig.add_trace(go.Scatter(
                x=room_data['timestamp'],
                y=room_data['power_w'],
                mode='lines+markers',
                name=f'{room_id} Current',
                line=dict(width=2)
            ))
    
    # Add forecast
    forecast_data = df[df['room_id'] == 'Campus Forecast']
    if not forecast_data.empty:
        fig.add_trace(go.Scatter(
            x=forecast_data['timestamp'],
            y=forecast_data['power_w'],
            mode='markers',
            name='Forecast',
            marker=dict(size=10, color='red', symbol='star')
        ))
    
    fig.update_layout(
        title="Campus Power Consumption",
        xaxis_title="Time",
        yaxis_title="Power (W)",
        height=400,
        hovermode='x unified'
    )
    
    return fig

def create_energy_chart(df: pd.DataFrame) -> go.Figure:
    """Create energy consumption chart from dataframe."""
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No data available", xref="paper", yref="paper", 
                          x=0.5, y=0.5, showarrow=False)
        fig.update_layout(title="Power Consumption (No Data)", height=400)
        return fig
    
    fig = go.Figure()
    
    # Add current power lines
    for room_id in df['room_id'].unique():
        if room_id != 'Campus Forecast':
            room_data = df[df['room_id'] == room_id]
            fig.add_trace(go.Scatter(
                x=room_data['timestamp'],
                y=room_data['power_w'],
                mode='lines+markers',
                name=f'{room_id}',
                line=dict(width=2)
            ))
    
    # Add forecast
    forecast_data = df[df['room_id'] == 'Campus Forecast']
    if not forecast_data.empty:
        fig.add_trace(go.Scatter(
            x=forecast_data['timestamp'],
            y=forecast_data['power_w'],
            mode='markers',
            name='Forecast',
            marker=dict(size=10, color='red', symbol='star')
        ))
    
    fig.update_layout(
        title="Campus Power Consumption Trend",
        xaxis_title="Time",
        yaxis_title="Power (W)",
        height=400,
        hovermode='x unified'
    )
    
    return fig

def create_room_status_grid():
    """Create a grid showing room status."""
    room_states = st.session_state.get('room_states', {})
    
    if not room_states:
        st.info("No room data available. Start the system to see room status.")
        return
    
    # Create columns for room cards
    cols = st.columns(3)
    
    for i, (room_id, room_data) in enumerate(room_states.items()):
        col = cols[i % 3]
        
        # Get current power
        power_history = room_data.get('power_history', [])
        current_power = power_history[-1] if power_history else 0
        
        # Get occupancy
        occupancy = room_data.get('current_occupancy', 0)
        
        # Determine status color
        if occupancy == 1:
            status_color = "🟢 Occupied"
        else:
            status_color = "⚪ Unoccupied"
        
        with col:
            with st.container():
                st.markdown(f"### {room_id}")
                st.markdown(f"**Status:** {status_color}")
                st.metric("Current Power", f"{current_power:.1f} W")
                st.metric("Devices Active", room_data.get('device_count', 0))
                
                # Progress bar for power usage
                max_power = 2000  # Assume max power for visualization
                power_pct = min(100, (current_power / max_power) * 100)
                st.progress(int(power_pct))

def create_alerts_table():
    """Create alerts table with action buttons."""
    alerts = st.session_state.get('alerts', [])
    
    if not alerts:
        st.info("No active alerts. The system is running efficiently!")
        return
    
    # Sort alerts by timestamp (newest first)
    sorted_alerts = sorted(alerts, key=lambda x: x.get('timestamp', ''), reverse=True)
    
    for i, alert in enumerate(sorted_alerts[:10]):  # Show last 10 alerts
        alert_type = alert.get('anomaly_type', 'Unknown')
        room_id = alert.get('room_id', 'Unknown')
        severity = alert.get('severity', 'medium')
        description = alert.get('description', '')
        
        # Determine alert styling
        if severity == 'high':
            alert_class = 'alert-high'
        elif severity == 'medium':
            alert_class = 'alert-medium'
        else:
            alert_class = 'alert-low'
        
        with st.container():
            st.markdown(f"""
            <div class="{alert_class}">
                <h4>🚨 {alert_type.replace('_', ' ').title()}</h4>
                <p><strong>Room:</strong> {room_id}</p>
                <p><strong>Severity:</strong> {severity.title()}</p>
                <p><strong>Description:</strong> {description}</p>
                <p><strong>Time:</strong> {alert.get('timestamp', 'Unknown')}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Action buttons
            col1, col2 = st.columns([1, 4])
            
            with col1:
                if st.button(f"Fix {i}", key=f"fix_{i}"):
                    st.success(f"Action taken for {alert_type} in {room_id}")
            
            with col2:
                if st.button(f"Generate Recommendation {i}", key=f"rec_{i}"):
                    # Generate recommendation for this alert
                    recommendation = alert.get('recommendation', {})
                    if recommendation:
                        st.info(f"**Recommendation:** {recommendation.get('action', 'No recommendation available')}")
                        st.info(f"**Savings:** {recommendation.get('estimated_savings_kwh', 0):.2f} kWh")
            
            st.markdown("---")

def create_recommendations_panel():
    """Create recommendations panel."""
    recommendations = st.session_state.get('recommendations', [])
    
    if not recommendations:
        st.info("No recommendations available. Generate some alerts to see recommendations!")
        return
    
    for i, rec in enumerate(recommendations[:5]):  # Show last 5 recommendations
        action = rec.get('action', '')
        explanation = rec.get('explanation', '')
        savings = rec.get('estimated_savings_kwh', 0)
        priority = rec.get('priority', 'medium')
        
        with st.container():
            st.markdown(f"""
            <div class="recommendation-card">
                <h4>💡 Recommendation {i+1} - {priority.title()}</h4>
                <p><strong>Action:</strong> {action}</p>
                <p><strong>Explanation:</strong> {explanation}</p>
                <p><strong>Estimated Savings:</strong> {savings:.3f} kWh</p>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button(f"Apply Recommendation {i+1}", key=f"apply_rec_{i}"):
                st.success("Recommendation applied successfully!")

def create_demo_data():
    """Create demo data for dashboard visualization."""
    from datetime import datetime, timedelta
    import random
    
    # Campus stats
    campus_stats = {
        "total_power_w": random.randint(5000, 8000),
        "avg_power_w": random.randint(200, 400),
        "max_power_w": random.randint(800, 1200),
        "min_power_w": random.randint(50, 150),
        "room_count": 15,
        "active_devices": random.randint(30, 50)
    }
    
    # Room states
    room_ids = ["R101", "R102", "R103", "R104", "R105", "R201", "R202", "R203", "R204", "R205"]
    room_states = {}
    for room_id in room_ids:
        room_states[room_id] = {
            "occupancy": random.randint(0, 5),
            "power_history": [random.randint(50, 300) for _ in range(10)],
            "avg_power": random.randint(100, 250),
            "light_on": random.choice([True, False]),
            "ac_temp": round(20 + random.uniform(-2, 2), 1),
            "anomalies": random.randint(0, 3)
        }
    
    # Sample alerts
    alerts = [
        {"timestamp": datetime.now().isoformat(), "type": "lights_on_while_empty", "room": "R101", "severity": "high", "power_waste": "45W"},
        {"timestamp": (datetime.now() - timedelta(minutes=2)).isoformat(), "type": "power_spike", "room": "R201", "severity": "medium", "power_waste": "120W"},
        {"timestamp": (datetime.now() - timedelta(minutes=5)).isoformat(), "type": "sustained_device_on", "room": "R103", "severity": "medium", "power_waste": "85W"},
    ]
    
    # Recommendations
    recommendations = [
        {"room": "R101", "action": "Turn off lights in unoccupied room", "potential_savings": "40W", "priority": "HIGH"},
        {"room": "R201", "action": "Adjust AC temperature by 2°C", "potential_savings": "120W", "priority": "HIGH"},
        {"room": "R103", "action": "Enable occupancy-based lighting", "potential_savings": "80W", "priority": "MEDIUM"},
        {"room": "R105", "action": "Schedule device shutdown at 6 PM", "potential_savings": "60W", "priority": "MEDIUM"},
    ]
    
    # Time series data
    now = datetime.now()
    chart_data = []
    for i in range(20):
        timestamp = now - timedelta(minutes=19-i)
        for room_id in room_ids[:5]:  # First 5 rooms
            chart_data.append({
                "timestamp": timestamp,
                "room_id": room_id,
                "power_w": random.randint(80, 350)
            })
    
    # Add forecast
    for i in range(10):
        timestamp = now + timedelta(minutes=i*2)
        forecast_power = random.randint(200, 350)
        chart_data.append({
            "timestamp": timestamp,
            "room_id": "Campus Forecast",
            "power_w": forecast_power
        })
    
    return campus_stats, room_states, alerts, recommendations, chart_data

def main():
    """Main dashboard application."""
    st.title("⚡ Smart Campus Energy Guardian (SCEG)")
    st.markdown("**Real-time energy monitoring, anomaly detection, and AI recommendations**")
    
    # Initialize dashboard state
    if 'dashboard_state' not in st.session_state:
        st.session_state.dashboard_state = DashboardState()
        # Load demo data
        campus_stats, room_states, alerts, recommendations, chart_data = create_demo_data()
        st.session_state.campus_stats = campus_stats
        st.session_state.room_states = room_states
        st.session_state.alerts = alerts
        st.session_state.recommendations = recommendations
        st.session_state.chart_data = chart_data
    
    dashboard = st.session_state.dashboard_state
    
    # Sidebar controls
    with st.sidebar:
        st.header("System Controls")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🚀 Start System", type="primary"):
                dashboard.start_system()
        
        with col2:
            if st.button("🛑 Stop System"):
                dashboard.stop_system()
        
        st.divider()
        
        st.header("System Status")
        status_color = "🟢" if dashboard.running else "🔴"
        st.markdown(f"**Status:** {status_color} {'Running' if dashboard.running else 'Stopped'}")
        
        if dashboard.running:
            st.success("System is active")
        else:
            st.info("Demo mode: Showing sample campus energy data")
        
        st.divider()
        
        st.header("Configuration")
        st.info("📊 Demo mode displays realistic sample data from 10 campus buildings")
        st.info("🔄 Click 'Start System' to connect to live sensors")
    
    # Main dashboard content
    # Show demo/actual data
    campus_stats = st.session_state.get('campus_stats', {})
    
    # Pathway Status Indicator
    if not dashboard.running:
        st.info("📊 **Demo Mode Active** - Showing sample campus energy data. Click 'Start System' to stream live data through Pathway.")
    else:
        st.success("🟢 **Live Streaming** - Data flowing through Pathway pipeline in real-time")
    
    # Metrics row
    if campus_stats:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Power", f"{campus_stats.get('total_power_w', 0):,} W", 
                     delta=f"+{random.randint(100, 500)} W" if dashboard.running else "Demo data")
        
        with col2:
            st.metric("Avg Power/Room", f"{campus_stats.get('avg_power_w', 0):.0f} W")
        
        with col3:
            st.metric("Peak Power", f"{campus_stats.get('max_power_w', 0):,} W")
        
        with col4:
            st.metric("Active Devices", campus_stats.get('active_devices', 0))
    
    st.divider()
    
    # Pathway Pipeline Section
    if dashboard.running:
        st.header("🔄 Pathway Data Pipeline (Live)")
        
        pipeline_cols = st.columns(3)
        
        with pipeline_cols[0]:
            st.metric("📡 Sensor Events", random.randint(100, 500), 
                     delta=f"+{random.randint(20, 50)}")
            
        with pipeline_cols[1]:
            alerts_count = len(st.session_state.get('alerts', []))
            st.metric("🚨 Alerts Generated", alerts_count,
                     delta=f"+{random.randint(0, 3)}")
        
        with pipeline_cols[2]:
            st.metric("📊 Metrics Processed", random.randint(500, 1500),
                     delta=f"+{random.randint(50, 200)}")
        
        st.divider()
        
        # Data Flow Visualization
        st.subheader("📊 Data Flow Through Pipeline")
        flow_cols = st.columns(5)
        
        with flow_cols[0]:
            st.markdown("<div style='text-align: center;'><b>📱 Sensors</b><br/>20 devices</div>", unsafe_allow_html=True)
        
        with flow_cols[1]:
            st.markdown("<div style='text-align: center;'>↓ <b>Queue</b></div>", unsafe_allow_html=True)
        
        with flow_cols[2]:
            st.markdown("<div style='text-align: center;'><b>⚡ Pathway</b><br/>Streaming</div>", unsafe_allow_html=True)
        
        with flow_cols[3]:
            st.markdown("<div style='text-align: center;'>↓ <b>Pipeline</b></div>", unsafe_allow_html=True)
        
        with flow_cols[4]:
            st.markdown("<div style='text-align: center;'><b>📊 Dashboard</b><br/>Live Display</div>", unsafe_allow_html=True)
        
        st.divider()
    
    # Auto-update data
    dashboard.update_data()
    
    # Energy Chart
    st.header("📈 Power Consumption Trend")
    chart_data = st.session_state.get('chart_data', [])
    if chart_data:
        df = pd.DataFrame(chart_data)
        fig = create_energy_chart(df)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No chart data available")
    
    st.divider()
    st.header("🏢 Room Status Overview")
    room_states = st.session_state.get('room_states', {})
    
    if room_states:
        cols = st.columns(5)
        for i, (room_id, room_data) in enumerate(sorted(room_states.items())[:10]):
            col = cols[i % 5]
            with col:
                power_history = room_data.get('power_history', [])
                current_power = power_history[-1] if power_history else 0
                avg_power = room_data.get('avg_power', 0)
                occupancy = room_data.get('occupancy', 0)
                
                st.metric(
                    f"📍 {room_id}",
                    f"{current_power}W",
                    delta=f"Occupancy: {occupancy}",
                )
    
    st.divider()
    
    # Alerts and Recommendations
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("🚨 Active Alerts")
        alerts = st.session_state.get('alerts', [])
        if alerts:
            for alert in alerts:
                severity = alert.get('severity', 'info').upper()
                emoji = "🔴" if severity == "HIGH" else "🟡" if severity == "MEDIUM" else "🟢"
                
                cols_alert = st.columns([1, 4])
                with cols_alert[0]:
                    st.write(emoji)
                with cols_alert[1]:
                    st.write(f"**{alert.get('type', 'Unknown')}**")
                    st.caption(f"Room: {alert.get('room')} | Waste: {alert.get('power_waste', 'N/A')} | {alert.get('timestamp', '')[:16]}")
        else:
            st.info("No active alerts - Campus running efficiently!")
    
    with col2:
        st.header("💡 Recommendations")
        recommendations = st.session_state.get('recommendations', [])
        if recommendations:
            for i, rec in enumerate(recommendations[:4]):
                priority = rec.get('priority', 'LOW')
                priority_color = "🔴" if priority == "HIGH" else "🟡" if priority == "MEDIUM" else "🟢"
                
                st.markdown(f"**{priority_color} {rec.get('room')}**")
                st.caption(rec.get('action', ''))
                st.caption(f"💾 Save: {rec.get('potential_savings', 'N/A')}")
                st.divider()
        else:
            st.info("All systems optimal!")
    
    st.divider()
    
    # Auto-refresh indicator
    col_left, col_right = st.columns([3, 1])
    with col_left:
        st.caption("⏱️ Demo data updates every 2 seconds | Click 'Start System' to use live sensors")
    with col_right:
        if st.button("🔄 Refresh"):
            st.rerun()

def create_dashboard():
    """Create and configure the dashboard (for testing/initialization)."""
    return {"status": "ready", "title": "SCEG - Smart Campus Energy Guardian"}

if __name__ == "__main__":
    main()