"""
Configuration Page for Deep-Sea eDNA Pipeline
"""

import streamlit as st
import yaml
import json
from pathlib import Path

def render_configuration_page():
    st.title("Pipeline Configuration")

    # Sidebar for configuration templates
    with st.sidebar:
        st.header("Templates")
        template = st.selectbox(
            "Load Template",
            ["Default", "High Sensitivity", "Fast Mode", "Custom"]
        )
        
        if template != "Custom":
            st.info(f"Loading {template} configuration...")

    # Main configuration tabs
    input_tab, processing_tab, analysis_tab, output_tab = st.tabs([
        "Input Settings", "Processing Parameters", "Analysis Options", "Output Configuration"
    ])

    with input_tab:
        st.subheader("Input Settings")
        
        # File Input Configuration
        st.markdown("### File Settings")
        file_format = st.selectbox(
            "Input Format",
            ["FASTQ", "FASTA", "FASTQ.GZ", "FASTA.GZ"]
        )
        
        quality_encoding = st.selectbox(
            "Quality Score Encoding",
            ["Phred+33", "Phred+64"]
        )
        
        st.markdown("### Batch Processing")
        batch_size = st.number_input(
            "Batch Size",
            min_value=1000,
            max_value=1000000,
            value=50000,
            step=1000
        )
        
        parallel_files = st.number_input(
            "Parallel File Processing",
            min_value=1,
            max_value=32,
            value=4
        )

    with processing_tab:
        st.subheader("Processing Parameters")
        
        # Quality Control
        st.markdown("### Quality Control")
        min_quality = st.slider(
            "Minimum Quality Score",
            0, 40, 20
        )
        
        min_length = st.number_input(
            "Minimum Read Length",
            min_value=50,
            max_value=1000,
            value=100
        )
        
        # Filtering Options
        st.markdown("### Filtering")
        col1, col2 = st.columns(2)
        
        with col1:
            filter_duplicates = st.checkbox(
                "Remove Duplicates",
                value=True
            )
            trim_adapters = st.checkbox(
                "Trim Adapters",
                value=True
            )
        
        with col2:
            filter_complexity = st.checkbox(
                "Filter Low Complexity",
                value=True
            )
            remove_chimeras = st.checkbox(
                "Remove Chimeras",
                value=True
            )

    with analysis_tab:
        st.subheader("Analysis Options")
        
        # Taxonomy Settings
        st.markdown("### Taxonomy Classification")
        taxonomy_method = st.selectbox(
            "Classification Method",
            ["BLAST", "Kraken2", "QIIME2", "Custom"]
        )
        
        confidence_threshold = st.slider(
            "Classification Confidence Threshold",
            0.0, 1.0, 0.8
        )
        
        # Diversity Analysis
        st.markdown("### Diversity Analysis")
        diversity_metrics = st.multiselect(
            "Diversity Metrics",
            ["Shannon Index", "Simpson Index", "Chao1", "ACE"],
            default=["Shannon Index", "Simpson Index"]
        )
        
        # Advanced Options
        st.markdown("### Advanced Options")
        advanced_expander = st.expander("Advanced Settings")
        with advanced_expander:
            st.number_input(
                "Thread Count",
                min_value=1,
                max_value=64,
                value=4
            )
            st.number_input(
                "Memory Limit (GB)",
                min_value=1,
                max_value=512,
                value=16
            )

    with output_tab:
        st.subheader("Output Configuration")
        
        # Output Formats
        st.markdown("### Output Formats")
        output_formats = st.multiselect(
            "Select Output Formats",
            ["FASTA", "FASTQ", "CSV", "JSON", "PDF Report"],
            default=["FASTA", "CSV", "PDF Report"]
        )
        
        # Report Configuration
        st.markdown("### Report Settings")
        report_sections = st.multiselect(
            "Report Sections",
            ["Quality Metrics", "Taxonomy Distribution", "Diversity Analysis", 
             "Sample Composition", "Methods Description"],
            default=["Quality Metrics", "Taxonomy Distribution", "Diversity Analysis"]
        )
        
        # Export Settings
        st.markdown("### Export Settings")
        compression = st.selectbox(
            "Compression Method",
            ["None", "GZIP", "BZIP2", "LZMA"]
        )

    # Save Configuration
    st.subheader("Save Configuration")
    config_name = st.text_input("Configuration Name", "my_config")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Save Configuration"):
            config = {
                "input": {
                    "format": file_format,
                    "quality_encoding": quality_encoding,
                    "batch_size": batch_size,
                    "parallel_files": parallel_files
                },
                "processing": {
                    "quality_control": {
                        "min_quality": min_quality,
                        "min_length": min_length
                    },
                    "filtering": {
                        "remove_duplicates": filter_duplicates,
                        "trim_adapters": trim_adapters,
                        "filter_complexity": filter_complexity,
                        "remove_chimeras": remove_chimeras
                    }
                },
                "analysis": {
                    "taxonomy": {
                        "method": taxonomy_method,
                        "confidence_threshold": confidence_threshold
                    },
                    "diversity": {
                        "metrics": diversity_metrics
                    }
                },
                "output": {
                    "formats": output_formats,
                    "report_sections": report_sections,
                    "compression": compression
                }
            }
            
            # Save to file
            config_path = Path("config") / f"{config_name}.yml"
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False)
            
            st.success(f"Configuration saved to {config_path}")
    
    with col2:
        if st.button("Reset to Defaults"):
            st.rerun()

if __name__ == "__main__":
    render_configuration_page()