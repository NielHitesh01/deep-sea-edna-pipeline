"""
Data Visualization Page for Deep-Sea eDNA Pipeline
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from streamlit_app.demo_data import DemoDataManager
import pandas as pd
import numpy as np

def render_visualization_page():
    st.title("Data Visualization")
    demo = DemoDataManager()

    # Sidebar for visualization controls
    with st.sidebar:
        st.header("Visualization Controls")
        plot_type = st.selectbox(
            "Plot Type",
            ["Taxonomy Heatmap", "Diversity Map", "Quality Distribution", "Species Abundance"]
        )
        
        st.subheader("Filter Options")
        min_abundance = st.slider("Minimum Abundance %", 0, 100, 1)
        taxonomy_level = st.selectbox(
            "Taxonomic Level",
            ["Kingdom", "Phylum", "Class", "Order", "Family", "Genus", "Species"]
        )

    # Main content area
    if plot_type == "Taxonomy Heatmap":
        st.subheader("Taxonomic Abundance Heatmap")
        # Generate sample taxonomic abundance data
        taxa = ["Taxon_" + str(i) for i in range(1, 11)]
        samples = ["Sample_" + str(i) for i in range(1, 6)]
        abundance_data = pd.DataFrame(
            np.random.rand(10, 5) * 100,
            index=taxa,
            columns=samples
        )
        
        fig = px.imshow(
            abundance_data,
            labels=dict(x="Sample", y="Taxon", color="Abundance (%)"),
            aspect="auto",
            color_continuous_scale="Viridis"
        )
        st.plotly_chart(fig, use_container_width=True)

    elif plot_type == "Diversity Map":
        st.subheader("Sample Diversity Map")
        # Generate sample location and diversity data
        location_data = pd.DataFrame({
            'Latitude': np.random.uniform(-60, 60, 20),
            'Longitude': np.random.uniform(-180, 180, 20),
            'Diversity': np.random.uniform(0, 1, 20),
            'Depth': np.random.uniform(100, 5000, 20)
        })
        
        fig = px.scatter_mapbox(
            location_data,
            lat='Latitude',
            lon='Longitude',
            color='Diversity',
            size='Depth',
            hover_data=['Depth'],
            zoom=1,
            title="Global Sample Diversity Distribution"
        )
        fig.update_layout(mapbox_style="carto-darkmatter")
        st.plotly_chart(fig, use_container_width=True)

    elif plot_type == "Quality Distribution":
        st.subheader("Sequence Quality Distribution")
        quality_data = demo.get_quality_distribution()
        
        # Add confidence intervals
        quality_data['Upper_CI'] = quality_data['Quality'] + quality_data['Quality'] * 0.1
        quality_data['Lower_CI'] = quality_data['Quality'] - quality_data['Quality'] * 0.1
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=quality_data['Position'],
            y=quality_data['Upper_CI'],
            fill=None,
            mode='lines',
            line_color='rgba(0,100,80,0.2)',
            showlegend=False
        ))
        fig.add_trace(go.Scatter(
            x=quality_data['Position'],
            y=quality_data['Lower_CI'],
            fill='tonexty',
            mode='lines',
            line_color='rgba(0,100,80,0.2)',
            name='95% CI'
        ))
        fig.add_trace(go.Scatter(
            x=quality_data['Position'],
            y=quality_data['Quality'],
            mode='lines',
            line_color='rgb(0,100,80)',
            name='Mean Quality'
        ))
        fig.update_layout(
            yaxis_title="Quality Score",
            xaxis_title="Position in Read",
            hovermode='x unified'
        )
        st.plotly_chart(fig, use_container_width=True)

    else:  # Species Abundance
        st.subheader("Species Abundance Distribution")
        taxonomy_data = demo.get_taxonomy_distribution()
        
        # Filter by minimum abundance
        filtered_data = taxonomy_data[taxonomy_data['Abundance'] >= min_abundance]
        
        fig = px.treemap(
            filtered_data,
            path=[px.Constant("All"), 'Kingdom', 'Phylum', 'Class'],
            values='Count',
            color='Abundance',
            hover_data=['Abundance'],
            color_continuous_scale='RdBu'
        )
        fig.update_layout(margin=dict(t=50, l=25, r=25, b=25))
        st.plotly_chart(fig, use_container_width=True)

    # Additional Metrics Panel
    st.subheader("Analysis Metrics")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "Total Species",
            "247",
            "↑ 23 from last sample"
        )
    
    with col2:
        st.metric(
            "Shannon Diversity",
            "3.45",
            "↓ 0.12 from last sample"
        )
    
    with col3:
        st.metric(
            "Sample Coverage",
            "92%",
            "↑ 5% from last sample"
        )

    # Download Section
    st.subheader("Export Data")
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download Raw Data",
            data=pd.DataFrame(taxonomy_data).to_csv().encode('utf-8'),
            file_name="taxonomy_data.csv",
            mime="text/csv"
        )
    with col2:
        st.download_button(
            "Download Report",
            data="Sample Report Content",
            file_name="analysis_report.txt",
            mime="text/plain"
        )

if __name__ == "__main__":
    render_visualization_page()