#!/bin/bash
# Deep-Sea eDNA Pipeline - Data Volume Setup Script
# This script helps set up the data volumes with proper permissions and structure

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_color() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

print_color $BLUE "🐳 Deep-Sea eDNA Pipeline - Data Volume Setup"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIPELINE_ROOT="$(dirname "$SCRIPT_DIR")"

# Default directories
DATA_DIR="${PIPELINE_ROOT}/data"
MODELS_DIR="${PIPELINE_ROOT}/models"
OUTPUT_DIR="${PIPELINE_ROOT}/output"
CONFIG_DIR="${PIPELINE_ROOT}/config"
NOTEBOOKS_DIR="${PIPELINE_ROOT}/notebooks"

# Function to create directory structure
create_directory_structure() {
    local base_dir=$1
    local description=$2
    
    print_color $YELLOW "📁 Setting up $description directory: $base_dir"
    
    mkdir -p "$base_dir"
    
    # Set permissions for container access
    chmod 755 "$base_dir"
    
    # Try to set ownership to common user IDs (pipeline user in container is UID 1000)
    if command -v chown >/dev/null 2>&1; then
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Linux - try to set ownership
            chown -R 1000:1000 "$base_dir" 2>/dev/null || true
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS - set permissions for current user
            chown -R $(whoami):$(id -gn) "$base_dir" 2>/dev/null || true
        fi
    fi
    
    print_color $GREEN "✅ $description directory ready"
}

# Function to create sample data
create_sample_data() {
    print_color $YELLOW "🧬 Creating sample data files..."
    
    # Create sample FASTQ file
    local sample_fastq="${DATA_DIR}/input/sample_deep_sea.fastq"
    if [[ ! -f "$sample_fastq" ]]; then
        cat > "$sample_fastq" << 'EOF'
@sample_seq_001 Deep sea environmental DNA sample 1
ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG
+
IIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIII
@sample_seq_002 Deep sea environmental DNA sample 2
GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA
+
HHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH
@sample_seq_003 Deep sea environmental DNA sample 3
TTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAA
+
JJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJ
EOF
        print_color $GREEN "✅ Sample FASTQ file created"
    fi
    
    # Create sample reference database
    local reference_db="${DATA_DIR}/reference_database.fasta"
    if [[ ! -f "$reference_db" ]]; then
        cat > "$reference_db" << 'EOF'
>species_001|known_deep_sea_species_1
ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG
>species_002|known_deep_sea_species_2
GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA
>species_003|known_deep_sea_species_3
TTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCCTTAA
EOF
        print_color $GREEN "✅ Sample reference database created"
    fi
    
    # Create training labels
    local training_labels="${DATA_DIR}/training/labels.csv"
    mkdir -p "$(dirname "$training_labels")"
    if [[ ! -f "$training_labels" ]]; then
        cat > "$training_labels" << 'EOF'
sequence_id,species_id,taxonomy
seq_001,species_001,Bacteria;Proteobacteria;Gammaproteobacteria;Oceanospirillales;Oceanospirillaceae;Oceanospirillum
seq_002,species_002,Bacteria;Proteobacteria;Alphaproteobacteria;Rhodobacterales;Rhodobacteraceae;Roseobacter
seq_003,species_003,Bacteria;Bacteroidetes;Bacteroidia;Bacteroidales;Flavobacteriaceae;Flavobacterium
EOF
        print_color $GREEN "✅ Sample training labels created"
    fi
}

# Function to create configuration files
create_configuration_files() {
    print_color $YELLOW "⚙️ Creating configuration files..."
    
    # Pipeline configuration
    local pipeline_config="${CONFIG_DIR}/pipeline_config.yaml"
    if [[ ! -f "$pipeline_config" ]]; then
        cat > "$pipeline_config" << 'EOF'
# Deep-Sea eDNA Pipeline Configuration

# Analysis parameters
analysis:
  k_size: 6
  clustering_method: "dbscan"
  min_samples: 5
  eps: 0.5
  min_cluster_size: 3

# Model parameters
models:
  cnn:
    input_shape: [256, 1]
    num_classes: 10
    batch_size: 16
    epochs: 10
    learning_rate: 0.001
  
  transformer:
    model_type: "dnabert2"
    max_length: 512
    batch_size: 8
    epochs: 5
    learning_rate: 0.00002

# Output settings
output:
  save_plots: true
  save_intermediate: false
  compression: true
  format: "json"

# Logging
logging:
  level: "INFO"
  file: "/output/logs/pipeline.log"
  max_file_size: "100MB"
  backup_count: 5
EOF
        print_color $GREEN "✅ Pipeline configuration created"
    fi
    
    # Docker environment template
    local docker_env="${CONFIG_DIR}/docker.env.template"
    if [[ ! -f "$docker_env" ]]; then
        cat > "$docker_env" << 'EOF'
# Docker Environment Template
# Copy this file to .env and customize for your deployment

# Basic configuration
LOG_LEVEL=INFO
THREADS=4
MEM_LIMIT=8g
CPU_LIMIT=4

# Directories (adjust paths as needed)
DATA_DIR=./data
OUTPUT_DIR=./output
MODELS_DIR=./models

# GPU configuration (set ENABLE_GPU=true for GPU support)
ENABLE_GPU=false
CUDA_DEVICES=

# Service credentials (change in production!)
JUPYTER_TOKEN=change-me-in-production
MONGO_PASSWORD=change-me-in-production
EOF
        print_color $GREEN "✅ Docker environment template created"
    fi
}

# Function to create Jupyter notebook examples
create_sample_notebooks() {
    print_color $YELLOW "📓 Creating sample Jupyter notebooks..."
    
    local notebook="${NOTEBOOKS_DIR}/01_Getting_Started.ipynb"
    if [[ ! -f "$notebook" ]]; then
        cat > "$notebook" << 'EOF'
{
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# Deep-Sea eDNA Pipeline - Getting Started\n",
    "\n",
    "This notebook demonstrates basic usage of the Deep-Sea eDNA Analysis Pipeline."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Import pipeline modules\n",
    "import sys\n",
    "sys.path.append('/app')\n",
    "\n",
    "from src.novel_species_discovery.main_pipeline import eDNAAnalysisPipeline\n",
    "from src.models.cnn_classifier import create_cnn_model\n",
    "from src.models.transformer_classifier import TransformerClassifier\n",
    "\n",
    "print(\"Pipeline modules loaded successfully!\")"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 1. Basic Pipeline Usage\n",
    "\n",
    "Run novel species discovery on sample data:"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Initialize pipeline components\n",
    "from src.novel_species_discovery.fcgr_analysis import FCGRGenerator\n",
    "from src.novel_species_discovery.clustering_analysis import ClusteringAnalyzer\n",
    "\n",
    "fcgr_gen = FCGRGenerator()\n",
    "clustering = ClusteringAnalyzer()\n",
    "pipeline = eDNAAnalysisPipeline(fcgr_gen, clustering)\n",
    "\n",
    "print(\"Pipeline initialized!\")"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 2. Model Training Example\n",
    "\n",
    "Train models using the hybrid training pipeline:"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Import training utilities\n",
    "from src.training.hybrid_training_pipeline import TrainingConfig, run_hybrid_training\n",
    "\n",
    "# Example training configuration\n",
    "config = TrainingConfig(\n",
    "    model_type=\"cnn\",\n",
    "    num_epochs=3,  # Quick example\n",
    "    batch_size=8,\n",
    "    save_path=\"/output/example_model\"\n",
    ")\n",
    "\n",
    "print(\"Training configuration ready!\")"
   ]
  },
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "## 3. Data Exploration\n",
    "\n",
    "Explore the sample data provided:"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "import pandas as pd\n",
    "import json\n",
    "from pathlib import Path\n",
    "\n",
    "# Check available data\n",
    "data_dir = Path('/data')\n",
    "print(\"Available data files:\")\n",
    "for file in data_dir.rglob('*'):\n",
    "    if file.is_file():\n",
    "        print(f\"  {file.relative_to(data_dir)}\")"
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
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.9.13"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 4
}
EOF
        print_color $GREEN "✅ Sample notebook created"
    fi
}

# Function to validate setup
validate_setup() {
    print_color $YELLOW "🔍 Validating setup..."
    
    # Check directory structure
    local required_dirs=("$DATA_DIR" "$MODELS_DIR" "$OUTPUT_DIR" "$CONFIG_DIR" "$NOTEBOOKS_DIR")
    for dir in "${required_dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            print_color $RED "❌ Missing directory: $dir"
            return 1
        fi
    done
    
    # Check sample files
    if [[ ! -f "${DATA_DIR}/input/sample_deep_sea.fastq" ]]; then
        print_color $RED "❌ Missing sample FASTQ file"
        return 1
    fi
    
    # Check permissions
    if [[ ! -w "$OUTPUT_DIR" ]]; then
        print_color $RED "❌ Output directory not writable"
        return 1
    fi
    
    print_color $GREEN "✅ Setup validation passed"
    return 0
}

# Function to show usage instructions
show_usage_instructions() {
    print_color $BLUE "📚 Usage Instructions"
    echo ""
    print_color $GREEN "QUICK START:"
    echo "1. Build the Docker image:"
    echo "   docker build -t deep-sea-edna-pipeline ."
    echo ""
    echo "2. Run novel species discovery:"
    echo "   docker run -v \$(pwd)/data:/data:ro -v \$(pwd)/output:/output:rw \\"
    echo "     deep-sea-edna-pipeline discover"
    echo ""
    echo "3. Start Jupyter notebook:"
    echo "   docker-compose --profile notebook up"
    echo ""
    print_color $GREEN "DIRECTORIES CREATED:"
    echo "  📁 data/        - Input data and training datasets"
    echo "  📁 models/      - Trained models and pre-trained weights"
    echo "  📁 output/      - Analysis results and logs"
    echo "  📁 config/      - Configuration files"
    echo "  📁 notebooks/   - Jupyter notebook examples"
    echo ""
    print_color $GREEN "SAMPLE DATA:"
    echo "  🧬 data/input/sample_deep_sea.fastq - Sample FASTQ file"
    echo "  🗃️ data/reference_database.fasta - Sample reference database"
    echo "  📊 data/training/labels.csv - Sample training labels"
    echo ""
    print_color $YELLOW "Next steps:"
    echo "- Customize .env file for your deployment"
    echo "- Add your own FASTQ files to data/input/"
    echo "- Review config/pipeline_config.yaml"
    echo "- Run docker build to create the image"
}

# Main execution
main() {
    print_color $BLUE "🚀 Starting data volume setup..."
    echo ""
    
    # Create directory structures
    create_directory_structure "$DATA_DIR" "data"
    create_directory_structure "$DATA_DIR/input" "data/input"
    create_directory_structure "$DATA_DIR/training" "data/training"
    create_directory_structure "$MODELS_DIR" "models"
    create_directory_structure "$OUTPUT_DIR" "output"
    create_directory_structure "$CONFIG_DIR" "config"
    create_directory_structure "$NOTEBOOKS_DIR" "notebooks"
    
    echo ""
    
    # Create sample data and configuration
    create_sample_data
    create_configuration_files
    create_sample_notebooks
    
    echo ""
    
    # Validate setup
    if validate_setup; then
        print_color $GREEN "🎉 Data volume setup completed successfully!"
        echo ""
        show_usage_instructions
    else
        print_color $RED "❌ Setup validation failed. Please check the errors above."
        return 1
    fi
}

# Handle command line arguments
case "${1:-setup}" in
    "setup")
        main
        ;;
    "clean")
        print_color $YELLOW "🧹 Cleaning up data volumes..."
        rm -rf "$DATA_DIR" "$MODELS_DIR" "$OUTPUT_DIR" "$CONFIG_DIR" "$NOTEBOOKS_DIR"
        print_color $GREEN "✅ Cleanup completed"
        ;;
    "validate")
        validate_setup
        ;;
    "help")
        echo "Usage: $0 [setup|clean|validate|help]"
        echo ""
        echo "Commands:"
        echo "  setup    - Create data volume structure and sample files"
        echo "  clean    - Remove all created directories and files"
        echo "  validate - Validate the current setup"
        echo "  help     - Show this help message"
        ;;
    *)
        print_color $RED "❌ Unknown command: $1"
        echo "Run '$0 help' for usage information"
        exit 1
        ;;
esac