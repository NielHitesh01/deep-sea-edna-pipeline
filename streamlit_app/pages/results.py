"""
Results visualization page for the Deep-Sea eDNA Pipeline
"""

import streamlit as st
import pandas as pd
import plotly.express as px

st.title("Results & Visualizations")

# Results tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "Classification Results",
    "Quality Metrics",
    "Diversity Analysis",
    "Interactive Plots"
])

with tab1:
    st.subheader("Species Classification")
    # Example classification results
    data = pd.DataFrame({
        "Species": ["Species A", "Species B", "Species C"],
        "Confidence": [0.95, 0.87, 0.92],
        "Abundance": [45, 30, 25]
    })
    st.dataframe(data)
    
    # Export options
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download CSV",
            data.to_csv(index=False),
            "results.csv",
            "text/csv"
        )
    with col2:
        if st.button("Generate PDF Report"):
            st.success("PDF report generated!")

with tab2:
    st.subheader("Quality Metrics")
    # Example quality plot
    fig = px.bar(
        x=["Q20", "Q30", "Average Quality"],
        y=[95, 85, 33],
        title="Quality Scores"
    )
    st.plotly_chart(fig)
    
    # Quality distribution
    quality_data = pd.DataFrame({
        "Position": list(range(1, 101)),
        "Quality": [30 + (i % 10) for i in range(100)]
    })
    fig2 = px.line(quality_data, x="Position", y="Quality", 
                   title="Quality Distribution Across Read Length")
    st.plotly_chart(fig2)

with tab3:
    st.subheader("Diversity Analysis")
    # Example diversity indices
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Shannon Index", "3.45")
        st.metric("Simpson Index", "0.92")
    with col2:
        st.metric("Species Richness", "157")
        st.metric("Evenness", "0.78")
    
    # Diversity plot
    diversity_data = pd.DataFrame({
        "Sample": [f"Sample {i}" for i in range(1, 11)],
        "Diversity": [3.5, 2.8, 4.1, 3.2, 3.7, 2.9, 3.3, 3.8, 3.1, 3.6]
    })
    fig3 = px.bar(diversity_data, x="Sample", y="Diversity",
                  title="Alpha Diversity Across Samples")
    st.plotly_chart(fig3)

with tab4:
    st.subheader("Interactive Plots")
    plot_type = st.selectbox(
        "Select Plot Type",
        ["Abundance", "PCA", "Heatmap", "Phylogenetic Tree"]
    )
    
    if plot_type == "Abundance":
        abundance_data = pd.DataFrame({
            "Species": [f"Species {i}" for i in range(1, 21)],
            "Abundance": [100 - (i * 4) + (i % 5) * 10 for i in range(1, 21)]
        })
        fig4 = px.bar(abundance_data, x="Species", y="Abundance",
                      title="Species Abundance Distribution")
        st.plotly_chart(fig4)
    elif plot_type == "PCA":
        st.info("Select samples and features for PCA visualization")
    elif plot_type == "Heatmap":
        st.info("Upload correlation matrix for heatmap visualization")
    else:
        st.info("Upload Newick format tree file for phylogenetic visualization")