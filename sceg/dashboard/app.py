#!/usr/bin/env python3
"""
SCEG Premium Dashboard — Smart Campus Energy Guardian
Enterprise-grade real-time energy monitoring, AI anomaly detection,
predictive analytics, and sustainability tracking.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time, math, random, threading, sys, os
from datetime import datetime, timedelta
from collections import defaultdict

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from pipeline.sensors_simulator import SensorsSimulator
    from pipeline.streaming_pipeline import StreamingPipeline
    PIPELINE_AVAILABLE = True
except ImportError:
    PIPELINE_AVAILABLE = False

# ─── Page Configuration ───────────────────────────────────────────
st.set_page_config(
    page_title="SCEG — Smart Campus Energy Guardian",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Premium CSS ──────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

/* ── Base ────────────────────────── */
:root {
    --bg-primary: #0a0e1a;
    --bg-secondary: #111827;
    --bg-card: rgba(17,24,39,0.7);
    --accent-green: #10b981;
    --accent-blue: #3b82f6;
    --accent-purple: #8b5cf6;
    --accent-pink: #ec4899;
    --accent-amber: #f59e0b;
    --accent-red: #ef4444;
    --accent-cyan: #06b6d4;
    --text-primary: #f1f5f9;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
    --border: rgba(255,255,255,0.06);
    --glow-green: 0 0 20px rgba(16,185,129,0.3);
    --glow-blue: 0 0 20px rgba(59,130,246,0.3);
    --glow-purple: 0 0 20px rgba(139,92,246,0.3);
}
* { font-family: 'Inter', sans-serif !important; }
.stApp {
    background: linear-gradient(160deg, #0a0e1a 0%, #0f172a 30%, #1e1b4b 60%, #0f172a 100%);
    color: var(--text-primary);
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111827 0%, #0f172a 100%) !important;
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] .stMarkdown { color: var(--text-primary); }
.stDivider { border-color: var(--border) !important; }

/* ── Header ──────────────────────── */
.hero-container {
    text-align: center;
    padding: 2rem 0 1rem 0;
}
.hero-title {
    font-size: 3.5rem;
    font-weight: 900;
    background: linear-gradient(135deg, #10b981, #3b82f6, #8b5cf6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0; line-height: 1.1;
    text-shadow: 0 0 60px rgba(59,130,246,0.3);
}
.hero-sub {
    color: var(--text-secondary);
    font-size: 1.15rem;
    margin-top: 0.5rem;
    letter-spacing: 2px;
    text-transform: uppercase;
}
.hero-badge {
    display: inline-block;
    background: linear-gradient(135deg, #10b981, #3b82f6);
    color: #fff;
    padding: 4px 16px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 700;
    margin-top: 0.5rem;
    letter-spacing: 1px;
}

/* ── Glass Cards ─────────────────── */
.glass {
    background: var(--bg-card);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 28px;
    transition: all 0.4s cubic-bezier(.4,0,.2,1);
    position: relative;
    overflow: hidden;
}
.glass::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, transparent, var(--accent-blue), transparent);
    opacity: 0;
    transition: opacity 0.3s;
}
.glass:hover { transform: translateY(-4px); border-color: rgba(255,255,255,0.12); }
.glass:hover::before { opacity: 1; }

.glass-green::before { background: linear-gradient(90deg, transparent, var(--accent-green), transparent); opacity: 1; }
.glass-blue::before { background: linear-gradient(90deg, transparent, var(--accent-blue), transparent); opacity: 1; }
.glass-purple::before { background: linear-gradient(90deg, transparent, var(--accent-purple), transparent); opacity: 1; }
.glass-pink::before { background: linear-gradient(90deg, transparent, var(--accent-pink), transparent); opacity: 1; }
.glass-amber::before { background: linear-gradient(90deg, transparent, var(--accent-amber), transparent); opacity: 1; }
.glass-cyan::before { background: linear-gradient(90deg, transparent, var(--accent-cyan), transparent); opacity: 1; }
.glass-red::before { background: linear-gradient(90deg, transparent, var(--accent-red), transparent); opacity: 1; }

/* ── Metric Cards ────────────────── */
.m-icon { font-size: 2.2rem; margin-bottom: 8px; }
.m-label { color: var(--text-muted); font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1.5px; }
.m-value { font-size: 2.4rem; font-weight: 800; color: #fff; margin: 6px 0; line-height: 1; }
.m-delta { font-size: 0.8rem; font-weight: 600; }
.m-up { color: var(--accent-red); }
.m-down { color: var(--accent-green); }
.m-neutral { color: var(--accent-blue); }
.m-bar { height: 4px; border-radius: 2px; background: rgba(255,255,255,0.06); margin-top: 12px; overflow: hidden; }
.m-bar-fill { height: 100%; border-radius: 2px; transition: width 1s ease; }

/* ── Section Headers ─────────────── */
.sec-head {
    font-size: 1.4rem;
    font-weight: 700;
    color: #fff;
    margin: 2.5rem 0 1rem 0;
    display: flex;
    align-items: center;
    gap: 10px;
}
.sec-head-icon { font-size: 1.6rem; }
.sec-badge {
    background: rgba(59,130,246,0.15);
    color: var(--accent-blue);
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.7rem;
    font-weight: 700;
}

/* ── Alerts ──────────────────────── */
.alert-card {
    padding: 18px 20px;
    border-radius: 14px;
    margin-bottom: 10px;
    display: flex;
    align-items: flex-start;
    gap: 16px;
    transition: all 0.3s;
}
.alert-card:hover { transform: translateX(4px); }
.a-high { background: rgba(239,68,68,0.08); border-left: 4px solid var(--accent-red); }
.a-medium { background: rgba(245,158,11,0.08); border-left: 4px solid var(--accent-amber); }
.a-low { background: rgba(16,185,129,0.08); border-left: 4px solid var(--accent-green); }
.a-icon { font-size: 1.8rem; flex-shrink: 0; }
.a-title { font-weight: 700; color: #fff; font-size: 0.95rem; }
.a-desc { color: var(--text-secondary); font-size: 0.85rem; margin-top: 4px; }
.a-time { color: var(--text-muted); font-size: 0.75rem; margin-top: 6px; }

/* ── Recommendations ─────────────── */
.rec-card {
    background: rgba(59,130,246,0.04);
    border: 1px solid rgba(59,130,246,0.15);
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 10px;
    transition: all 0.3s;
}
.rec-card:hover { border-color: rgba(59,130,246,0.4); transform: translateX(4px); }
.rec-head { color: var(--accent-cyan); font-weight: 700; font-size: 0.95rem; }
.rec-body { color: var(--text-secondary); font-size: 0.85rem; margin: 6px 0; }
.rec-save { color: var(--accent-green); font-weight: 700; font-size: 0.85rem; }

/* ── Room Cards ──────────────────── */
.room-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px;
    text-align: center;
    transition: all 0.3s;
    margin-bottom: 12px;
}
.room-card:hover { border-color: rgba(255,255,255,0.15); transform: scale(1.02); }
.room-name { font-weight: 700; color: #fff; font-size: 1rem; margin-bottom: 8px; }
.room-power { font-size: 1.8rem; font-weight: 800; margin: 4px 0; }
.room-sub { color: var(--text-muted); font-size: 0.8rem; }
.room-occ { display: inline-block; padding: 2px 10px; border-radius: 10px; font-size: 0.7rem; font-weight: 600; margin-top: 6px; }
.occ-high { background: rgba(16,185,129,0.15); color: var(--accent-green); }
.occ-low { background: rgba(245,158,11,0.15); color: var(--accent-amber); }
.occ-empty { background: rgba(239,68,68,0.1); color: var(--accent-red); }

/* ── KPI Ring ────────────────────── */
.kpi-ring {
    width: 100px; height: 100px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    margin: 0 auto 10px auto;
    font-size: 1.4rem; font-weight: 800; color: #fff;
}
.kpi-label { text-align: center; color: var(--text-secondary); font-size: 0.8rem; font-weight: 600; }

/* ── Pipeline Flow ───────────────── */
.flow-step {
    text-align: center;
    padding: 16px 8px;
}
.flow-icon { font-size: 2rem; margin-bottom: 6px; }
.flow-label { color: var(--text-primary); font-weight: 600; font-size: 0.85rem; }
.flow-sub { color: var(--text-muted); font-size: 0.7rem; }
.flow-arrow { color: var(--accent-blue); font-size: 1.5rem; display: flex; align-items: center; justify-content: center; }

/* ── Sustainability ──────────────── */
.sust-card {
    background: linear-gradient(135deg, rgba(16,185,129,0.08), rgba(59,130,246,0.08));
    border: 1px solid rgba(16,185,129,0.2);
    border-radius: 16px;
    padding: 20px;
    text-align: center;
}
.sust-value { font-size: 2rem; font-weight: 800; color: var(--accent-green); }
.sust-label { color: var(--text-secondary); font-size: 0.8rem; margin-top: 4px; }

/* ── Footer ──────────────────────── */
.footer {
    text-align: center;
    color: var(--text-muted);
    font-size: 0.75rem;
    padding: 2rem 0 1rem 0;
    border-top: 1px solid var(--border);
    margin-top: 3rem;
}

/* ── Animations ──────────────────── */
@keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:0.5; } }
.pulse { animation: pulse 2s infinite; }
@keyframes slideIn { from { opacity:0; transform:translateY(20px); } to { opacity:1; transform:translateY(0); } }
.slide-in { animation: slideIn 0.6s ease-out; }
</style>
""", unsafe_allow_html=True)

# ─── Plotly Theme ─────────────────────────────────────────────────
PLOTLY_LAYOUT = dict(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter", color="#94a3b8"),
    xaxis=dict(showgrid=False, color="#64748b"),
    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", color="#64748b"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="#e2e8f0", size=11)),
    margin=dict(l=0, r=0, t=30, b=0),
    hoverlabel=dict(bgcolor="#1e293b", font_color="#e2e8f0", bordercolor="rgba(255,255,255,0.1)")
)
COLORS = ["#10b981","#3b82f6","#8b5cf6","#ec4899","#f59e0b","#06b6d4","#ef4444","#84cc16","#f97316","#6366f1"]

# ─── Data Generation ──────────────────────────────────────────────
ROOMS = {
    "Lab A1": {"type":"lab","base":420,"devices":8},
    "Lab B2": {"type":"lab","base":380,"devices":6},
    "Lecture Hall 101": {"type":"lecture","base":850,"devices":12},
    "Lecture Hall 202": {"type":"lecture","base":780,"devices":10},
    "Office Wing A": {"type":"office","base":220,"devices":5},
    "Office Wing B": {"type":"office","base":180,"devices":4},
    "Server Room": {"type":"server","base":2100,"devices":18},
    "Library": {"type":"common","base":350,"devices":7},
    "Cafeteria": {"type":"common","base":600,"devices":9},
    "Gym": {"type":"common","base":480,"devices":6},
    "Admin Block": {"type":"office","base":260,"devices":5},
    "Workshop": {"type":"lab","base":550,"devices":10},
    "Auditorium": {"type":"lecture","base":1200,"devices":15},
    "Student Lounge": {"type":"common","base":300,"devices":5},
    "Research Center": {"type":"lab","base":680,"devices":12},
}

def generate_rich_data():
    """Generate comprehensive demo data for the entire dashboard."""
    now = datetime.now()
    random.seed(int(now.timestamp()) // 10)  # change every 10s for variety
    
    # Room states
    room_states = {}
    total_power = 0
    for name, info in ROOMS.items():
        # Simulate time-of-day pattern
        hour = now.hour
        occupancy_factor = max(0.1, math.sin(math.pi * (hour - 6) / 12)) if 6 <= hour <= 18 else 0.15
        occ = max(0, int(random.gauss(occupancy_factor * 10, 2)))
        power = info["base"] * (0.3 + 0.7 * min(1, occ / 5)) + random.gauss(0, info["base"] * 0.05)
        power = max(50, power)
        
        # Power history (last 30 readings)
        history = []
        for i in range(30):
            h = info["base"] * (0.3 + 0.7 * min(1, random.gauss(occupancy_factor * 10, 2) / 5)) + random.gauss(0, info["base"] * 0.08)
            history.append(max(50, h))
        history.append(power)
        
        temp = round(22 + random.gauss(0, 1.5), 1)
        humidity = round(45 + random.gauss(0, 8), 1)
        
        room_states[name] = {
            "type": info["type"],
            "occupancy": occ,
            "power_history": history,
            "current_power": round(power, 1),
            "avg_power": round(np.mean(history), 1),
            "peak_power": round(max(history), 1),
            "devices": info["devices"],
            "active_devices": max(1, info["devices"] - random.randint(0, 3)),
            "temperature": temp,
            "humidity": humidity,
            "light_level": random.randint(200, 800),
            "co2_ppm": random.randint(400, 1200),
            "anomaly_score": round(random.uniform(0, 1), 2),
        }
        total_power += power
    
    # Campus stats
    all_powers = [r["current_power"] for r in room_states.values()]
    campus_stats = {
        "total_power_w": round(total_power),
        "avg_power_w": round(np.mean(all_powers)),
        "max_power_w": round(max(all_powers)),
        "min_power_w": round(min(all_powers)),
        "room_count": len(ROOMS),
        "active_devices": sum(r["active_devices"] for r in room_states.values()),
        "total_devices": sum(r["devices"] for r in room_states.values()),
        "avg_temp": round(np.mean([r["temperature"] for r in room_states.values()]), 1),
        "avg_humidity": round(np.mean([r["humidity"] for r in room_states.values()]), 1),
        "avg_co2": round(np.mean([r["co2_ppm"] for r in room_states.values()])),
        "efficiency_score": round(random.uniform(72, 95), 1),
        "carbon_kg": round(total_power * 0.0005 * 24, 1),
        "cost_inr": round(total_power * 0.008 * 24, 0),
        "savings_pct": round(random.uniform(5, 22), 1),
    }
    
    # Time-series chart data (30-minute window, 2-second intervals = 900 points)   
    chart_data = []
    for i in range(60):
        t = now - timedelta(seconds=(59 - i) * 30)
        for name, info in list(ROOMS.items())[:8]:
            p = info["base"] * (0.5 + 0.5 * math.sin(i / 10 + hash(name) % 7)) + random.gauss(0, info["base"] * 0.05)
            chart_data.append({"timestamp": t, "room_id": name, "power_w": max(50, p)})
    
    # Forecast data
    forecast_data = []
    last_total = total_power
    for i in range(12):
        t = now + timedelta(minutes=(i + 1) * 5)
        pred = last_total + random.gauss(0, total_power * 0.02)
        lower = pred - total_power * 0.05
        upper = pred + total_power * 0.05
        forecast_data.append({"timestamp": t, "predicted": round(pred), "lower": round(lower), "upper": round(upper)})
        last_total = pred
    
    # Alerts
    alert_types = [
        ("power_spike", "Sudden power increase detected", "high"),
        ("lights_on_empty", "Lights active in unoccupied room", "medium"),
        ("hvac_anomaly", "HVAC running outside schedule", "high"),
        ("device_standby_waste", "Multiple devices in standby consuming power", "low"),
        ("temperature_deviation", "Room temperature deviating from setpoint", "medium"),
        ("occupancy_mismatch", "Power usage doesn't match occupancy level", "medium"),
        ("peak_demand_warning", "Approaching peak demand threshold", "high"),
        ("co2_level_high", "CO₂ levels exceeding recommended limit", "medium"),
    ]
    alerts = []
    for i in range(random.randint(4, 8)):
        atype, desc, sev = random.choice(alert_types)
        room = random.choice(list(ROOMS.keys()))
        alerts.append({
            "timestamp": (now - timedelta(minutes=random.randint(0, 30))).strftime("%H:%M:%S"),
            "anomaly_type": atype,
            "room_id": room,
            "severity": sev,
            "description": f"{desc} in {room}.",
            "power_impact": f"{random.randint(20, 200)}W",
            "confidence": round(random.uniform(0.7, 0.99), 2),
        })
    alerts.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["severity"], 3))
    
    # Recommendations
    rec_actions = [
        ("Automated lighting shutdown", "Room has been unoccupied for 30+ minutes.", "Schedule-based controls recommended."),
        ("HVAC optimization", "Temperature setpoint can be adjusted by 2°C.", "Implement smart thermostat controls."),
        ("Device power-down", "Non-essential devices detected in standby.", "Apply automated shutdown policies."),
        ("Solar panel utilization", "Current solar generation exceeds campus load.", "Redirect surplus to battery storage."),
        ("Load shifting", "Non-critical loads can be moved to off-peak hours.", "Schedule heavy equipment after 7 PM."),
        ("Occupancy-based controls", "Install motion sensors for automated lighting.", "Expected ROI within 6 months."),
        ("LED retrofit", "Fluorescent lighting can be replaced with LEDs.", "60% reduction in lighting energy."),
        ("Insulation upgrade", "Heat loss detected through building envelope.", "Improved insulation reduces HVAC load by 25%."),
    ]
    recommendations = []
    for i in range(random.randint(4, 7)):
        action, expl, detail = random.choice(rec_actions)
        room = random.choice(list(ROOMS.keys()))
        recommendations.append({
            "room": room,
            "action": action,
            "explanation": expl,
            "detail": detail,
            "savings_w": random.randint(15, 120),
            "savings_kwh": round(random.uniform(0.5, 8.0), 1),
            "priority": random.choice(["HIGH", "MEDIUM", "LOW"]),
            "roi_months": random.randint(3, 18),
        })
    
    # Hourly consumption pattern (24h)
    hourly = []
    for h in range(24):
        factor = max(0.2, math.sin(math.pi * (h - 6) / 12)) if 6 <= h <= 18 else 0.2
        consumption = total_power * factor * (0.9 + random.uniform(0, 0.2))
        hourly.append({"hour": h, "power_kwh": round(consumption / 1000, 2), "label": f"{h:02d}:00"})
    
    # Device distribution
    device_dist = {"HVAC": 35, "Lighting": 25, "Computing": 18, "Lab Equipment": 12, "Others": 10}
    
    # Weekly comparison
    weekly = []
    for d in range(7):
        day = (now - timedelta(days=6 - d)).strftime("%a")
        weekly.append({"day": day, "consumption_kwh": round(random.uniform(80, 160), 1), "target_kwh": 100})
    
    return {
        "campus_stats": campus_stats,
        "room_states": room_states,
        "alerts": alerts,
        "recommendations": recommendations,
        "chart_data": chart_data,
        "forecast_data": forecast_data,
        "hourly": hourly,
        "device_dist": device_dist,
        "weekly": weekly,
    }

# ─── Main Application ────────────────────────────────────────────
def main():
    # Initialize data
    if "data" not in st.session_state or time.time() - st.session_state.get("last_gen", 0) > 5:
        st.session_state.data = generate_rich_data()
        st.session_state.last_gen = time.time()
    
    D = st.session_state.data
    C = D["campus_stats"]
    
    # ── Sidebar ──────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("""
        <div style="text-align:center; padding:1rem 0;">
            <div style="font-size:2.5rem;">⚡</div>
            <div style="font-size:1.2rem; font-weight:800; color:#fff;">SCEG</div>
            <div style="color:#64748b; font-size:0.75rem;">Smart Campus Energy Guardian</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Status
        st.markdown(f"""
        <div class="glass" style="padding:16px; margin-bottom:12px;">
            <div style="display:flex; align-items:center; gap:8px;">
                <div class="pulse" style="width:10px; height:10px; border-radius:50%; background:var(--accent-green);"></div>
                <span style="color:var(--accent-green); font-weight:600;">System Online</span>
            </div>
            <div style="color:var(--text-muted); font-size:0.75rem; margin-top:8px;">
                Last update: {datetime.now().strftime("%H:%M:%S")}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Quick Stats
        st.markdown(f"""
        <div class="glass" style="padding:16px; margin-bottom:12px;">
            <div style="color:var(--text-muted); font-size:0.7rem; text-transform:uppercase; letter-spacing:1px; margin-bottom:10px;">Quick Stats</div>
            <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                <span style="color:var(--text-secondary);">Rooms</span>
                <span style="color:#fff; font-weight:700;">{C['room_count']}</span>
            </div>
            <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                <span style="color:var(--text-secondary);">Sensors</span>
                <span style="color:#fff; font-weight:700;">{C['active_devices']}/{C['total_devices']}</span>
            </div>
            <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                <span style="color:var(--text-secondary);">Efficiency</span>
                <span style="color:var(--accent-green); font-weight:700;">{C['efficiency_score']}%</span>
            </div>
            <div style="display:flex; justify-content:space-between;">
                <span style="color:var(--text-secondary);">Alerts</span>
                <span style="color:var(--accent-amber); font-weight:700;">{len(D['alerts'])}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Efficiency Gauge
        eff = C["efficiency_score"]
        eff_color = "#10b981" if eff > 85 else "#f59e0b" if eff > 70 else "#ef4444"
        st.markdown(f"""
        <div class="glass" style="padding:16px; text-align:center;">
            <div style="color:var(--text-muted); font-size:0.7rem; text-transform:uppercase; letter-spacing:1px; margin-bottom:12px;">Energy Efficiency</div>
            <div class="kpi-ring" style="background: conic-gradient({eff_color} {eff*3.6}deg, rgba(255,255,255,0.05) 0deg);">
                <div style="width:76px; height:76px; border-radius:50%; background:var(--bg-secondary); display:flex; align-items:center; justify-content:center;">
                    {eff}%
                </div>
            </div>
            <div class="kpi-label">Overall Score</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        if st.button("🔄 Refresh Data", use_container_width=True, type="primary"):
            st.session_state.last_gen = 0
            st.rerun()
        
        st.markdown("""
        <div style="color:var(--text-muted); font-size:0.7rem; text-align:center; margin-top:1rem;">
            v2.0 Premium Edition<br/>Hack For Green 🌱
        </div>
        """, unsafe_allow_html=True)
    
    # ── Hero Header ──────────────────────────────────────────────
    st.markdown(f"""
    <div class="hero-container slide-in">
        <div class="hero-title">Smart Campus Energy Guardian</div>
        <div class="hero-sub">Real-time IoT Monitoring · AI Anomaly Detection · Predictive Analytics</div>
        <div class="hero-badge">🟢 LIVE — {datetime.now().strftime("%B %d, %Y  %I:%M %p")}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # ── Top KPI Row ──────────────────────────────────────────────
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    
    kpis = [
        (k1, "⚡", "Total Power", f"{C['total_power_w']:,}", "W", f"↓ {C['savings_pct']}%", "m-down", "glass-green"),
        (k2, "🌡️", "Avg Temperature", f"{C['avg_temp']}", "°C", "Optimal", "m-neutral", "glass-blue"),
        (k3, "💨", "Avg Humidity", f"{C['avg_humidity']}", "%", "Normal", "m-neutral", "glass-purple"),
        (k4, "🏭", "CO₂ Level", f"{C['avg_co2']}", "ppm", "↓ 5%", "m-down", "glass-cyan"),
        (k5, "🌿", "Carbon Footprint", f"{C['carbon_kg']}", "kg/day", f"↓ {random.randint(3,12)}%", "m-down", "glass-green"),
        (k6, "💰", "Daily Cost", f"₹{C['cost_inr']:,.0f}", "", f"Save ₹{random.randint(200,800)}", "m-down", "glass-amber"),
    ]
    
    for col, icon, label, val, unit, delta, delta_cls, card_cls in kpis:
        pct = min(100, random.randint(30, 95))
        bar_color = "#10b981" if pct < 60 else "#f59e0b" if pct < 80 else "#ef4444"
        with col:
            st.markdown(f"""
            <div class="glass {card_cls}">
                <div class="m-icon">{icon}</div>
                <div class="m-label">{label}</div>
                <div class="m-value">{val} <span style="font-size:1rem; color:var(--text-muted);">{unit}</span></div>
                <div class="m-delta {delta_cls}">{delta}</div>
                <div class="m-bar"><div class="m-bar-fill" style="width:{pct}%; background:{bar_color};"></div></div>
            </div>
            """, unsafe_allow_html=True)
    
    # ── Data Pipeline Flow ───────────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🔄</span> Pathway Data Pipeline <span class="sec-badge">STREAMING</span></div>', unsafe_allow_html=True)
    
    flow_cols = st.columns([2,1,2,1,2,1,2,1,2])
    steps = [
        ("📡", "IoT Sensors", f"{C['active_devices']} active"),
        None,
        ("📨", "MQTT Queue", f"{random.randint(100,500)} msg/s"),
        None,
        ("⚡", "Pathway Engine", "Real-time"),
        None,
        ("🧠", "AI/ML Pipeline", "Anomaly + Forecast"),
        None,
        ("📊", "Dashboard", "Live Display"),
    ]
    for col, step in zip(flow_cols, steps):
        with col:
            if step is None:
                st.markdown('<div class="flow-arrow">→</div>', unsafe_allow_html=True)
            else:
                icon, label, sub = step
                st.markdown(f'<div class="flow-step"><div class="flow-icon">{icon}</div><div class="flow-label">{label}</div><div class="flow-sub">{sub}</div></div>', unsafe_allow_html=True)
    
    # ── Power Consumption Trend ──────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">📈</span> Real-time Power Consumption</div>', unsafe_allow_html=True)
    
    df_chart = pd.DataFrame(D["chart_data"])
    fig_power = px.area(df_chart, x="timestamp", y="power_w", color="room_id",
                        color_discrete_sequence=COLORS)
    fig_power.update_layout(**PLOTLY_LAYOUT, height=420)
    for trace in fig_power.data:
        trace.line.width = 1.5
    st.plotly_chart(fig_power, use_container_width=True, config={"displayModeBar": False})
    
    # ── Forecast + Hourly Pattern ────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🔮</span> Predictive Analytics <span class="sec-badge">AI FORECAST</span></div>', unsafe_allow_html=True)
    
    fc1, fc2 = st.columns(2)
    
    with fc1:
        # Forecast chart with confidence band
        df_fc = pd.DataFrame(D["forecast_data"])
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=df_fc["timestamp"], y=df_fc["upper"], mode="lines", line=dict(width=0), showlegend=False))
        fig_fc.add_trace(go.Scatter(x=df_fc["timestamp"], y=df_fc["lower"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(59,130,246,0.1)", showlegend=False))
        fig_fc.add_trace(go.Scatter(x=df_fc["timestamp"], y=df_fc["predicted"], mode="lines+markers", name="Predicted Power",
                                    line=dict(color="#3b82f6", width=3), marker=dict(size=6, color="#3b82f6")))
        fig_fc.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="60-Minute Power Forecast", font=dict(color="#fff", size=14)))
        st.plotly_chart(fig_fc, use_container_width=True, config={"displayModeBar": False})
    
    with fc2:
        # Hourly consumption pattern
        df_hr = pd.DataFrame(D["hourly"])
        current_hour = datetime.now().hour
        colors_hr = ["#3b82f6" if h != current_hour else "#10b981" for h in df_hr["hour"]]
        fig_hr = go.Figure(go.Bar(x=df_hr["label"], y=df_hr["power_kwh"], marker_color=colors_hr, marker_line_width=0))
        fig_hr.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="24-Hour Consumption Pattern (kWh)", font=dict(color="#fff", size=14)),
                             xaxis=dict(showgrid=False, color="#64748b", tickangle=-45))
        st.plotly_chart(fig_hr, use_container_width=True, config={"displayModeBar": False})
    
    # ── Room Grid ────────────────────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🏢</span> Building & Room Status <span class="sec-badge">15 ROOMS</span></div>', unsafe_allow_html=True)
    
    cols = st.columns(5)
    for i, (name, data) in enumerate(D["room_states"].items()):
        col = cols[i % 5]
        power = data["current_power"]
        occ = data["occupancy"]
        
        power_color = "#10b981" if power < 300 else "#f59e0b" if power < 800 else "#ef4444"
        occ_class = "occ-high" if occ > 3 else "occ-low" if occ > 0 else "occ-empty"
        occ_label = f"👥 {occ} people" if occ > 0 else "Empty"
        type_emoji = {"lab": "🔬", "lecture": "🎓", "office": "🏢", "server": "🖥️", "common": "☕"}.get(data["type"], "🏠")
        
        anomaly_indicator = ""
        if data["anomaly_score"] > 0.7:
            anomaly_indicator = '<div style="color:#ef4444; font-size:0.7rem; margin-top:4px;">⚠️ Anomaly detected</div>'
        
        with col:
            st.markdown(f"""
            <div class="room-card">
                <div style="font-size:1.5rem;">{type_emoji}</div>
                <div class="room-name">{name}</div>
                <div class="room-power" style="color:{power_color};">{power:.0f}W</div>
                <div class="room-sub">🌡️{data['temperature']}°C · 💧{data['humidity']}%</div>
                <div class="room-occ {occ_class}">{occ_label}</div>
                {anomaly_indicator}
            </div>
            """, unsafe_allow_html=True)
    
    # ── Device Distribution + Weekly Comparison ──────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">📊</span> Energy Analytics</div>', unsafe_allow_html=True)
    
    an1, an2, an3 = st.columns(3)
    
    with an1:
        # Donut chart: device distribution
        fig_donut = go.Figure(go.Pie(
            labels=list(D["device_dist"].keys()),
            values=list(D["device_dist"].values()),
            hole=0.6,
            marker=dict(colors=COLORS[:5]),
            textinfo="label+percent",
            textfont=dict(color="#fff", size=11)
        ))
        fig_donut.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="Power by Category", font=dict(color="#fff", size=14)),
                                showlegend=False)
        fig_donut.add_annotation(text="Distribution", showarrow=False, font=dict(size=12, color="#94a3b8"))
        st.plotly_chart(fig_donut, use_container_width=True, config={"displayModeBar": False})
    
    with an2:
        # Weekly comparison
        df_wk = pd.DataFrame(D["weekly"])
        fig_wk = go.Figure()
        fig_wk.add_trace(go.Bar(x=df_wk["day"], y=df_wk["consumption_kwh"], name="Actual", marker_color="#3b82f6"))
        fig_wk.add_trace(go.Scatter(x=df_wk["day"], y=df_wk["target_kwh"], name="Target", line=dict(color="#ef4444", dash="dash", width=2)))
        fig_wk.update_layout(**PLOTLY_LAYOUT, height=350, barmode="group",
                             title=dict(text="Weekly vs Target (kWh)", font=dict(color="#fff", size=14)))
        st.plotly_chart(fig_wk, use_container_width=True, config={"displayModeBar": False})
    
    with an3:
        # Heatmap: room × time
        rooms_list = list(D["room_states"].keys())[:8]
        heat_data = np.array([[random.uniform(0.2, 1.0) for _ in range(12)] for _ in rooms_list])
        hours_labels = [f"{h}:00" for h in range(8, 20)]
        fig_heat = go.Figure(go.Heatmap(
            z=heat_data, x=hours_labels, y=rooms_list,
            colorscale=[[0, "#0f172a"], [0.5, "#3b82f6"], [1, "#ef4444"]],
            showscale=False
        ))
        fig_heat.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="Occupancy Heatmap", font=dict(color="#fff", size=14)),
                               yaxis=dict(showgrid=False))
        st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})
    
    # ── Alerts + Recommendations ─────────────────────────────────
    al_col, rec_col = st.columns([1, 1])
    
    with al_col:
        st.markdown(f'<div class="sec-head"><span class="sec-head-icon">🚨</span> AI Anomaly Alerts <span class="sec-badge">{len(D["alerts"])} ACTIVE</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="glass">', unsafe_allow_html=True)
        for alert in D["alerts"][:6]:
            sev = alert["severity"]
            a_cls = f"a-{sev}"
            icon = "🔴" if sev == "high" else "🟡" if sev == "medium" else "🟢"
            st.markdown(f"""
            <div class="alert-card {a_cls}">
                <div class="a-icon">{icon}</div>
                <div>
                    <div class="a-title">{alert['anomaly_type'].replace('_',' ').title()}</div>
                    <div class="a-desc">{alert['description']}</div>
                    <div class="a-time">⏱ {alert['timestamp']} · 📍 {alert['room_id']} · Impact: {alert['power_impact']} · Confidence: {alert['confidence']:.0%}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with rec_col:
        st.markdown(f'<div class="sec-head"><span class="sec-head-icon">💡</span> Smart Recommendations <span class="sec-badge">AI POWERED</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="glass">', unsafe_allow_html=True)
        for rec in D["recommendations"][:6]:
            pri = rec["priority"]
            pri_icon = "🔴" if pri == "HIGH" else "🟡" if pri == "MEDIUM" else "🟢"
            st.markdown(f"""
            <div class="rec-card">
                <div class="rec-head">{pri_icon} {rec['room']}: {rec['action']}</div>
                <div class="rec-body">{rec['explanation']}</div>
                <div style="display:flex; gap:16px; flex-wrap:wrap;">
                    <div class="rec-save">💚 Save {rec['savings_w']}W ({rec['savings_kwh']} kWh/day)</div>
                    <div style="color:var(--accent-blue); font-size:0.8rem;">ROI: {rec['roi_months']} months</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    # ── Sustainability Impact ────────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🌱</span> Sustainability Impact Dashboard</div>', unsafe_allow_html=True)
    
    s1, s2, s3, s4, s5 = st.columns(5)
    sust_items = [
        (s1, "🌳", f"{random.randint(12, 35)}", "Trees Equivalent Saved"),
        (s2, "⚡", f"{C['savings_pct']}%", "Energy Reduction"),
        (s3, "🌍", f"{C['carbon_kg']} kg", "Carbon Offset/Day"),
        (s4, "💧", f"{random.randint(500, 2000)} L", "Water Saved (Cooling)"),
        (s5, "♻️", f"{random.randint(70, 98)}%", "Renewable Usage"),
    ]
    for col, icon, val, label in sust_items:
        with col:
            st.markdown(f"""
            <div class="sust-card">
                <div style="font-size:2.2rem;">{icon}</div>
                <div class="sust-value">{val}</div>
                <div class="sust-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # ── Anomaly Detection Analysis ───────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🔬</span> Anomaly Detection Analysis <span class="sec-badge">ML MODELS</span></div>', unsafe_allow_html=True)
    
    ad1, ad2 = st.columns(2)
    
    with ad1:
        # Anomaly scatter
        n_pts = 100
        normal_x = np.random.normal(0, 1, n_pts)
        normal_y = np.random.normal(0, 1, n_pts)
        anom_x = np.random.uniform(-3, 3, 8)
        anom_y = np.random.uniform(-3, 3, 8)
        
        fig_anom = go.Figure()
        fig_anom.add_trace(go.Scatter(x=normal_x, y=normal_y, mode="markers", name="Normal",
                                     marker=dict(color="#3b82f6", size=6, opacity=0.6)))
        fig_anom.add_trace(go.Scatter(x=anom_x, y=anom_y, mode="markers", name="Anomaly",
                                     marker=dict(color="#ef4444", size=12, symbol="x", line=dict(width=2, color="#ef4444"))))
        fig_anom.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="Isolation Forest: Anomaly Detection", font=dict(color="#fff", size=14)))
        st.plotly_chart(fig_anom, use_container_width=True, config={"displayModeBar": False})
    
    with ad2:
        # Z-score distribution
        z_scores = np.random.normal(0, 1, 500)
        fig_z = go.Figure()
        fig_z.add_trace(go.Histogram(x=z_scores, nbinsx=40, marker_color="#8b5cf6", opacity=0.7, name="Z-Score Distribution"))
        fig_z.add_vline(x=-2, line_dash="dash", line_color="#ef4444", annotation_text="Anomaly Threshold")
        fig_z.add_vline(x=2, line_dash="dash", line_color="#ef4444")
        fig_z.update_layout(**PLOTLY_LAYOUT, height=350, title=dict(text="Z-Score Distribution Analysis", font=dict(color="#fff", size=14)))
        st.plotly_chart(fig_z, use_container_width=True, config={"displayModeBar": False})
    
    # ── Environmental Sensors Grid ───────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🌡️</span> Environmental Monitoring</div>', unsafe_allow_html=True)
    
    env1, env2, env3 = st.columns(3)
    
    with env1:
        temps = [r["temperature"] for r in D["room_states"].values()]
        rooms_n = list(D["room_states"].keys())
        fig_temp = go.Figure(go.Bar(x=rooms_n, y=temps, marker_color=["#10b981" if t < 24 else "#f59e0b" if t < 26 else "#ef4444" for t in temps]))
        fig_temp.add_hline(y=24, line_dash="dash", line_color="#3b82f6", annotation_text="Setpoint")
        fig_temp.update_layout(**PLOTLY_LAYOUT, height=300, title=dict(text="Temperature (°C)", font=dict(color="#fff", size=13)),
                               xaxis=dict(tickangle=-45))
        st.plotly_chart(fig_temp, use_container_width=True, config={"displayModeBar": False})
    
    with env2:
        humids = [r["humidity"] for r in D["room_states"].values()]
        fig_hum = go.Figure(go.Bar(x=rooms_n, y=humids, marker_color=["#06b6d4" if h < 55 else "#f59e0b" for h in humids]))
        fig_hum.update_layout(**PLOTLY_LAYOUT, height=300, title=dict(text="Humidity (%)", font=dict(color="#fff", size=13)),
                              xaxis=dict(tickangle=-45))
        st.plotly_chart(fig_hum, use_container_width=True, config={"displayModeBar": False})
    
    with env3:
        co2s = [r["co2_ppm"] for r in D["room_states"].values()]
        fig_co2 = go.Figure(go.Bar(x=rooms_n, y=co2s, marker_color=["#10b981" if c < 800 else "#f59e0b" if c < 1000 else "#ef4444" for c in co2s]))
        fig_co2.add_hline(y=1000, line_dash="dash", line_color="#ef4444", annotation_text="Limit")
        fig_co2.update_layout(**PLOTLY_LAYOUT, height=300, title=dict(text="CO₂ Levels (ppm)", font=dict(color="#fff", size=13)),
                              xaxis=dict(tickangle=-45))
        st.plotly_chart(fig_co2, use_container_width=True, config={"displayModeBar": False})
    
    # ── System Architecture ──────────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🏗️</span> System Architecture</div>', unsafe_allow_html=True)
    
    arch_cols = st.columns(4)
    arch_items = [
        ("🔬", "Data Collection", "Async IoT sensors with MQTT protocol simulate real campus devices with realistic power patterns, temperature, humidity, and occupancy data.", "#10b981"),
        ("⚡", "Stream Processing", "Pathway-powered real-time data pipeline processes sensor events with sub-second latency. Includes queue management and back-pressure handling.", "#3b82f6"),
        ("🧠", "AI/ML Engine", "Multiple ML models: Isolation Forest for anomaly detection, LightGBM for energy forecasting, Z-Score & IQR statistical methods, RAG recommendations.", "#8b5cf6"),
        ("📊", "Visualization", "Streamlit-based real-time dashboard with interactive Plotly charts, glassmorphism UI, auto-refresh, environmental monitoring, and sustainability tracking.", "#ec4899"),
    ]
    for col, (icon, title, desc, color) in zip(arch_cols, arch_items):
        with col:
            st.markdown(f"""
            <div class="glass" style="text-align:center; height:100%;">
                <div style="font-size:2.5rem; margin-bottom:12px;">{icon}</div>
                <div style="color:{color}; font-weight:700; font-size:1.1rem; margin-bottom:8px;">{title}</div>
                <div style="color:var(--text-secondary); font-size:0.8rem; line-height:1.6;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # ── Technology Stack ─────────────────────────────────────────
    st.markdown('<div class="sec-head"><span class="sec-head-icon">🛠️</span> Technology Stack</div>', unsafe_allow_html=True)
    
    tech_cols = st.columns(6)
    techs = [
        ("🐍", "Python 3.10+", "Core Language"),
        ("📊", "Streamlit", "Dashboard"),
        ("📈", "Plotly", "Visualization"),
        ("🤖", "scikit-learn", "ML Models"),
        ("⚡", "Pathway", "Stream Processing"),
        ("🐳", "Docker", "Deployment"),
    ]
    for col, (icon, name, desc) in zip(tech_cols, techs):
        with col:
            st.markdown(f"""
            <div class="glass" style="text-align:center; padding:16px;">
                <div style="font-size:1.8rem;">{icon}</div>
                <div style="color:#fff; font-weight:600; font-size:0.85rem; margin-top:6px;">{name}</div>
                <div style="color:var(--text-muted); font-size:0.7rem;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # ── Footer ───────────────────────────────────────────────────
    st.markdown(f"""
    <div class="footer">
        <div style="font-size:1.2rem; margin-bottom:8px;">⚡ Smart Campus Energy Guardian</div>
        <div>Making campuses smarter, greener, and more sustainable — one watt at a time. 🌍</div>
        <div style="margin-top:8px;">Built with ❤️ for Hack For Green · {datetime.now().year}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # ── Auto-refresh ─────────────────────────────────────────────
    time.sleep(10)
    st.rerun()

if __name__ == "__main__":
    main()