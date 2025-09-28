#!/usr/bin/env python3
"""
Jupyter Server Setup for Deep-Sea eDNA Pipeline
Alternative to ColabCode - provides Jupyter interface for cloud analysis
"""

import sys
import os
import subprocess
from pathlib import Path

def setup_jupyter_server():
    """Setup Jupyter server for the eDNA pipeline"""
    print("🌊 Deep-Sea eDNA Pipeline - Jupyter Server Setup")
    print("=" * 55)
    
    # Ensure we're in the right directory
    pipeline_dir = Path(__file__).parent
    os.chdir(pipeline_dir)
    print(f"📁 Working Directory: {pipeline_dir}")
    
    # Check if jupyter is installed
    try:
        import jupyter
        print("✅ Jupyter already installed")
    except ImportError:
        print("📦 Installing Jupyter...")
        subprocess.run([sys.executable, "-m", "pip", "install", "jupyter", "jupyterlab"], check=True)
        print("✅ Jupyter installed successfully")
    
    # Create Jupyter config
    jupyter_config = """
# Deep-Sea eDNA Pipeline Jupyter Configuration
c.ServerApp.ip = '0.0.0.0'
c.ServerApp.port = 8888
c.ServerApp.open_browser = False
c.PasswordIdentityProvider.hashed_password = 'argon2:$argon2id$v=19$m=10240,t=10,p=8$xlGUsl6PLgj6qJiVjWI71Q$m4laeNfSz5puRMlaXMIYdgA7eXsxhzWft1SlPdIwuDo'  # password: edna2025
c.ServerApp.allow_origin = '*'
c.ServerApp.root_dir = '.'
"""
    
    # Create .jupyter directory if it doesn't exist
    jupyter_dir = Path.home() / '.jupyter'
    jupyter_dir.mkdir(exist_ok=True)
    
    # Write config file
    config_file = jupyter_dir / 'jupyter_notebook_config.py'
    with open(config_file, 'w') as f:
        f.write(jupyter_config)
    
    print(f"📄 Jupyter config created: {config_file}")
    
    # Create startup notebook
    create_startup_notebook()
    
    # Start Jupyter server
    print("\n🚀 Starting Jupyter Server...")
    print("Configuration:")
    print("  • Port: 8888")
    print("  • Password: edna2025")
    print("  • Access: http://localhost:8888")
    print("  • For external access, use ngrok or similar tunneling")
    
    print("\n" + "="*55)
    print("🌐 To access from Google Colab:")
    print("1. Install ngrok: !pip install pyngrok")
    print("2. Create tunnel: from pyngrok import ngrok; ngrok.connect(8888)")
    print("3. Use the provided URL to access your pipeline")
    print("="*55)
    
    # Start the server
    try:
        subprocess.run([sys.executable, "-m", "jupyter", "notebook"], cwd=pipeline_dir)
    except KeyboardInterrupt:
        print("\n🛑 Jupyter server stopped")

def create_startup_notebook():
    """Create a startup notebook for the eDNA pipeline"""
    notebook_content = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# 🌊 Deep-Sea eDNA Analysis Pipeline\n",
                    "\n",
                    "Welcome to the Deep-Sea eDNA Pipeline! This notebook provides an interactive interface for marine biodiversity analysis.\n",
                    "\n",
                    "## Pipeline Components\n",
                    "- 🧬 eDNA sequence processing\n",
                    "- 🤖 CNN & Transformer classification\n",
                    "- 📊 FCGR (Frequency Chaos Game Representation)\n",
                    "- 🔍 Novel species discovery\n",
                    "- 📈 Unsupervised clustering\n",
                    "- 🗄️ NCBI database integration"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "source": [
                    "# Import the eDNA pipeline\n",
                    "import sys\n",
                    "import os\n",
                    "from pathlib import Path\n",
                    "\n",
                    "# Add src directory to path\n",
                    "src_path = Path('./src')\n",
                    "if src_path.exists():\n",
                    "    sys.path.insert(0, str(src_path))\n",
                    "    print(\"✅ eDNA pipeline modules loaded\")\n",
                    "else:\n",
                    "    print(\"❌ Pipeline source not found. Make sure you're in the project directory.\")"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "source": [
                    "# Test pipeline functionality\n",
                    "try:\n",
                    "    # Import core modules\n",
                    "    from models.cnn_classifier import CNNClassifier\n",
                    "    from models.fcgr_generator import FCGRGenerator\n",
                    "    from models.unsupervised_clustering import UnsupervisedClustering\n",
                    "    from models.novel_species_discovery import NovelSpeciesDiscovery\n",
                    "    \n",
                    "    print(\"🧬 CNN Classifier: ✅\")\n",
                    "    print(\"📊 FCGR Generator: ✅\")\n",
                    "    print(\"📈 Unsupervised Clustering: ✅\")\n",
                    "    print(\"🔍 Novel Species Discovery: ✅\")\n",
                    "    print(\"\\n🎉 All pipeline components loaded successfully!\")\n",
                    "    \n",
                    "except ImportError as e:\n",
                    "    print(f\"❌ Import error: {e}\")\n",
                    "    print(\"Please ensure all dependencies are installed: pip install -r requirements.txt\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Quick Start Example\n",
                    "\n",
                    "Here's how to run a basic eDNA analysis:"
                ]
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "source": [
                    "# Example: Generate FCGR for a sample sequence\n",
                    "try:\n",
                    "    fcgr_gen = FCGRGenerator()\n",
                    "    \n",
                    "    # Sample eDNA sequence (replace with your data)\n",
                    "    sample_sequence = \"ATCGATCGATCGATCGATCGATCGATCGATCG\"\n",
                    "    \n",
                    "    # Generate FCGR representation\n",
                    "    fcgr_image = fcgr_gen.generate_fcgr(sample_sequence)\n",
                    "    \n",
                    "    print(f\"✅ FCGR generated successfully!\")\n",
                    "    print(f\"📏 FCGR shape: {fcgr_image.shape}\")\n",
                    "    \n",
                    "    # You can now use this FCGR for CNN classification\n",
                    "    # or clustering analysis\n",
                    "    \n",
                    "except Exception as e:\n",
                    "    print(f\"❌ Error: {e}\")"
                ]
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Next Steps\n",
                    "\n",
                    "1. **Load your eDNA data:** Upload FASTA files or connect to databases\n",
                    "2. **Run preprocessing:** Clean and prepare sequences for analysis\n",
                    "3. **Generate FCGRs:** Convert sequences to image representations\n",
                    "4. **Train models:** Use CNN or Transformer classifiers\n",
                    "5. **Discover novel species:** Apply clustering and discovery algorithms\n",
                    "6. **Analyze results:** Visualize and interpret findings\n",
                    "\n",
                    "For detailed documentation, see the project README and examples folder."
                ]
            }
        ],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "codemirror_mode": {"name": "ipython", "version": 3},
                "file_extension": ".py",
                "mimetype": "text/x-python",
                "name": "python",
                "nbconvert_exporter": "python",
                "pygments_lexer": "ipython3",
                "version": "3.9.0"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 4
    }
    
    import json
    notebook_path = Path("eDNA_Pipeline_Starter.ipynb")
    with open(notebook_path, 'w') as f:
        json.dump(notebook_content, f, indent=2)
    
    print(f"📓 Starter notebook created: {notebook_path}")

if __name__ == "__main__":
    setup_jupyter_server()