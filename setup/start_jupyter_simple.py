#!/usr/bin/env python3
"""
Simple Jupyter Server - No Password Required
Quick access version for the Deep-Sea eDNA Pipeline
"""

import sys
import os
import subprocess
from pathlib import Path

def start_simple_jupyter():
    """Start Jupyter server without password for quick access"""
    print("🌊 Deep-Sea eDNA Pipeline - Simple Jupyter Access")
    print("=" * 55)
    
    # Ensure we're in the right directory
    pipeline_dir = Path(__file__).parent
    os.chdir(pipeline_dir)
    print(f"📁 Working Directory: {pipeline_dir}")
    
    # Create simple config
    jupyter_config = """
# Simple Jupyter Configuration - No Password
c.ServerApp.ip = '127.0.0.1'
c.ServerApp.port = 8888
c.ServerApp.open_browser = True
c.ServerApp.token = ''
c.ServerApp.password = ''
c.ServerApp.allow_origin = '*'
c.ServerApp.root_dir = '.'
"""
    
    # Create .jupyter directory if it doesn't exist
    jupyter_dir = Path.home() / '.jupyter'
    jupyter_dir.mkdir(exist_ok=True)
    
    # Write simple config file
    config_file = jupyter_dir / 'jupyter_notebook_config.py'
    with open(config_file, 'w') as f:
        f.write(jupyter_config)
    
    print(f"📄 Simple Jupyter config created: {config_file}")
    
    print("\n🚀 Starting Simple Jupyter Server...")
    print("Configuration:")
    print("  • Port: 8888")
    print("  • Password: NONE (direct access)")
    print("  • Access: http://localhost:8888")
    
    # Start the server
    try:
        subprocess.run([sys.executable, "-m", "jupyter", "notebook"], cwd=pipeline_dir)
    except KeyboardInterrupt:
        print("\n🛑 Jupyter server stopped")

if __name__ == "__main__":
    start_simple_jupyter()