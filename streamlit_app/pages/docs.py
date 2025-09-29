"""
Documentation page for the Deep-Sea eDNA Pipeline
"""

import streamlit as st

st.title("Documentation")

# Documentation sections
doc_type = st.selectbox(
    "Select Documentation",
    ["Quick Start", "User Guide", "API Reference", "FAQs"]
)

if doc_type == "Quick Start":
    st.markdown("""
    ## Quick Start Guide
    
    1. **Upload Data**
       - Prepare your FASTQ/FASTA files
       - Select a preset dataset configuration
       - Configure analysis parameters
    
    2. **Run Analysis**
       - Choose analysis mode
       - Start the pipeline
       - Monitor progress
    
    3. **View Results**
       - Examine classification results
       - Analyze quality metrics
       - Export reports
    """)

elif doc_type == "User Guide":
    st.markdown("""
    ## User Guide
    
    ### Data Preparation
    - Supported file formats: FASTQ, FASTA (compressed or uncompressed)
    - Quality requirements
    - File naming conventions
    
    ### Configuration
    - Analysis modes
    - Parameter settings
    - Custom configurations
    
    ### Running Analysis
    - Pipeline stages
    - Progress monitoring
    - Error handling
    
    ### Results Interpretation
    - Understanding metrics
    - Visualization options
    - Export formats
    """)

elif doc_type == "API Reference":
    st.code("""
# Example API Usage
from deep_sea_edna import Pipeline

# Initialize pipeline
pipeline = Pipeline(
    mode="standard",
    config="config.yaml"
)

# Run analysis
results = pipeline.analyze(
    input_files=["sample.fastq"],
    output_dir="results/"
)
""")

elif doc_type == "FAQs":
    with st.expander("What file formats are supported?"):
        st.write("The pipeline supports FASTQ, FASTA, and gzipped versions of these formats.")
    
    with st.expander("How long does analysis take?"):
        st.write("Analysis time depends on the dataset size and analysis mode chosen.")
    
    with st.expander("Can I use custom configurations?"):
        st.write("Yes, you can upload custom YAML/JSON configurations or create them in the interface.")
    
    with st.expander("What are the system requirements?"):
        st.write("""
        - Python 3.8+
        - 8GB RAM minimum (16GB recommended)
        - GPU optional but recommended for large datasets
        - 10GB free disk space
        """)
    
    with st.expander("How accurate are the results?"):
        st.write("The pipeline achieves 95%+ accuracy on benchmark datasets with proper configuration.")

# Additional Resources
st.subheader("Additional Resources")

col1, col2 = st.columns(2)
with col1:
    st.markdown("""
    ### Tutorials
    - [Basic Analysis Tutorial](https://example.com)
    - [Advanced Configuration Guide](https://example.com)
    - [Custom Pipeline Development](https://example.com)
    """)

with col2:
    st.markdown("""
    ### Reference Materials
    - [Pipeline Architecture](https://example.com)
    - [Configuration Reference](https://example.com)
    - [API Documentation](https://example.com)
    """)