# Deep-Sea eDNA Analysis Pipeline# Pure Deep-Sea eDNA Analysis Pipeline# Deep-Sea eDNA Pipeline



Clean codebase focused on core eDNA analysis functionality.



## Core ComponentsClean codebase focused on core eDNA analysis functionality.![Pipeline Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)



- `src/` - Main analysis pipeline![Version](https://img.shields.io/badge/Version-2.0-blue)

- `config/` - Configuration files  

- `data/` - Input data directory## Core Components![Python](https://img.shields.io/badge/Python-3.8+-blue)

- `models/` - Trained model storage

- `results/` - Analysis outputs![License](https://img.shields.io/badge/License-MIT-blue)

- `tests/` - Test suite

- `src/` - Main analysis pipeline

## Quick Start

- `config/` - Configuration files  A comprehensive machine learning pipeline for marine biodiversity analysis using environmental DNA (eDNA) sequencing data. This pipeline combines advanced deep learning models with NCBI database integration to identify marine species from environmental DNA samples.

```bash

# Install dependencies- `data/` - Input data directory

pip install -r requirements.txt

- `models/` - Trained model storage## Quick Start

# Run analysis

python src/main.py --input data/sample.fasta --output results/- `results/` - Analysis outputs

```

- `tests/` - Test suite### Command Line Analysis

## Requirements

```bash

- Python 3.8+

- See requirements.txt for all dependencies## Quick Start# Run analysis pipeline directly

python src/main.py --input data/sample.fasta --output results/

```bash

# Install dependencies# Or use the integrated pipeline

pip install -r requirements-core.txtpython -m src.pipeline_manager --config config/default.yml

```

# Run analysis

python src/main.py --input data/sample.fasta --output results/### Docker

``````bash

docker-compose up --build

## Requirements```



- Python 3.8+## Project Structure

- See requirements-core.txt for dependencies
```
deep_sea_edna_pipeline/
├── src/                        # Core Pipeline Components
│   ├── data_processing/        # Data preprocessing and validation
│   ├── models/                 # ML model architectures (CNN, Transformer)
│   ├── training/               # Training pipelines and NCBI integration
│   ├── evaluation/             # Model evaluation and metrics
│   └── main.py                 # Main pipeline entry point
├── example_datasets/           # 15 Pre-configured Dataset Types
├── data/                       # Input data directory
├── results/                    # Analysis output and reports
├── models/                     # Trained model storage
├── config/                     # Configuration files
├── docker/                     # Containerization files
├── docs/                       # Additional documentation
└── config/                     # Configuration files
```

## Key Features

### Machine Learning Models
- **CNN Architecture**: Convolutional networks for FCGR image analysis
- **Transformer Models**: Attention-based sequence analysis
- **Ensemble Methods**: Combined CNN + Transformer predictions
- **Unsupervised Learning**: Novel species discovery through clustering

### NCBI Database Integration
- **15 Specialized Datasets**: Marine, environmental, fungal, and more
- **Real-time Processing**: Live NCBI BLAST database queries
- **Background Processing**: Non-blocking analysis execution
- **Automatic Downloads**: Seamless database management

### Dataset Configurations
1. **Marine 16S rRNA** - Marine bacteria identification
2. **Marine 18S rRNA** - Marine eukaryote identification  
3. **Environmental Nucleotide** - General environmental sequences
4. **Fungal ITS** - Fungal species identification
5. **Environmental Fungi** - Environmental fungal communities
6. **Mitochondrial** - Mitochondrial genome analysis
7. **Chloroplast** - Plant chloroplast sequences
8. **Patent Biotechnology** - Biotechnology-related sequences
9. **Transcriptome Shotgun** - RNA expression analysis
10. **Whole Genome Shotgun** - Complete genome analysis
11. **Protein Sequences** - Protein-based identification
12. **Environmental Protein** - Metaproteomic analysis
13. **Marine Metagenome** - Marine metagenomic data
14. **Soil Metagenome** - Terrestrial metagenomic data
15. **Viral Sequences** - Viral identification and analysis

## Installation

### Prerequisites
- Python 3.8 or higher
- 8GB RAM minimum (16GB recommended)
- 10GB free disk space for databases
- Optional: GPU for accelerated training

### Step 1: Clone Repository
```bash
git clone https://github.com/your-repo/deep-sea-edna-pipeline.git
cd deep-sea-edna-pipeline
```

### Step 2: Install Dependencies

Choose your installation based on needs:

```bash
# Essential pipeline only
pip install -r requirements-core.txt

# Desktop GUI included  
pip install -r requirements-core.txt -r requirements-gui.txt

# NCBI integration included
pip install -r requirements-core.txt -r requirements-ncbi.txt

# ML training capabilities
pip install -r requirements-core.txt -r requirements-ml.txt

# Everything (complete installation)
pip install -r requirements-core.txt -r requirements-gui.txt -r requirements-ncbi.txt -r requirements-ml.txt

# Experimental modern web GUI
pip install -r requirements-core.txt -r requirements-gui-modern.txt
```

## Components Overview

### Core Pipeline (`src/`)
The main analysis engine supporting multiple data types and ML models.

### Desktop GUI (`gui/`)
Professional PySide6-based desktop interface with:
- Real-time analysis monitoring
- Interactive visualizations  
- Export capabilities
- Configuration management

**Launch**: `cd gui && python main.py`

### Modern Web GUI (`gui_modern/`) 
Experimental Flet-based web-like interface offering:
- Modern responsive design
- Web browser compatibility
- Cross-platform deployment

**Launch**: `cd gui_modern && python main.py`

### Step 3: Launch Pipeline
```bash
# Direct pipeline execution
python src/main.py --config config/default.yml

# Or use the pipeline manager
python -m src.pipeline_manager --input data/sample.fasta --output results/
```

## Usage

### Command Line Analysis
1. **Prepare Configuration**: Edit `config/default.yml` with your analysis parameters
2. **Select Dataset Type**: Choose from 15 pre-configured analysis configurations
3. **Prepare Input Data**: Place your FASTQ files in the `data/` directory
4. **Run Pipeline**: Execute analysis using the command line interface
5. **Monitor Progress**: Check logs and progress files in `logs/` directory
6. **Review Results**: Access comprehensive reports in `results/` directory

### Analysis Modes
- **Quick Analysis**: Basic preprocessing, fast models (5-10 minutes)
- **Standard Analysis**: Balanced accuracy and speed (15-30 minutes)
- **Deep Analysis**: Maximum accuracy, comprehensive processing (45+ minutes)

### Input Data Requirements
- **File Format**: FASTQ (.fastq, .fq, .fastq.gz, .fq.gz)
- **Quality**: Phred score >20 recommended
- **Read Length**: Minimum 100bp for best results
- **File Size**: No strict limits (larger files take longer to process)

## Output and Results

The pipeline generates comprehensive results including:

### Species Identification
- **Species Classifications**: CSV files with taxonomic assignments
- **Confidence Scores**: Statistical confidence for each identification
- **Taxonomic Hierarchy**: Complete phylogenetic classifications
- **Abundance Data**: Species counts and relative abundances

### Diversity Analysis
- **Shannon Diversity Index**: Community diversity measure
- **Simpson Diversity Index**: Alternative diversity metric
- **Species Richness**: Total number of unique species
- **Evenness Metrics**: Community structure analysis

### Visualizations
- **Species Charts**: Bar charts, pie charts, abundance plots
- **Diversity Plots**: Shannon curves, rarefaction analysis
- **Heatmaps**: Co-occurrence matrices, correlation analysis
- **PCA Plots**: Principal component analysis visualization
- **Phylogenetic Trees**: Taxonomic relationship diagrams

### Reports
- **Executive Summary**: High-level findings and recommendations
- **Technical Report**: Detailed methodology and results
- **Data Quality Report**: Input data assessment
- **Model Performance**: ML model accuracy and validation

## System Requirements

### Minimum Requirements
- **OS**: Windows 10, macOS 10.14, or Linux Ubuntu 18.04+
- **Python**: 3.8 or higher
- **RAM**: 8GB
- **Storage**: 10GB free space
- **Internet**: Required for NCBI database access

### Recommended Requirements
- **RAM**: 16GB or more
- **GPU**: NVIDIA GPU with 4GB+ VRAM for training
- **Storage**: 50GB+ for large datasets and models
- **CPU**: Multi-core processor for faster processing

## Docker Deployment

### Quick Start with Docker
```bash
# Build and run with Docker Compose
docker-compose up --build

# Access application at http://localhost:8080
```

### Custom Docker Build
```bash
# Build custom image
docker build -t deep-sea-edna:latest .

# Run with volume mounts
docker run -d \
  -p 8080:8080 \
  -v /host/data:/app/data \
  -v /host/results:/app/results \
  deep-sea-edna:latest
```

## Documentation

### Essential Documentation
- **[Complete Pipeline Documentation](COMPLETE_PIPELINE_DOCUMENTATION.md)** - Comprehensive workflow guide
- **[Interactive Mind Map](interactive_mind_map.html)** - Visual project overview
- **[Detailed Mind Map](DETAILED_MIND_MAP.md)** - Hierarchical project structure

### Directory-Specific Documentation
- **[Data Directory](data/README.md)** - Input data organization and requirements
- **[Models Directory](models/README.md)** - ML model documentation and usage
- **[Output Directory](output/README.md)** - Results structure and file formats
- **[Docker Documentation](docker/README.md)** - Containerization and deployment

## Development

### Setting Up Development Environment
```bash
# Clone repository
git clone https://github.com/your-repo/deep-sea-edna-pipeline.git
cd deep-sea-edna-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install development dependencies
pip install -r requirements.txt
pip install -r requirements_ncbi.txt
```

### Running Tests
```bash
# Run all tests
python -m pytest tests/

# Run specific test suite
python -m pytest tests/test_pipeline.py
```

### Code Style
This project follows PEP 8 standards. Use the following tools:
```bash
# Format code
black .

# Check style
flake8 .

# Type checking
mypy src/
```

## Contributing

We welcome contributions! Please follow these steps:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make changes and test thoroughly**
4. **Commit changes**: `git commit -m 'Add amazing feature'`
5. **Push to branch**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

### Contribution Guidelines
- Follow existing code style and conventions
- Add tests for new functionality
- Update documentation as needed
- Ensure all tests pass before submitting

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support and Contact

### Getting Help
1. **Check Documentation**: Review the comprehensive guides above
2. **Search Issues**: Look through existing GitHub issues
3. **Create Issue**: Submit a detailed bug report or feature request
4. **Discussions**: Join community discussions for general questions

### Reporting Issues
When reporting issues, please include:
- Operating system and Python version
- Input data details (file sizes, formats)
- Error messages and stack traces
- Steps to reproduce the problem

## Acknowledgments

### Dependencies
- **TensorFlow/PyTorch**: Deep learning frameworks
- **BioPython**: Bioinformatics tools
- **NCBI BLAST+**: Sequence alignment tools
- **Matplotlib/Plotly**: Visualization libraries
- **Pandas/NumPy**: Data analysis and scientific computing

### Research Citations
If you use this pipeline in your research, please cite:
```
Deep-Sea eDNA Pipeline: A Machine Learning Approach to Marine Biodiversity Analysis
[Your Citation Information Here]
```

## Version History

- **v2.0.0** (Current): NCBI integration, 15 dataset types, CLI interface
- **v1.0.0**: Initial release with basic functionality

---

**Ready to explore marine biodiversity? Start your analysis journey with the command line pipeline!**