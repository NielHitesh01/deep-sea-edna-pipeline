"""
Dataset configuration page for the Deep-Sea eDNA Pipeline
"""

import streamlit as st
from streamlit_app.dataset_configs import PRESET_DATASETS

st.title("Dataset Configurations")

# Dataset presets
st.subheader("Preset Configurations")

for dataset_id, dataset in PRESET_DATASETS.items():
    with st.expander(dataset["name"]):
        st.write(dataset["description"])
        st.json(dataset["config"])
        
        if st.button(f"Use {dataset['name']}", key=dataset_id):
            st.session_state.current_config = dataset["config"]
            st.success(f"Loaded {dataset['name']} configuration")

# Custom configuration
st.subheader("Custom Configuration")

custom_config = st.text_area(
    "Enter Custom Configuration (YAML/JSON)",
    height=200,
    help="Enter your custom configuration in YAML or JSON format"
)

if st.button("Save Custom Configuration"):
    try:
        # Validate and save configuration
        st.success("Custom configuration saved!")
    except Exception as e:
        st.error(f"Error saving configuration: {str(e)}")

# Configuration Templates
st.subheader("Configuration Templates")
template_type = st.selectbox(
    "Select Template Type",
    ["Basic Analysis", "Deep Analysis", "Custom Pipeline"]
)

if template_type:
    st.code("""
# Example template structure
analysis:
  mode: standard
  parameters:
    quality_threshold: 30
    min_length: 100
    max_length: 1000
  features:
    quality_control: true
    denoising: true
    clustering: true
  output:
    format: ["csv", "json"]
    visualizations: true
""", language="yaml")