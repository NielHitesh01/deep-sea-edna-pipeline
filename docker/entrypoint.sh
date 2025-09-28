#!/bin/bash
# Deep-Sea eDNA Pipeline - Container Entry Point
# This script provides the main entry point for the containerized pipeline

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_color() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Function to show help
show_help() {
    print_color $BLUE "🧬 Deep-Sea eDNA Analysis Pipeline - Docker Container"
    echo ""
    print_color $GREEN "USAGE:"
    echo "  docker run [OPTIONS] deep-sea-edna-pipeline [COMMAND] [ARGS...]"
    echo ""
    print_color $GREEN "COMMANDS:"
    echo "  help                     Show this help message"
    echo "  discover [OPTIONS]       Run novel species discovery pipeline"
    echo "  train-cnn [OPTIONS]      Train CNN model"
    echo "  train-transformer [OPT]  Train transformer model"
    echo "  benchmark [OPTIONS]      Run model benchmarking"
    echo "  interactive              Start interactive Python session"
    echo "  test                     Run pipeline tests"
    echo ""
    print_color $GREEN "DISCOVER OPTIONS:"
    echo "  --input-dir DIR          Input directory with FASTQ files (default: /data/input)"
    echo "  --output-dir DIR         Output directory for results (default: /output)"
    echo "  --reference-db FILE      Reference database file (default: /data/reference.fasta)"
    echo "  --k-size INT             K-mer size for FCGR analysis (default: 6)"
    echo "  --clustering METHOD      Clustering method: dbscan, hierarchical (default: dbscan)"
    echo "  --min-samples INT        Minimum samples for clustering (default: 5)"
    echo ""
    print_color $GREEN "TRAIN OPTIONS:"
    echo "  --data-dir DIR           Training data directory (default: /data/training)"
    echo "  --model-output DIR       Model output directory (default: /models)"
    echo "  --epochs INT             Number of training epochs (default: 10)"
    echo "  --batch-size INT         Batch size for training (default: 16)"
    echo "  --learning-rate FLOAT    Learning rate (default: 2e-5)"
    echo ""
    print_color $GREEN "BENCHMARK OPTIONS:"
    echo "  --output-dir DIR         Benchmark results directory (default: /output/benchmark)"
    echo "  --models LIST            Models to compare: cnn,transformer (default: both)"
    echo "  --samples INT            Samples per class for testing (default: 100)"
    echo ""
    print_color $GREEN "EXAMPLES:"
    echo "  # Run novel species discovery on mounted data"
    echo "  docker run -v /host/data:/data -v /host/output:/output \\"
    echo "    deep-sea-edna-pipeline discover"
    echo ""
    echo "  # Train transformer model with GPU support"
    echo "  docker run --gpus all -v /host/data:/data -v /host/models:/models \\"
    echo "    deep-sea-edna-pipeline train-transformer --epochs 20"
    echo ""
    echo "  # Run benchmark comparison"
    echo "  docker run -v /host/output:/output \\"
    echo "    deep-sea-edna-pipeline benchmark --samples 200"
    echo ""
    print_color $YELLOW "VOLUME MOUNTS:"
    echo "  /data      - Input data (FASTQ files, reference databases)"
    echo "  /models    - Model files (trained models, checkpoints)"
    echo "  /output    - Output results (discoveries, reports, logs)"
    echo ""
    print_color $YELLOW "ENVIRONMENT VARIABLES:"
    echo "  PIPELINE_LOG_LEVEL      - Logging level (DEBUG, INFO, WARNING, ERROR)"
    echo "  PIPELINE_THREADS        - Number of processing threads"
    echo "  CUDA_VISIBLE_DEVICES    - GPU devices to use"
}

# Function to check dependencies
check_dependencies() {
    print_color $BLUE "🔍 Checking pipeline dependencies..."
    
    python -c "
import sys
sys.path.append('/app')

# Check core imports
try:
    import torch
    import tensorflow as tf
    import transformers
    import numpy as np
    import pandas as pd
    import sklearn
    import matplotlib
    import biopython
    print('✅ All core dependencies available')
except ImportError as e:
    print(f'❌ Missing dependency: {e}')
    sys.exit(1)

# Check pipeline modules
try:
    from src.models.cnn_classifier import create_cnn_model
    from src.models.transformer_classifier import TransformerClassifier
    from src.novel_species_discovery.main_pipeline import eDNAAnalysisPipeline
    print('✅ Pipeline modules loaded successfully')
except ImportError as e:
    print(f'❌ Pipeline module error: {e}')
    sys.exit(1)

print('🚀 Pipeline is ready!')
"
}

# Function to setup logging
setup_logging() {
    local log_level=${PIPELINE_LOG_LEVEL:-INFO}
    export PYTHONPATH="/app:$PYTHONPATH"
    
    # Create log directory
    mkdir -p /output/logs
    
    # Set log configuration
    export PIPELINE_LOG_FILE="/output/logs/pipeline_$(date +%Y%m%d_%H%M%S).log"
    
    print_color $BLUE "📋 Logging setup complete (level: $log_level)"
}

# Main command handling
main() {
    setup_logging
    
    case "${1:-help}" in
        "help"|"-h"|"--help")
            show_help
            ;;
            
        "discover")
            print_color $GREEN "🧬 Starting Novel Species Discovery Pipeline..."
            shift
            check_dependencies
            exec python /usr/local/bin/pipeline-cli discover "$@"
            ;;
            
        "train-cnn")
            print_color $GREEN "🤖 Starting CNN Training..."
            shift
            check_dependencies
            exec python /usr/local/bin/pipeline-cli train-cnn "$@"
            ;;
            
        "train-transformer")
            print_color $GREEN "🔤 Starting Transformer Training..."
            shift
            check_dependencies
            exec python /usr/local/bin/pipeline-cli train-transformer "$@"
            ;;
            
        "benchmark")
            print_color $GREEN "📊 Starting Model Benchmarking..."
            shift
            check_dependencies
            exec python /usr/local/bin/pipeline-cli benchmark "$@"
            ;;
            
        "interactive")
            print_color $GREEN "🐍 Starting Interactive Python Session..."
            check_dependencies
            export PYTHONPATH="/app:$PYTHONPATH"
            exec python -i -c "
import sys
sys.path.append('/app')
print('Deep-Sea eDNA Pipeline - Interactive Session')
print('Available modules:')
print('  from src.novel_species_discovery.main_pipeline import eDNAAnalysisPipeline')
print('  from src.models.cnn_classifier import create_cnn_model')
print('  from src.models.transformer_classifier import TransformerClassifier')
print('  from src.training.hybrid_training_pipeline import run_hybrid_training')
print('Ready for analysis!')
"
            ;;
            
        "test")
            print_color $GREEN "🧪 Running Pipeline Tests..."
            check_dependencies
            cd /app
            if [ -f "test_simple_benchmark.py" ]; then
                python test_simple_benchmark.py
            fi
            if [ -f "test_training_pipeline.py" ]; then
                python test_training_pipeline.py
            fi
            print_color $GREEN "✅ Tests completed"
            ;;
            
        "version")
            print_color $BLUE "Deep-Sea eDNA Pipeline v1.0.0"
            print_color $BLUE "Container built on $(date)"
            python --version
            ;;
            
        *)
            print_color $RED "❌ Unknown command: $1"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# Handle signals gracefully
trap 'print_color $YELLOW "📨 Received signal, shutting down gracefully..."; exit 0' SIGTERM SIGINT

# Run main function with all arguments
main "$@"