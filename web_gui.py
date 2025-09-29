import streamlit as st
import os
import sys
import pandas as pd
from typing import Dict, Any

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.training.real_world_pipeline import RealWorldTrainingPipeline

def get_default_config() -> Dict[str, Any]:
    """Get default pipeline configuration"""
    return {
        'kmer_length': 6,
        'min_quality': 25,
        'min_kmer_frequency': 10,
        'output_dir': 'results',
        'epochs': 100,
        'batch_size': 64,
        'validation_split': 0.2
    }

def main():
    st.set_page_config(
        page_title="Deep Sea eDNA Pipeline",
        page_icon="🧬",
        layout="wide"
    )

    st.title("🌊 Deep Sea eDNA Pipeline")
    st.subheader("A comprehensive toolkit for marine eDNA analysis")

    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")
        config = get_default_config()
        
        st.subheader("Pipeline Parameters")
        config['kmer_length'] = st.slider("K-mer Length", 4, 12, 6)
        config['min_quality'] = st.slider("Minimum Quality Score", 0, 40, 25)
        config['min_kmer_frequency'] = st.slider("Minimum K-mer Frequency", 1, 50, 10)
        
        st.subheader("Training Parameters")
        config['epochs'] = st.number_input("Epochs", 1, 1000, 100)
        config['batch_size'] = st.number_input("Batch Size", 1, 256, 64)
        config['validation_split'] = st.slider("Validation Split", 0.1, 0.5, 0.2)
        
        if st.button("Save Configuration"):
            st.session_state.pipeline = RealWorldTrainingPipeline(config)
            st.success("Configuration saved!")

    # Main content area with tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "Process Data",
        "Analysis",
        "Results",
        "Sample Data"
    ])

    # Process Data Tab
    with tab1:
        st.header("Process Data")
        
        fastq_dir = st.text_input("FASTQ Directory", "sample_data")
        labels_file = st.text_input("Labels File", "sample_data/sample_labels.csv")
        
        if st.button("Process Data"):
            if not hasattr(st.session_state, 'pipeline'):
                st.error("Please save configuration first!")
            else:
                with st.spinner("Processing data..."):
                    try:
                        st.session_state.pipeline.process_files(fastq_dir)
                        st.success("Data processing completed!")
                    except Exception as e:
                        st.error(f"Error processing data: {str(e)}")

    # Analysis Tab
    with tab2:
        st.header("Analysis")
        
        analysis_type = st.selectbox(
            "Analysis Type",
            ["Taxonomic Classification", "Biodiversity Analysis", "Novel Species Detection"]
        )
        
        if st.button("Run Analysis"):
            if not hasattr(st.session_state, 'pipeline'):
                st.error("Please save configuration first!")
            else:
                with st.spinner("Running analysis..."):
                    try:
                        if analysis_type == "Taxonomic Classification":
                            results = st.session_state.pipeline.run_classification()
                        elif analysis_type == "Biodiversity Analysis":
                            results = st.session_state.pipeline.run_biodiversity_analysis()
                        else:
                            results = st.session_state.pipeline.run_novel_species_detection()
                            
                        st.session_state.results = results
                        st.success("Analysis completed!")
                    except Exception as e:
                        st.error(f"Error during analysis: {str(e)}")

    # Results Tab
    with tab3:
        st.header("Results")
        
        if hasattr(st.session_state, 'results'):
            # Display results based on type
            if isinstance(st.session_state.results, pd.DataFrame):
                st.dataframe(st.session_state.results)
            else:
                st.json(st.session_state.results)
            
            # Export options
            export_format = st.selectbox("Export Format", ["JSON", "CSV"])
            export_path = st.text_input("Export Path", "results/analysis_results")
            
            if st.button("Export Results"):
                try:
                    if export_format == "JSON":
                        st.session_state.pipeline.export_results(f"{export_path}.json")
                    else:
                        st.session_state.pipeline.export_results(f"{export_path}.csv")
                    st.success("Results exported successfully!")
                except Exception as e:
                    st.error(f"Error exporting results: {str(e)}")
        else:
            st.info("Run an analysis to see results here.")

    # Sample Data Tab
    with tab4:
        st.header("Sample Data")
        st.markdown("""
        The following sample data is available for testing:
        
        📁 **sample_data/**
        - `sample1.fastq` - Example FASTQ file with marine eDNA sequences
        - `sample_labels.csv` - Taxonomic labels for the samples
        
        To use the sample data:
        1. Enter `sample_data` as the FASTQ Directory
        2. Enter `sample_data/sample_labels.csv` as the Labels File
        3. Save the configuration
        4. Process the data
        5. Run your desired analysis
        """)
        
        if st.button("View Sample Labels"):
            try:
                labels_df = pd.read_csv("sample_data/sample_labels.csv")
                st.dataframe(labels_df)
            except Exception as e:
                st.error(f"Error loading sample labels: {str(e)}")

if __name__ == "__main__":
    main()