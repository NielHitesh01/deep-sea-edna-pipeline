"""
Main Streamlit application for the Deep-Sea eDNA Pipeline
"""

import os
import sys
import streamlit as st
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from streamlit_app.utils import get_pipeline_version

# Page config
st.set_page_config(
    page_title="Deep-Sea eDNA Pipeline",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = True

# Apply theme
if st.session_state.dark_mode:
    st.markdown("""
        <style>
        .stApp {
            background-color: #0E1117;
            color: #FAFAFA;
        }
        .stHorizontalBlock {
            background-color: #262730;
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
        }
        .stHorizontalBlock div[data-testid="stHorizontalBlock"] {
            gap: 0 !important;
        }
        .nav-link {
            text-align: center;
            padding: 0.5rem 1rem;
            text-decoration: none;
            border-radius: 0.25rem;
            transition: background-color 0.3s;
        }
        .nav-link:hover {
            background-color: rgba(255, 255, 255, 0.1);
        }
        .nav-link.active {
            background-color: rgba(255, 255, 255, 0.2);
        }
        </style>
    """, unsafe_allow_html=True)

# Header with horizontal navigation
st.title("🧬 Deep-Sea eDNA Pipeline")

# Dark mode toggle in a small container
with st.container():
    cols = st.columns([6, 1])
    with cols[1]:
        st.session_state.dark_mode = st.toggle("Dark Mode", st.session_state.dark_mode)

# Main navigation
nav_items = {
    "dashboard": "Dashboard 🏠",
    "analysis": "Run Analysis ▶️",
    "config": "Dataset Config ⚙️",
    "results": "Results 📊",
    "docs": "Documentation 📚",
    "system": "System Info ℹ️"
}

# Create horizontal navigation
cols = st.columns(len(nav_items))
for i, (page, label) in enumerate(nav_items.items()):
    with cols[i]:
        if st.button(label, key=f"nav_{page}", use_container_width=True):
            st.switch_page(f"pages/{page}.py")

st.markdown("---")

# Show welcome message on main page
st.header("Welcome to Deep-Sea eDNA Analysis Pipeline")

# Quick overview
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Pipeline Version", get_pipeline_version())
with col2:
    st.metric("Available Datasets", "15")
with col3:
    st.metric("GPU Acceleration", "Enabled")

# Getting Started Section
st.subheader("🚀 Getting Started")
st.markdown("""
1. Upload your eDNA sequence data (FASTQ/FASTA format)
2. Choose a dataset configuration or customize your own
3. Run the analysis with desired parameters
4. View comprehensive results and visualizations
""")

# Featured Capabilities
st.subheader("✨ Featured Capabilities")
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    - 🧬 Advanced DNA Sequence Analysis
    - 🤖 Machine Learning Classification
    - 📊 Interactive Visualizations
    - 🔍 Novel Species Discovery
    """)

with col2:
    st.markdown("""
    - ⚡ Real-time Processing
    - 🎯 High Accuracy Results
    - 📈 Comprehensive Reports
    - ☁️ Cloud Integration
    """)

# Footer
st.markdown("---")
st.markdown(
    "Deep-Sea eDNA Pipeline | "
    f"Version {get_pipeline_version()} | "
    "[GitHub](https://github.com/yourusername/deep-sea-edna-pipeline)"
)