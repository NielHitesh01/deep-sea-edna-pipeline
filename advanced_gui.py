#!/usr/bin/env python3

"""
Advanced Deep Sea eDNA Pipeline - Web GUI
A sophisticated web interface for deep-sea eDNA analysis with micro-level controls
"""

import os
import sys
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List
import numpy as np
from datetime import datetime

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.training.real_world_pipeline import RealWorldTrainingPipeline

class AdvancedPipelineGUI:
    def __init__(self):
        self.pipeline = None
        self.config = self.get_default_config()
        
    def get_default_config(self) -> Dict[str, Any]:
        return {
            'kmer_length': 6,
            'min_quality': 25,
            'min_kmer_frequency': 10,
            'output_dir': 'results',
            'epochs': 100,
            'batch_size': 64,
            'validation_split': 0.2,
            'advanced_options': {
                'use_gpu': False,
                'random_seed': 42,
                'early_stopping': True,
                'patience': 10,
                'learning_rate': 0.001,
            }
        }

    def run_app(self):
        st.set_page_config(
            page_title="Advanced Deep Sea eDNA Analysis",
            page_icon="🧬",
            layout="wide",
            initial_sidebar_state="expanded"
        )

        # Sidebar navigation
        st.sidebar.title("🧬 Pipeline Navigation")
        page = st.sidebar.selectbox(
            "Select Stage",
            ["Dashboard", "Configuration", "Data Processing", "Analysis", "Results", "Advanced Tools"]
        )

        # Display selected page
        if page == "Dashboard":
            self.show_dashboard()
        elif page == "Configuration":
            self.show_configuration()
        elif page == "Data Processing":
            self.show_data_processing()
        elif page == "Analysis":
            self.show_analysis()
        elif page == "Results":
            self.show_results()
        elif page == "Advanced Tools":
            self.show_advanced_tools()

    def show_dashboard(self):
        st.title("🧬 Deep Sea eDNA Analysis Dashboard")
        
        # Project Overview
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Samples Processed", "0", "↑ Ready")
        with col2:
            st.metric("Pipeline Status", "Ready", "Active")
        with col3:
            st.metric("Analysis Progress", "0%", "Waiting")

        # Quick Actions
        st.subheader("⚡ Quick Actions")
        quick_actions = st.columns(4)
        with quick_actions[0]:
            if st.button("New Analysis"):
                st.session_state.page = "Configuration"
        with quick_actions[1]:
            if st.button("Load Data"):
                st.session_state.page = "Data Processing"
        with quick_actions[2]:
            if st.button("View Results"):
                st.session_state.page = "Results"
        with quick_actions[3]:
            if st.button("Advanced Tools"):
                st.session_state.page = "Advanced Tools"

        # Recent Activities
        st.subheader("📊 Recent Activities")
        if 'activities' not in st.session_state:
            st.session_state.activities = []
        
        # Display activities in a DataFrame
        if st.session_state.activities:
            df = pd.DataFrame(st.session_state.activities)
            st.dataframe(df)
        else:
            st.info("No recent activities to display")

        # System Status
        st.subheader("💻 System Status")
        sys_col1, sys_col2 = st.columns(2)
        with sys_col1:
            st.write("Pipeline Version: 1.0.0")
            st.write("Python Version:", sys.version.split()[0])
        with sys_col2:
            st.write("GPU Available:", "No")
            st.write("Memory Usage: Loading...")

    def show_configuration(self):
        st.title("⚙️ Pipeline Configuration")
        
        # Basic Configuration
        st.subheader("Basic Parameters")
        basic_col1, basic_col2 = st.columns(2)
        with basic_col1:
            self.config['kmer_length'] = st.slider("K-mer Length", 4, 12, self.config['kmer_length'])
            self.config['min_quality'] = st.slider("Minimum Quality Score", 0, 40, self.config['min_quality'])
        with basic_col2:
            self.config['min_kmer_frequency'] = st.slider("Minimum K-mer Frequency", 1, 50, self.config['min_kmer_frequency'])
            self.config['validation_split'] = st.slider("Validation Split", 0.1, 0.4, self.config['validation_split'])

        # Training Configuration
        st.subheader("Training Parameters")
        train_col1, train_col2 = st.columns(2)
        with train_col1:
            self.config['epochs'] = st.number_input("Epochs", 1, 1000, self.config['epochs'])
            self.config['batch_size'] = st.number_input("Batch Size", 1, 256, self.config['batch_size'])
        with train_col2:
            self.config['advanced_options']['learning_rate'] = st.number_input(
                "Learning Rate", 0.0001, 0.1, self.config['advanced_options']['learning_rate'], format="%.4f"
            )
            self.config['advanced_options']['patience'] = st.number_input(
                "Early Stopping Patience", 1, 50, self.config['advanced_options']['patience']
            )

        # Advanced Options
        st.subheader("Advanced Options")
        adv_col1, adv_col2 = st.columns(2)
        with adv_col1:
            self.config['advanced_options']['use_gpu'] = st.checkbox(
                "Use GPU (if available)", self.config['advanced_options']['use_gpu']
            )
            self.config['advanced_options']['early_stopping'] = st.checkbox(
                "Enable Early Stopping", self.config['advanced_options']['early_stopping']
            )
        with adv_col2:
            self.config['advanced_options']['random_seed'] = st.number_input(
                "Random Seed", 1, 1000, self.config['advanced_options']['random_seed']
            )

        # Save Configuration
        if st.button("Save Configuration"):
            st.success("Configuration saved successfully!")
            self.pipeline = RealWorldTrainingPipeline(self.config)
            
            # Log activity
            activity = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'action': 'Configuration Updated',
                'details': 'Pipeline configuration saved'
            }
            if 'activities' not in st.session_state:
                st.session_state.activities = []
            st.session_state.activities.append(activity)

    def show_data_processing(self):
        st.title("🔄 Data Processing")
        
        # File Upload Section
        st.subheader("Input Files")
        
        # FASTQ Files
        st.write("Upload FASTQ Files:")
        fastq_files = st.file_uploader("Choose FASTQ files", type=['fastq'], accept_multiple_files=True)
        
        # Labels File
        st.write("Upload Labels File:")
        labels_file = st.file_uploader("Choose labels file", type=['csv'])
        
        # Quality Control Options
        st.subheader("Quality Control")
        qc_col1, qc_col2 = st.columns(2)
        with qc_col1:
            quality_threshold = st.slider("Quality Score Threshold", 0, 40, 20)
            min_length = st.number_input("Minimum Read Length", 50, 1000, 100)
        with qc_col2:
            max_n_content = st.slider("Maximum N Content (%)", 0, 100, 10)
            trim_adapters = st.checkbox("Trim Adapters", True)

        # Processing Options
        st.subheader("Processing Options")
        proc_col1, proc_col2 = st.columns(2)
        with proc_col1:
            threads = st.number_input("Processing Threads", 1, 16, 4)
            batch_processing = st.checkbox("Enable Batch Processing", True)
        with proc_col2:
            compression = st.selectbox("Output Compression", ["None", "gzip", "bzip2"])
            save_intermediates = st.checkbox("Save Intermediate Files", False)

        # Process Button
        if st.button("Start Processing"):
            if fastq_files and labels_file:
                # Show progress
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Simulate processing
                for i in range(100):
                    progress_bar.progress(i + 1)
                    status_text.text(f"Processing: {i+1}%")
                
                st.success("Data processing completed!")
                
                # Log activity
                activity = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'action': 'Data Processing',
                    'details': f'Processed {len(fastq_files)} files'
                }
                st.session_state.activities.append(activity)
            else:
                st.error("Please upload both FASTQ files and labels file")

    def show_analysis(self):
        st.title("🔬 Analysis Tools")
        
        # Analysis Type Selection
        analysis_type = st.selectbox(
            "Select Analysis Type",
            ["Taxonomic Classification", "Biodiversity Analysis", "Novel Species Detection", "Custom Analysis"]
        )
        
        # Parameters based on analysis type
        if analysis_type == "Taxonomic Classification":
            st.subheader("Taxonomic Classification Parameters")
            tax_col1, tax_col2 = st.columns(2)
            with tax_col1:
                confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.8)
                taxonomy_level = st.selectbox(
                    "Taxonomy Level",
                    ["Species", "Genus", "Family", "Order", "Class", "Phylum"]
                )
            with tax_col2:
                min_reads = st.number_input("Minimum Reads", 1, 1000, 10)
                exclude_unknown = st.checkbox("Exclude Unknown Taxa", True)
                
        elif analysis_type == "Biodiversity Analysis":
            st.subheader("Biodiversity Analysis Parameters")
            bio_col1, bio_col2 = st.columns(2)
            with bio_col1:
                diversity_metrics = st.multiselect(
                    "Select Diversity Metrics",
                    ["Shannon Index", "Simpson Index", "Chao1", "ACE"],
                    ["Shannon Index"]
                )
                rarefaction = st.checkbox("Perform Rarefaction", True)
            with bio_col2:
                sample_depth = st.number_input("Rarefaction Depth", 1000, 100000, 5000)
                permutations = st.number_input("Number of Permutations", 100, 1000, 500)
                
        elif analysis_type == "Novel Species Detection":
            st.subheader("Novel Species Detection Parameters")
            novel_col1, novel_col2 = st.columns(2)
            with novel_col1:
                similarity_threshold = st.slider("Similarity Threshold", 0.8, 1.0, 0.97)
                min_cluster_size = st.number_input("Minimum Cluster Size", 2, 100, 5)
            with novel_col2:
                reference_db = st.selectbox("Reference Database", ["SILVA", "NCBI", "PR2", "Custom"])
                clustering_method = st.selectbox("Clustering Method", ["UPARSE", "VSEARCH", "CD-HIT"])

        # Advanced Analysis Options
        st.subheader("Advanced Options")
        adv_col1, adv_col2 = st.columns(2)
        with adv_col1:
            threads = st.number_input("Analysis Threads", 1, 16, 4)
            save_intermediates = st.checkbox("Save Intermediate Results", False)
        with adv_col2:
            output_format = st.multiselect(
                "Output Formats",
                ["CSV", "JSON", "BIOM", "FASTA"],
                ["CSV", "JSON"]
            )
            
        # Run Analysis Button
        if st.button("Run Analysis"):
            # Show progress
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # Simulate analysis
            for i in range(100):
                progress_bar.progress(i + 1)
                status_text.text(f"Analyzing: {i+1}%")
            
            st.success("Analysis completed successfully!")
            
            # Log activity
            activity = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'action': 'Analysis',
                'details': f'Completed {analysis_type}'
            }
            st.session_state.activities.append(activity)

    def show_results(self):
        st.title("📊 Results and Visualization")
        
        # Results Overview
        st.subheader("Analysis Overview")
        
        # Sample metrics
        metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
        with metrics_col1:
            st.metric("Total Samples", "10", "↑ 2")
        with metrics_col2:
            st.metric("Species Detected", "45", "↑ 5")
        with metrics_col3:
            st.metric("Average Quality Score", "32.5", "↓ 0.3")

        # Interactive Plots
        st.subheader("Interactive Visualizations")
        
        # Example data for plots
        plot_type = st.selectbox(
            "Select Visualization",
            ["Taxonomy Distribution", "Quality Scores", "Rarefaction Curves", "PCoA Plot"]
        )
        
        # Generate example plots
        if plot_type == "Taxonomy Distribution":
            # Example taxonomy data
            taxa_data = {
                'Taxon': ['Bacteria A', 'Bacteria B', 'Bacteria C', 'Bacteria D'],
                'Abundance': [45, 30, 15, 10]
            }
            fig = px.pie(taxa_data, values='Abundance', names='Taxon', title='Taxonomic Distribution')
            st.plotly_chart(fig, use_container_width=True)
            
        elif plot_type == "Quality Scores":
            # Example quality score data
            quality_data = np.random.normal(32, 5, 1000)
            fig = px.histogram(quality_data, title='Read Quality Distribution')
            st.plotly_chart(fig, use_container_width=True)
            
        elif plot_type == "Rarefaction Curves":
            # Example rarefaction data
            x = np.linspace(0, 10000, 100)
            y = [np.log(i) * 10 for i in x]
            fig = px.line(x=x, y=y, title='Rarefaction Curve')
            fig.update_layout(xaxis_title="Number of Reads", yaxis_title="Species Richness")
            st.plotly_chart(fig, use_container_width=True)
            
        elif plot_type == "PCoA Plot":
            # Example PCoA data
            np.random.seed(42)
            n_samples = 50
            x = np.random.normal(0, 1, n_samples)
            y = np.random.normal(0, 1, n_samples)
            groups = ['Group A'] * 25 + ['Group B'] * 25
            
            fig = px.scatter(
                x=x, y=y,
                color=groups,
                title='PCoA Plot',
                labels={'x': 'PC1', 'y': 'PC2'}
            )
            st.plotly_chart(fig, use_container_width=True)

        # Export Options
        st.subheader("Export Results")
        export_col1, export_col2 = st.columns(2)
        with export_col1:
            export_format = st.selectbox(
                "Export Format",
                ["CSV", "Excel", "JSON", "PDF Report"]
            )
        with export_col2:
            if st.button("Export Results"):
                st.success(f"Results exported successfully in {export_format} format!")
                
                # Log activity
                activity = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'action': 'Results Export',
                    'details': f'Exported in {export_format} format'
                }
                st.session_state.activities.append(activity)

    def show_advanced_tools(self):
        st.title("🛠️ Advanced Tools")
        
        tool_type = st.selectbox(
            "Select Tool",
            ["Custom Pipeline Builder", "Database Management", "Batch Processing", "Performance Optimization"]
        )
        
        if tool_type == "Custom Pipeline Builder":
            st.subheader("Custom Pipeline Builder")
            
            # Pipeline Steps
            st.write("Select and configure pipeline steps:")
            steps = []
            
            if st.checkbox("Quality Control"):
                steps.append({
                    'name': 'Quality Control',
                    'threshold': st.slider("Quality Threshold", 0, 40, 20),
                    'min_length': st.number_input("Minimum Length", 50, 1000, 100)
                })
                
            if st.checkbox("Taxonomic Classification"):
                steps.append({
                    'name': 'Taxonomic Classification',
                    'confidence': st.slider("Confidence Threshold", 0.0, 1.0, 0.8),
                    'database': st.selectbox("Reference Database", ["SILVA", "NCBI", "PR2"])
                })
                
            if st.checkbox("Biodiversity Analysis"):
                steps.append({
                    'name': 'Biodiversity Analysis',
                    'metrics': st.multiselect(
                        "Metrics",
                        ["Shannon", "Simpson", "Chao1"],
                        ["Shannon"]
                    )
                })
            
            if steps and st.button("Save Custom Pipeline"):
                st.success("Custom pipeline saved successfully!")
                
        elif tool_type == "Database Management":
            st.subheader("Database Management")
            
            db_action = st.radio(
                "Select Action",
                ["Update Reference Database", "Import Custom Database", "Export Database", "Validate Database"]
            )
            
            if db_action == "Update Reference Database":
                st.write("Update reference database from online sources")
                if st.button("Check for Updates"):
                    st.info("Checking for database updates...")
                    
            elif db_action == "Import Custom Database":
                st.file_uploader("Upload Custom Database", type=['fasta', 'gb'])
                
            elif db_action == "Export Database":
                st.selectbox("Export Format", ["FASTA", "GenBank", "JSON"])
                if st.button("Export"):
                    st.success("Database exported successfully!")
                    
            elif db_action == "Validate Database":
                if st.button("Validate Database"):
                    st.info("Validating database integrity...")
                    
        elif tool_type == "Batch Processing":
            st.subheader("Batch Processing Configuration")
            
            batch_col1, batch_col2 = st.columns(2)
            with batch_col1:
                batch_size = st.number_input("Batch Size", 1, 1000, 50)
                parallel_jobs = st.number_input("Parallel Jobs", 1, 16, 4)
            with batch_col2:
                memory_limit = st.number_input("Memory Limit (GB)", 1, 64, 8)
                timeout = st.number_input("Timeout (minutes)", 1, 1440, 60)
                
            if st.button("Configure Batch Processing"):
                st.success("Batch processing configured successfully!")
                
        elif tool_type == "Performance Optimization":
            st.subheader("Performance Optimization")
            
            opt_col1, opt_col2 = st.columns(2)
            with opt_col1:
                st.checkbox("Enable GPU Acceleration", True)
                st.checkbox("Use Memory Mapping", True)
                st.checkbox("Enable Multithreading", True)
            with opt_col2:
                st.number_input("Cache Size (GB)", 1, 32, 4)
                st.number_input("Thread Pool Size", 1, 32, 8)
                
            if st.button("Apply Optimization Settings"):
                st.success("Performance settings applied successfully!")

def main():
    app = AdvancedPipelineGUI()
    app.run_app()

if __name__ == "__main__":
    main()