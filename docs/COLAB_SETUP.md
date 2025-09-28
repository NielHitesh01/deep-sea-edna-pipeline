# Deep-Sea eDNA Pipeline - Colab Connection Guide

## Quick Setup

1. **Start ColabCode Server:**
   ```bash
   python setup_colab.py
   ```

2. **Access in Browser:**
   - URL: http://localhost:10000
   - Password: `edna_pipeline_2025`

## Manual Setup (Alternative)

If the automated setup doesn't work:

```python
from colabcode import ColabCode
ColabCode(port=10000)
```

## Using with Google Colab

1. **Install ngrok for external access:**
   ```bash
   pip install pyngrok
   ```

2. **Create tunnel to localhost:**
   ```python
   from pyngrok import ngrok
   public_url = ngrok.connect(10000)
   print(f"Access your pipeline at: {public_url}")
   ```

## Key Features Available in Colab

- 🧬 Full eDNA sequence analysis pipeline
- 🤖 CNN and Transformer model training
- 📊 FCGR visualization and analysis
- 🔍 Novel species discovery algorithms
- 📈 Unsupervised clustering analysis
- 🗄️ NCBI database integration

## Quick Start Notebook Commands

```python
# Load the pipeline
import sys
sys.path.append('/content/deep_sea_edna_pipeline/src')

from pipeline.edna_pipeline import eDNAPipeline

# Initialize pipeline
pipeline = eDNAPipeline()

# Run analysis
results = pipeline.analyze_sequences("your_data.fasta")
```

## Troubleshooting

- **Port already in use:** Change port to 10001, 10002, etc.
- **Connection refused:** Check firewall settings
- **Import errors:** Ensure all dependencies from requirements.txt are installed

## Security Note

The password `edna_pipeline_2025` is for local development only. 
For production use, change the password in `setup_colab.py`.