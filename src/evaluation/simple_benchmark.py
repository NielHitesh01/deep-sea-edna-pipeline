"""
Simplified Benchmarking Framework for Deep-Sea eDNA Pipeline

This module provides basic performance comparison between CNN and Transformer models
for novel species discovery, focusing on accuracy and training time.
"""

import os
import sys
import time
import json
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import numpy as np

# Add project root to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.training.hybrid_training_pipeline import HybridTrainer, TrainingConfig, run_hybrid_training

logger = logging.getLogger(__name__)

@dataclass
class SimpleBenchmarkMetrics:
    """Basic metrics for model performance comparison."""
    model_type: str
    accuracy: float
    training_time: float
    parameters: int
    
    # Additional metrics for comprehensive comparison
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0


class SimpleSequenceGenerator:
    """Generate synthetic DNA sequences for benchmarking."""
    
    def __init__(self, random_seed: int = 42):
        self.random_seed = random_seed
        np.random.seed(random_seed)
    
    def generate_dataset(self, num_samples_per_class: int = 100, num_classes: int = 3) -> Tuple[List[str], List[int]]:
        """Generate a basic dataset for benchmarking."""
        sequences = []
        labels = []
        
        for class_id in range(num_classes):
            # Different patterns for each class
            if class_id == 0:
                base_pattern = "ATCGATCG"
            elif class_id == 1:
                base_pattern = "GCTAGCTA"
            else:
                base_pattern = "TTAAGGCC"
            
            for _ in range(num_samples_per_class):
                # Create sequence with repeats and some variation
                length = np.random.randint(100, 300)
                sequence = ""
                
                while len(sequence) < length:
                    sequence += base_pattern
                    # Add some random nucleotides
                    if np.random.random() < 0.1:
                        sequence += np.random.choice(['A', 'T', 'C', 'G'])
                
                sequences.append(sequence[:length])
                labels.append(class_id)
        
        return sequences, labels


class SimpleBenchmarker:
    """Basic benchmarking for DNA classification models."""
    
    def __init__(self, output_dir: str = "benchmark_results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.generator = SimpleSequenceGenerator()
        
        logging.basicConfig(level=logging.INFO)
        logger.info(f"SimpleBenchmarker initialized with output directory: {output_dir}")
    
    def benchmark_model(self, model_type: str, sequences: List[str], labels: List[int]) -> SimpleBenchmarkMetrics:
        """Benchmark a single model type."""
        
        logger.info(f"Benchmarking {model_type.upper()} model...")
        
        # Configuration for quick testing
        config = TrainingConfig(
            model_type=model_type,
            num_epochs=2,  # Quick test
            batch_size=8,
            save_path=str(self.output_dir / f"{model_type}_test_model")
        )
        
        # Training with timing
        start_time = time.time()
        try:
            results = run_hybrid_training(sequences, labels, config)
            training_time = time.time() - start_time
            accuracy = results['test_accuracy']
            
            # Load model to get parameter count
            trainer = HybridTrainer(config)
            num_classes = len(set(labels))
            model = trainer.load_model(results['model_path'], num_classes)
            parameters = sum(p.numel() for p in model.parameters())
            
        except Exception as e:
            logger.error(f"Benchmarking failed for {model_type}: {e}")
            return SimpleBenchmarkMetrics(
                model_type=model_type,
                accuracy=0.0,
                training_time=0.0,
                parameters=0
            )
        
        return SimpleBenchmarkMetrics(
            model_type=model_type,
            accuracy=accuracy,
            training_time=training_time,
            parameters=parameters
        )
    
    def compare_models(self, model_types: List[str] = ["transformer", "cnn"], 
                      num_samples_per_class: int = 50, num_classes: int = 3) -> Dict[str, SimpleBenchmarkMetrics]:
        """Compare multiple models."""
        
        logger.info(f"Generating dataset: {num_samples_per_class} samples per class, {num_classes} classes")
        sequences, labels = self.generator.generate_dataset(num_samples_per_class, num_classes)
        logger.info(f"Generated {len(sequences)} sequences")
        
        results = {}
        
        for model_type in model_types:
            try:
                metrics = self.benchmark_model(model_type, sequences, labels)
                results[model_type] = metrics
                
                logger.info(f"{model_type.upper()} Results:")
                logger.info(f"  Accuracy: {metrics.accuracy:.4f}")
                logger.info(f"  Training Time: {metrics.training_time:.2f}s")
                logger.info(f"  Parameters: {metrics.parameters:,}")
                
            except Exception as e:
                logger.error(f"Failed to benchmark {model_type}: {e}")
        
        # Save results
        self._save_results(results)
        return results
    
    def _save_results(self, results: Dict[str, SimpleBenchmarkMetrics]):
        """Save benchmark results."""
        results_dict = {}
        for model_type, metrics in results.items():
            results_dict[model_type] = asdict(metrics)
        
        output_file = self.output_dir / "simple_benchmark_results.json"
        with open(output_file, 'w') as f:
            json.dump(results_dict, f, indent=2)
        
        logger.info(f"Results saved to {output_file}")
        
        # Create simple comparison report
        report_file = self.output_dir / "simple_benchmark_report.md"
        with open(report_file, 'w') as f:
            f.write("# Deep-Sea eDNA Pipeline: Simple Model Comparison\\n\\n")
            
            if len(results) >= 2:
                best_accuracy = max(results.items(), key=lambda x: x[1].accuracy)
                fastest_training = min(results.items(), key=lambda x: x[1].training_time)
                
                f.write(f"- **Highest Accuracy**: {best_accuracy[0].upper()} ({best_accuracy[1].accuracy:.4f})\\n")
                f.write(f"- **Fastest Training**: {fastest_training[0].upper()} ({fastest_training[1].training_time:.2f}s)\\n\\n")
            
            f.write("## Results Summary\\n\\n")
            f.write("| Model | Accuracy | Training Time (s) | Parameters |\\n")
            f.write("|-------|----------|------------------|------------|\\n")
            
            for model_type, metrics in results.items():
                f.write(f"| {model_type.upper()} | {metrics.accuracy:.4f} | "
                       f"{metrics.training_time:.2f} | {metrics.parameters:,} |\\n")
        
        logger.info(f"Report saved to {report_file}")


def main():
    """Main benchmarking execution."""
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Initialize benchmarker
    benchmarker = SimpleBenchmarker("simple_benchmark_results")
    
    # Run comparison
    logger.info("Starting simple model comparison...")
    
    results = benchmarker.compare_models(
        model_types=["transformer", "cnn"],
        num_samples_per_class=20,  # Very small for quick demo
        num_classes=2
    )
    
    # Print summary
    logger.info("\\n" + "="*60)
    logger.info("SIMPLE BENCHMARK SUMMARY")
    logger.info("="*60)
    
    for model_type, metrics in results.items():
        logger.info(f"\\n{model_type.upper()} Model:")
        logger.info(f"  Accuracy: {metrics.accuracy:.4f}")
        logger.info(f"  Training Time: {metrics.training_time:.2f}s")
        logger.info(f"  Parameters: {metrics.parameters:,}")
    
    logger.info("\\nBenchmarking complete!")


if __name__ == "__main__":
    main()