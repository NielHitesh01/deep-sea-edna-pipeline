"""
Utility functions for the Streamlit interface
"""

import os
import sys
import yaml
import json
import psutil
import platform
import subprocess
from typing import Dict, Any, List, Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

def get_system_info() -> Dict[str, str]:
    """Get system information including Python version, CPU, RAM, etc."""
    try:
        gpu_info = subprocess.check_output(['nvidia-smi']).decode('utf-8')
    except:
        gpu_info = "No GPU detected"
    
    return {
        "OS": platform.platform(),
        "Python Version": sys.version.split()[0],
        "CPU Cores": psutil.cpu_count(),
        "RAM": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
        "GPU": gpu_info,
        "Docker": "Available" if os.system("which docker > /dev/null") == 0 else "Not found"
    }

def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML/JSON file"""
    with open(config_path, 'r') as f:
        if config_path.endswith('.yaml') or config_path.endswith('.yml'):
            return yaml.safe_load(f)
        elif config_path.endswith('.json'):
            return json.load(f)
    raise ValueError("Unsupported config file format")

def save_config(config: Dict[str, Any], path: str) -> None:
    """Save configuration to file"""
    with open(path, 'w') as f:
        if path.endswith('.yaml') or path.endswith('.yml'):
            yaml.dump(config, f)
        elif path.endswith('.json'):
            json.dump(config, f, indent=2)
        else:
            raise ValueError("Unsupported config file format")

def parse_fastq_info(fastq_path: str) -> Dict[str, Any]:
    """Parse basic information from FASTQ file"""
    total_reads = 0
    total_bases = 0
    quality_scores = []
    
    with open(fastq_path, 'r') as f:
        while True:
            header = f.readline().strip()
            if not header:
                break
            seq = f.readline().strip()
            plus = f.readline().strip()
            qual = f.readline().strip()
            
            total_reads += 1
            total_bases += len(seq)
            quality_scores.extend([ord(q) - 33 for q in qual])
    
    return {
        "total_reads": total_reads,
        "total_bases": total_bases,
        "avg_read_length": total_bases / total_reads if total_reads > 0 else 0,
        "avg_quality": sum(quality_scores) / len(quality_scores) if quality_scores else 0
    }

def create_quality_plot(quality_scores: List[float]) -> go.Figure:
    """Create quality score distribution plot"""
    fig = px.histogram(
        quality_scores,
        title="Quality Score Distribution",
        labels={"value": "Quality Score", "count": "Frequency"},
        nbins=40
    )
    return fig

def create_abundance_plot(abundance_data: pd.DataFrame) -> go.Figure:
    """Create species abundance plot"""
    fig = px.bar(
        abundance_data,
        x="Species",
        y="Abundance",
        title="Species Abundance",
        labels={"Species": "Species", "Abundance": "Relative Abundance (%)"}
    )
    return fig

def create_diversity_plots(diversity_indices: Dict[str, float]) -> go.Figure:
    """Create diversity indices visualization"""
    fig = go.Figure()
    
    for index, value in diversity_indices.items():
        fig.add_trace(go.Bar(
            name=index,
            x=[index],
            y=[value]
        ))
    
    fig.update_layout(
        title="Diversity Indices",
        yaxis_title="Index Value",
        showlegend=False
    )
    return fig

def monitor_pipeline_progress(log_path: str) -> tuple[float, str]:
    """Monitor pipeline progress from log file"""
    if not os.path.exists(log_path):
        return 0.0, "Waiting to start..."
    
    with open(log_path, 'r') as f:
        lines = f.readlines()
        
    if not lines:
        return 0.0, "Pipeline started..."
    
    last_line = lines[-1].strip()
    
    # Extract progress information from log line
    if "Progress:" in last_line:
        try:
            progress = float(last_line.split("Progress:")[1].split("%")[0].strip())
            return progress, last_line
        except:
            pass
    
    return 0.0, last_line

def export_results_to_pdf(results_data: Dict[str, Any], output_path: str) -> None:
    """Export analysis results to PDF report"""
    # Implementation depends on your PDF generation library choice
    pass

def get_pipeline_version() -> str:
    """Get the current pipeline version"""
    version_file = Path(__file__).parent.parent / "VERSION"
    if version_file.exists():
        return version_file.read_text().strip()
    return "Unknown"