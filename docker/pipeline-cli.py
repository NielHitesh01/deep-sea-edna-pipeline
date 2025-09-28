#!/usr/bin/env python3
"""
Deep-Sea eDNA Pipeline - Container CLI Interface

This script provides command-line interfaces for running different pipeline
components within the Docker container.
"""

import os
import sys
import argparse
import logging
import json
from pathlib import Path
from typing import List, Dict, Any

# Add pipeline to Python path
sys.path.insert(0, '/app')

def setup_logging(log_level: str = "INFO"):
    """Setup logging configuration."""
    log_file = os.environ.get('PIPELINE_LOG_FILE', '/output/logs/pipeline.log')
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

def discover_command(args):
    """Run novel species discovery pipeline."""
    print("🧬 Running Novel Species Discovery Pipeline")
    
    try:
        from src.models.novel_species_discovery import NovelSpeciesDiscovery
        from src.models.frequency_chaos_game import FCGRGenerator
        from src.models.unsupervised_clustering import UnsupervisedClustering as ClusteringAnalyzer
        
        # Initialize components
        pipeline = NovelSpeciesDiscovery(
            k=6,
            fcgr_resolution=128,
            clustering_algorithm='dbscan'
        )
        
        # Check input directory
        input_dir = Path(args.input_dir)
        if not input_dir.exists():
            print(f"❌ Input directory not found: {input_dir}")
            return 1
        
        # Find FASTQ files
        fastq_files = list(input_dir.glob("*.fastq")) + list(input_dir.glob("*.fq"))
        if not fastq_files:
            print(f"❌ No FASTQ files found in {input_dir}")
            return 1
        
        print(f"📁 Found {len(fastq_files)} FASTQ files")
        
        # Setup output directory
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Run discovery for each file
        results = {}
        for fastq_file in fastq_files:
            print(f"🔬 Processing: {fastq_file.name}")
            
            try:
                result = pipeline.run_analysis(
                    str(fastq_file),
                    k_size=args.k_size,
                    clustering_method=args.clustering,
                    min_samples=args.min_samples,
                    output_dir=str(output_dir / fastq_file.stem)
                )
                results[fastq_file.name] = result
                print(f"✅ Completed: {fastq_file.name}")
                
            except Exception as e:
                print(f"❌ Error processing {fastq_file.name}: {e}")
                results[fastq_file.name] = {"error": str(e)}
        
        # Save summary results
        summary_file = output_dir / "discovery_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"📋 Summary saved to: {summary_file}")
        print("🎉 Novel species discovery completed!")
        
        return 0
        
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        return 1

def train_cnn_command(args):
    """Train CNN model."""
    print("🤖 Training CNN Model")
    
    try:
        from src.training.hybrid_training_pipeline import TrainingConfig, run_hybrid_training
        import numpy as np
        
        # Setup training configuration
        config = TrainingConfig(
            model_type="cnn",
            num_epochs=args.epochs,
            batch_size=args.batch_size,
            learning_rate=args.learning_rate,
            save_path=str(Path(args.model_output) / "cnn_model")
        )
        
        # Generate training data (in production, load from args.data_dir)
        print("📚 Preparing training data...")
        sequences = []
        labels = []
        
        # Simple synthetic data for demonstration
        for class_id in range(3):
            base_seq = ["ATCGATCG", "GCTAGCTA", "TTAAGGCC"][class_id] * 20
            for i in range(100):  # 100 samples per class
                seq = base_seq + str(np.random.randint(1000, 9999))
                sequences.append(seq)
                labels.append(class_id)
        
        print(f"📊 Training data: {len(sequences)} sequences, {len(set(labels))} classes")
        
        # Run training
        results = run_hybrid_training(sequences, labels, config)
        
        print(f"✅ Training completed!")
        print(f"📈 Final accuracy: {results['test_accuracy']:.4f}")
        print(f"💾 Model saved to: {results['model_path']}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Training error: {e}")
        import traceback
        traceback.print_exc()
        return 1

def train_transformer_command(args):
    """Train transformer model."""
    print("🔤 Training Transformer Model")
    
    try:
        from src.training.hybrid_training_pipeline import TrainingConfig, run_hybrid_training
        import numpy as np
        
        # Setup training configuration
        config = TrainingConfig(
            model_type="transformer",
            transformer_model="dnabert2",
            num_epochs=args.epochs,
            batch_size=args.batch_size,
            learning_rate=args.learning_rate,
            save_path=str(Path(args.model_output) / "transformer_model"),
            use_mixed_precision=True
        )
        
        # Generate training data (in production, load from args.data_dir)
        print("📚 Preparing training data...")
        sequences = []
        labels = []
        
        # More realistic DNA sequences for transformer training
        for class_id in range(3):
            base_patterns = [
                "ATCGATCGATCGATCG",
                "GCTAGCTAGCTAGCTA", 
                "TTAAGGCCTTAAGGCC"
            ]
            
            for i in range(50):  # 50 samples per class (smaller for transformer demo)
                # Create longer, more realistic sequences
                seq = ""
                for _ in range(10):
                    seq += base_patterns[class_id]
                    # Add some variation
                    if np.random.random() < 0.1:
                        seq += ''.join(np.random.choice(['A', 'T', 'C', 'G'], size=5))
                
                sequences.append(seq[:300])  # Limit to 300bp
                labels.append(class_id)
        
        print(f"📊 Training data: {len(sequences)} sequences, {len(set(labels))} classes")
        print(f"🧠 Using model: {config.transformer_model}")
        
        # Run training
        results = run_hybrid_training(sequences, labels, config)
        
        print(f"✅ Training completed!")
        print(f"📈 Final accuracy: {results['test_accuracy']:.4f}")
        print(f"💾 Model saved to: {results['model_path']}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Training error: {e}")
        import traceback
        traceback.print_exc()
        return 1

def benchmark_command(args):
    """Run model benchmarking."""
    print("📊 Running Model Benchmarking")
    
    try:
        from src.evaluation.simple_benchmark import SimpleBenchmarker
        
        # Setup benchmarker
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        benchmarker = SimpleBenchmarker(str(output_dir))
        
        # Parse models to compare
        models = args.models.split(',') if args.models else ["transformer", "cnn"]
        models = [m.strip() for m in models]
        
        print(f"🔬 Comparing models: {', '.join(models)}")
        print(f"📊 Samples per class: {args.samples}")
        
        # Run benchmarking
        results = benchmarker.compare_models(
            model_types=models,
            num_samples_per_class=args.samples,
            num_classes=3
        )
        
        print(f"✅ Benchmarking completed!")
        
        # Display results
        for model_type, metrics in results.items():
            print(f"\n📈 {model_type.upper()} Results:")
            print(f"   Accuracy: {metrics.accuracy:.4f}")
            print(f"   Training Time: {metrics.training_time:.2f}s")
            print(f"   Parameters: {metrics.parameters:,}")
        
        print(f"\n📋 Detailed results saved to: {output_dir}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Benchmarking error: {e}")
        import traceback
        traceback.print_exc()
        return 1

def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(
        description="Deep-Sea eDNA Pipeline - Container CLI",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Discover command
    discover_parser = subparsers.add_parser('discover', help='Run novel species discovery')
    discover_parser.add_argument('--input-dir', default='/data/input',
                                help='Input directory with FASTQ files')
    discover_parser.add_argument('--output-dir', default='/output',
                                help='Output directory for results')
    discover_parser.add_argument('--reference-db', default='/data/reference.fasta',
                                help='Reference database file')
    discover_parser.add_argument('--k-size', type=int, default=6,
                                help='K-mer size for FCGR analysis')
    discover_parser.add_argument('--clustering', choices=['dbscan', 'hierarchical'],
                                default='dbscan', help='Clustering method')
    discover_parser.add_argument('--min-samples', type=int, default=5,
                                help='Minimum samples for clustering')
    
    # Train CNN command
    train_cnn_parser = subparsers.add_parser('train-cnn', help='Train CNN model')
    train_cnn_parser.add_argument('--data-dir', default='/data/training',
                                 help='Training data directory')
    train_cnn_parser.add_argument('--model-output', default='/models',
                                 help='Model output directory')
    train_cnn_parser.add_argument('--epochs', type=int, default=10,
                                 help='Number of training epochs')
    train_cnn_parser.add_argument('--batch-size', type=int, default=16,
                                 help='Batch size for training')
    train_cnn_parser.add_argument('--learning-rate', type=float, default=0.001,
                                 help='Learning rate')
    
    # Train transformer command
    train_transformer_parser = subparsers.add_parser('train-transformer', 
                                                    help='Train transformer model')
    train_transformer_parser.add_argument('--data-dir', default='/data/training',
                                         help='Training data directory')
    train_transformer_parser.add_argument('--model-output', default='/models',
                                         help='Model output directory')
    train_transformer_parser.add_argument('--epochs', type=int, default=5,
                                         help='Number of training epochs')
    train_transformer_parser.add_argument('--batch-size', type=int, default=8,
                                         help='Batch size for training')
    train_transformer_parser.add_argument('--learning-rate', type=float, default=2e-5,
                                         help='Learning rate')
    
    # Benchmark command
    benchmark_parser = subparsers.add_parser('benchmark', help='Run model benchmarking')
    benchmark_parser.add_argument('--output-dir', default='/output/benchmark',
                                 help='Benchmark results directory')
    benchmark_parser.add_argument('--models', default='cnn,transformer',
                                 help='Comma-separated list of models to compare')
    benchmark_parser.add_argument('--samples', type=int, default=100,
                                 help='Samples per class for testing')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Setup logging
    setup_logging(os.environ.get('PIPELINE_LOG_LEVEL', 'INFO'))
    
    # Route to appropriate command
    if args.command == 'discover':
        return discover_command(args)
    elif args.command == 'train-cnn':
        return train_cnn_command(args)
    elif args.command == 'train-transformer':
        return train_transformer_command(args)
    elif args.command == 'benchmark':
        return benchmark_command(args)
    else:
        print(f"❌ Unknown command: {args.command}")
        return 1

if __name__ == '__main__':
    sys.exit(main())