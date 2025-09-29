"""
Analysis page for running eDNA pipeline analyses
"""

import streamlit as st
from streamlit_app.dataset_configs import PRESET_DATASETS

st.title("Run Analysis")

# Analysis configuration
with st.expander("Analysis Configuration", expanded=True):
    # Mode selection
    mode = st.selectbox(
        "Analysis Mode",
        ["Quick", "Standard", "Deep"],
        help="Quick: Basic analysis, Standard: Comprehensive analysis, Deep: Advanced analysis with additional features"
    )
    
    # Dataset selection
    dataset = st.selectbox(
        "Dataset Type",
        list(PRESET_DATASETS.keys()),
        help="Select a predefined dataset configuration"
    )
    
    # Show dataset details
    if dataset:
        st.info(PRESET_DATASETS[dataset]["description"])
    
    # File upload
    uploaded_files = st.file_uploader(
        "Upload FASTQ/FASTA Files",
        type=["fastq", "fq", "fasta", "gz"],
        accept_multiple_files=True
    )
    
    # Configuration
    config_tab1, config_tab2 = st.tabs(["Upload Config", "Edit Config"])
    with config_tab1:
        config_file = st.file_uploader("Upload Configuration File", type=["yaml", "json"])
    
    with config_tab2:
        if dataset in PRESET_DATASETS:
            config = PRESET_DATASETS[dataset]["config"]
            edited_config = st.data_editor(config)

# Run pipeline
col1, col2 = st.columns(2)
with col1:
    if st.button("Run Pipeline", type="primary"):
        if uploaded_files:
            st.session_state.current_analysis = {
                "mode": mode,
                "dataset": dataset,
                "files": [f.name for f in uploaded_files],
                "status": "running"
            }
            st.success("Analysis started!")
        else:
            st.error("Please upload input files")

with col2:
    if st.button("Monitor Logs"):
        st.info("Log monitoring started...")

# Progress tracking
if st.session_state.get('current_analysis') and st.session_state.current_analysis["status"] == "running":
    progress = st.progress(0)
    status = st.empty()
    
    # Simulate progress (replace with actual monitoring)
    for i in range(100):
        progress.progress(i + 1)
        status.text(f"Processing... {i+1}%")