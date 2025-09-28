#!/usr/bin/env python3
"""
ColabCode Setup for Deep-Sea eDNA Pipeline
Connects your local pipeline to Google Colab for cloud-based analysis
"""

import sys
import os
import subprocess
from pathlib import Path

def setup_colabcode():
    """Setup ColabCode for the eDNA pipeline"""
    print("🌊 Deep-Sea eDNA Pipeline - ColabCode Setup")
    print("=" * 50)
    
    # Ensure we're in the right directory
    pipeline_dir = Path(__file__).parent
    os.chdir(pipeline_dir)
    print(f"📁 Working Directory: {pipeline_dir}")
    
    # Check if colabcode is installed
    try:
        from colabcode import ColabCode
        print("✅ ColabCode already installed")
    except ImportError:
        print("📦 Installing ColabCode...")
        subprocess.run([sys.executable, "-m", "pip", "install", "colabcode"], check=True)
        from colabcode import ColabCode
        print("✅ ColabCode installed successfully")
    
    # Start ColabCode server
    print("\n🚀 Starting ColabCode Server...")
    print("Configuration:")
    print("  • Port: 10000")
    print("  • Password: edna_pipeline_2025")
    print("  • Directory: Deep-Sea eDNA Pipeline")
    
    # Start the server
    try:
        ColabCode(port=10000, password="edna_pipeline_2025")
    except Exception as e:
        print(f"❌ Error starting ColabCode: {e}")
        print("💡 Trying alternative configuration...")
        # Try without additional parameters
        ColabCode(port=10000)

if __name__ == "__main__":
    setup_colabcode()