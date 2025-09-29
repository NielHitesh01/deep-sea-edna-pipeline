"""
Dashboard page for the Deep-Sea eDNA Pipeline
"""

import streamlit as st
import time
from streamlit_app.utils import get_pipeline_version
from streamlit_app.demo_data import DemoDataManager
import plotly.express as px
import plotly.graph_objects as go

st.title("Pipeline Dashboard")

# Initialize demo data manager and refresh state
demo = DemoDataManager()

# Auto-refresh mechanism
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = time.time()

# Refresh every 2 seconds
current_time = time.time()
if current_time - st.session_state.last_refresh > 2:
    st.session_state.last_refresh = current_time
    st.rerun()

# Add custom CSS for better styling
st.markdown("""
    <style>
    .metric-card {
        background-color: rgba(255, 255, 255, 0.05);
        padding: 1.5rem;
        border-radius: 0.5rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .metric-row {
        margin: 1rem 0;
    }
    .system-resources {
        background-color: rgba(255, 255, 255, 0.02);
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin: 1.5rem 0;
    }
    .section-header {
        font-size: 1.5rem;
        font-weight: 600;
        margin-bottom: 1rem;
        color: #ffffff;
    }
    </style>
""", unsafe_allow_html=True)

# Main metrics container
st.markdown('<div class="metric-row">', unsafe_allow_html=True)
perf_metrics = demo.get_performance_metrics()

# Performance metrics in a row
cols = st.columns([1, 1, 1])
metric_data = [
    ("Processing Rate", f"{perf_metrics['Processing_Rate']:.1f} seq/s", "↗"),
    ("Active Jobs", f"{perf_metrics['Active_Jobs']}", "→"),
    ("Queue Length", f"{perf_metrics['Queue_Length']}", "↘")
]

for col, (label, value, delta) in zip(cols, metric_data):
    with col:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric(label, value, delta)
        st.markdown('</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# System Resources with better organization
st.markdown('<div class="system-resources">', unsafe_allow_html=True)
st.markdown('<div class="section-header">System Resources</div>', unsafe_allow_html=True)

sys_metrics = {
    "CPU Usage": perf_metrics['CPU_Usage'],
    "Memory Usage": perf_metrics['Memory_Usage'],
    "GPU Usage": perf_metrics['GPU_Usage']
}

# Create three separate figures for the metrics with consistent styling
cols = st.columns(3)
colors = {"CPU Usage": "#00B4D8", "Memory Usage": "#0077B6", "GPU Usage": "#023E8A"}

for (metric, value), col in zip(sys_metrics.items(), cols):
    with col:
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=value,
            title={
                'text': metric,
                'font': {'size': 20, 'color': '#ffffff'}
            },
            number={'font': {'color': '#ffffff', 'size': 24}},
            domain={'x': [0, 1], 'y': [0, 1]},
            gauge={
                'axis': {
                    'range': [0, 100],
                    'tickwidth': 1,
                    'tickcolor': "#ffffff",
                    'tickfont': {'color': '#ffffff'}
                },
                'bar': {'color': colors[metric]},
                'bgcolor': 'rgba(255, 255, 255, 0.1)',
                'borderwidth': 2,
                'bordercolor': "rgba(255, 255, 255, 0.2)",
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        fig.update_layout(
            height=180,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=10, r=10, t=40, b=10),
            font={'color': '#ffffff'}
        )
        st.plotly_chart(fig, use_container_width=True)

st.markdown('</div>', unsafe_allow_html=True)

# Recent analyses
st.subheader("Recent Analyses")
recent_analyses = demo.get_recent_analyses()
st.dataframe(
    recent_analyses,
    column_config={
        "Analysis_ID": "ID",
        "Success_Rate": st.column_config.ProgressColumn(
            "Success Rate",
            format="%.1f%%",
            min_value=0,
            max_value=1
        ),
    },
    hide_index=True,
)

# Quality metrics over time
st.subheader("Quality Distribution")
quality_dist = demo.get_quality_distribution()
fig = px.line(
    quality_dist, 
    x="Position", 
    y="Quality",
    title="Quality Scores Across Read Positions"
)
fig.update_layout(
    xaxis_title="Position in Read",
    yaxis_title="Quality Score",
    height=400
)
st.plotly_chart(fig, use_container_width=True)

# Taxonomy distribution
st.subheader("Taxonomic Distribution")
taxonomy_data = demo.get_taxonomy_distribution()
fig = px.pie(
    taxonomy_data,
    values="Count",
    names="Taxon",
    title="Distribution of Major Taxonomic Groups"
)
fig.update_traces(textposition='inside', textinfo='percent+label')
st.plotly_chart(fig, use_container_width=True)

# Sample metadata
st.subheader("Latest Sample Information")
metadata = demo.get_sample_metadata()
col1, col2 = st.columns(2)

with col1:
    st.markdown("**Collection Details**")
    st.write(f"**Location:** {metadata['Location']}")
    st.write(f"**Depth:** {metadata['Depth']} meters")
    st.write(f"**Collection Date:** {metadata['Collection_Date']}")
    st.write(f"**Method:** {metadata['Collection_Method']}")

with col2:
    st.markdown("**Environmental Parameters**")
    st.write(f"**Temperature:** {metadata['Temperature']}°C")
    st.write(f"**Pressure:** {metadata['Pressure']} atm")
    st.write(f"**pH:** {metadata['pH']}")
    st.write(f"**Salinity:** {metadata['Salinity']} PSU")