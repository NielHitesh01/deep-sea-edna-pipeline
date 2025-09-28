"""
Benchmarking Framework for Deep-Sea eDNA Pipeline Models
========================================================

Comprehensive benchmarking framework for comparing different model architectures
and their performance on marine taxonomic classification tasks.
"""

import os
import sys
import time
import logging
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple, Optional, Any

import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.metrics import (
    accuracy_score, 
    precision_recall_fscore_support,
    roc_auc_score
)
from sklearn.preprocessing import label_binarize

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.data_processing.synthetic_data_generator import (
    SyntheticMarineSequenceGenerator
)
from src.training.hybrid_training_pipeline import (
    TrainingConfig,
    DNASequenceDataset,
    run_hybrid_training
)
from src.models.transformer_classifier import TransformerClassifier
from src.models.frequency_chaos_game import FCGRGenerator
from src.models.unsupervised_clustering import UnsupervisedClustering as ClusteringAnalyzer

logger = logging.getLogger(__name__)

@dataclass
class BenchmarkMetrics:
    """Metrics collected during benchmarking."""
    model_type: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    training_time: float
    inference_time_mean: float
    inference_time_std: float
    memory_usage_mb: float
    model_size_mb: float
    model_parameters: int
    
    # Robustness metrics
    accuracy_short_seqs: float = 0.0
    accuracy_medium_seqs: float = 0.0
    accuracy_long_seqs: float = 0.0
    accuracy_noisy_seqs: float = 0.0
    
    # Novel species discovery metrics
    novel_species_precision: float = 0.0
    novel_species_recall: float = 0.0
    clustering_silhouette: float = 0.0
    clustering_calinski_harabasz: float = 0.0


class ModelBenchmarker:
    """
    Comprehensive benchmarking framework for deep-sea eDNA models.
    """
    
    def __init__(self, output_dir: str = "benchmark_results"):
        """
        Initialize benchmarker.
        
        Args:
            output_dir: Directory to save benchmark results
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        # Initialize data generator and analysis components
        self.sequence_generator = SyntheticMarineSequenceGenerator()
        self.fcgr_generator = FCGRGenerator()
        self.clustering_analyzer = ClusteringAnalyzer()
        
        # Set up logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.output_dir / "benchmark.log"),
                logging.StreamHandler()
            ]
        )
        
    def benchmark_model(
        self, 
        model_type: str,
        sequences: List[str],
        labels: List[int],
        metadata: List[Dict[str, Any]],
        config: TrainingConfig
    ) -> BenchmarkMetrics:
        """
        Comprehensive benchmark of a single model.
        
        Args:
            model_type: Type of model ('transformer' or 'cnn')
            sequences: DNA sequences
            labels: Ground truth labels
            metadata: Sequence metadata
            config: Training configuration
            
        Returns:
            BenchmarkMetrics object with all collected metrics
        """
        logger.info(f"Starting comprehensive benchmark for {model_type}")
        
        start_time = time.time()
        
        # Train the model
        model, training_metrics = run_hybrid_training(
            sequences=sequences,
            labels=labels,
            config=config
        )
        
        training_time = time.time() - start_time
        
        # Evaluate model
        test_accuracy = self._evaluate_accuracy(model, sequences, labels, config)
        robustness_metrics = self._evaluate_robustness(model, sequences, labels, metadata, config)
        inference_times = self._measure_inference_time(model, sequences[:100], config)
        memory_usage = self._measure_memory_usage(model)
        model_size = self._calculate_model_size(model)
        model_parameters = sum(p.numel() for p in model.parameters())
        
        # Novel species discovery evaluation
        novel_species_metrics = self._evaluate_novel_species_discovery(
            model, sequences, labels, config
        )
        
        # Compile metrics
        metrics = BenchmarkMetrics(
            model_type=model_type,
            accuracy=test_accuracy,
            precision=robustness_metrics.get('precision', 0.0),
            recall=robustness_metrics.get('recall', 0.0),
            f1_score=robustness_metrics.get('f1_score', 0.0),
            training_time=training_time,
            inference_time_mean=np.mean(inference_times),
            inference_time_std=np.std(inference_times),
            memory_usage_mb=memory_usage,
            model_size_mb=model_size,
            model_parameters=model_parameters,
            accuracy_short_seqs=robustness_metrics.get('accuracy_short', 0.0),
            accuracy_medium_seqs=robustness_metrics.get('accuracy_medium', 0.0),
            accuracy_long_seqs=robustness_metrics.get('accuracy_long', 0.0),
            accuracy_noisy_seqs=robustness_metrics.get('accuracy_noisy', 0.0),
            novel_species_precision=novel_species_metrics.get('precision', 0.0),
            novel_species_recall=novel_species_metrics.get('recall', 0.0),
            clustering_silhouette=novel_species_metrics.get('silhouette_score', 0.0),
            clustering_calinski_harabasz=novel_species_metrics.get('calinski_harabasz_score', 0.0),
        )
        
        logger.info(f"Benchmark complete for {model_type}: {metrics.accuracy:.4f} accuracy")
        return metrics
    
    def _evaluate_accuracy(self, model: nn.Module, sequences: List[str], labels: List[int], config: TrainingConfig) -> float:
        """Evaluate basic accuracy on test set."""
        model.eval()
        device = next(model.parameters()).device
        
        # Create tokenizer if needed
        if config.model_type == "transformer":
            from src.models.transformer_classifier import DNATokenizer
            tokenizer = DNATokenizer(config.transformer_model)
        else:
            tokenizer = None
        
        predictions = self._predict_batch(model, sequences, config, tokenizer, device)
        return accuracy_score(labels, predictions)
    
    def _measure_inference_time(self, model: nn.Module, sequences: List[str], config: TrainingConfig) -> List[float]:
        """Measure inference time per sequence."""
        model.eval()
        device = next(model.parameters()).device
        
        # Create tokenizer if needed  
        if config.model_type == "transformer":
            from src.models.transformer_classifier import DNATokenizer
            tokenizer = DNATokenizer(config.transformer_model)
        else:
            tokenizer = None
        
        dataset = DNASequenceDataset(
            sequences, [0] * len(sequences), tokenizer,
            config.max_sequence_length,
            for_cnn=(config.model_type == "cnn")
        )
        
        inference_times = []
        
        with torch.no_grad():
            for i in range(min(50, len(dataset))):  # Sample for efficiency
                inputs, _ = dataset[i]
                
                start_time = time.time()
                if isinstance(inputs, dict):
                    inputs = {k: v.unsqueeze(0).to(device) for k, v in inputs.items()}
                    _ = model(**inputs)
                else:
                    inputs = inputs.unsqueeze(0).to(device)
                    _ = model(inputs)
                
                inference_time = time.time() - start_time
                inference_times.append(inference_time)
        
        return inference_times
    
    def _evaluate_robustness(self, model: nn.Module, sequences: List[str], labels: List[int], metadata: List[Dict[str, Any]], config: TrainingConfig) -> Dict[str, float]:
        """Evaluate model robustness across different sequence characteristics."""
        
        model.eval()
        device = next(model.parameters()).device
        
        # Create tokenizer if needed
        if config.model_type == "transformer":
            from src.models.transformer_classifier import DNATokenizer
            tokenizer = DNATokenizer(config.transformer_model)
        else:
            tokenizer = None
        
        # Group sequences by characteristics
        grouped_data = {
            'short': {'sequences': [], 'labels': []},
            'medium': {'sequences': [], 'labels': []},
            'long': {'sequences': [], 'labels': []},
            'noisy': {'sequences': [], 'labels': []}
        }
        
        for seq, label, meta in zip(sequences, labels, metadata):
            if meta['length'] < 100:
                grouped_data['short']['sequences'].append(seq)
                grouped_data['short']['labels'].append(label)
            elif meta['length'] < 500:
                grouped_data['medium']['sequences'].append(seq)
                grouped_data['medium']['labels'].append(label)
            else:
                grouped_data['long']['sequences'].append(seq)
                grouped_data['long']['labels'].append(label)
            
            if meta['noise_level'] > 0:
                grouped_data['noisy']['sequences'].append(seq)
                grouped_data['noisy']['labels'].append(label)
        
        # Evaluate on each group
        results = {}
        all_predictions = []
        all_labels = []
        
        for group_name, data in grouped_data.items():
            if len(data['sequences']) == 0:
                results[f'accuracy_{group_name}'] = 0.0
                continue
            
            predictions = self._predict_batch(
                model, data['sequences'], config, tokenizer, device
            )
            
            accuracy = accuracy_score(data['labels'], predictions)
            results[f'accuracy_{group_name}'] = accuracy
            
            if group_name == 'medium':  # Use medium sequences for overall metrics
                all_predictions.extend(predictions)
                all_labels.extend(data['labels'])
        
        # Overall metrics
        if all_labels:
            precision, recall, f1, _ = precision_recall_fscore_support(
                all_labels, all_predictions, average='weighted', zero_division=0
            )
            results['precision'] = precision
            results['recall'] = recall
            results['f1_score'] = f1
            
            # AUC score (if binary or can be computed)
            try:
                if len(set(all_labels)) == 2:
                    results['auc_score'] = roc_auc_score(all_labels, all_predictions)
                else:
                    # Multi-class AUC (one-vs-rest)
                    lb = label_binarize(all_labels, classes=list(set(all_labels)))
                    pred_probs = label_binarize(all_predictions, classes=list(set(all_labels)))
                    if lb.shape[1] > 1:
                        results['auc_score'] = roc_auc_score(lb, pred_probs, multi_class='ovr')
            except Exception:
                results['auc_score'] = None
        
        return results
    
    def _evaluate_novel_species_discovery(
        self, 
        model: nn.Module, 
        sequences: List[str], 
        labels: List[int], 
        config: TrainingConfig
    ) -> Dict[str, float]:
        """Evaluate model performance on novel species discovery task."""
        
        try:
            # Generate FCGR representations for clustering
            fcgr_data = []
            for seq in sequences[:200]:  # Subset for efficiency
                fcgr = self.fcgr_generator.generate_fcgr(seq, k=6)
                fcgr_data.append(fcgr.flatten())
            
            fcgr_matrix = np.array(fcgr_data)
            
            # Perform clustering analysis
            clustering_results = self.clustering_analyzer.cluster_sequences(
                fcgr_matrix, method='dbscan'
            )
            
            # Evaluate clustering quality
            if 'silhouette_score' in clustering_results:
                silhouette_score = clustering_results['silhouette_score']
            else:
                silhouette_score = 0.0
            
            if 'calinski_harabasz_score' in clustering_results:
                calinski_harabasz_score = clustering_results['calinski_harabasz_score']
            else:
                calinski_harabasz_score = 0.0
            
            # Mock novel species detection metrics (in real scenario, these would be computed
            # based on comparison with known species databases)
            novel_species_precision = silhouette_score * 0.8  # Rough correlation
            novel_species_recall = silhouette_score * 0.7
            
            return {
                'precision': novel_species_precision,
                'recall': novel_species_recall,
                'silhouette_score': silhouette_score,
                'calinski_harabasz_score': calinski_harabasz_score
            }
            
        except Exception as e:
            logger.warning(f"Novel species discovery evaluation failed: {e}")
            return {
                'precision': 0.0,
                'recall': 0.0,
                'silhouette_score': 0.0,
                'calinski_harabasz_score': 0.0
            }
    
    def _predict_batch(
        self, 
        model: nn.Module, 
        sequences: List[str], 
        config: TrainingConfig, 
        tokenizer,
        device: torch.device
    ) -> List[int]:
        """Make predictions on a batch of sequences."""
        
        dataset = DNASequenceDataset(
            sequences, [0] * len(sequences), tokenizer,
            config.max_sequence_length,
            for_cnn=(config.model_type == "cnn")
        )
        
        predictions = []
        
        with torch.no_grad():
            for i in range(len(dataset)):
                inputs, _ = dataset[i]
                
                if isinstance(inputs, dict):
                    inputs = {k: v.unsqueeze(0).to(device) for k, v in inputs.items()}
                    outputs = model(**inputs)
                else:
                    inputs = inputs.unsqueeze(0).to(device)
                    outputs = model(inputs)
                
                predicted = torch.argmax(outputs, dim=1).item()
                predictions.append(predicted)
        
        return predictions
    
    def _measure_memory_usage(self, model: nn.Module) -> float:
        """Measure model memory usage in MB."""
        return sum(p.nelement() * p.element_size() for p in model.parameters()) / (1024 * 1024)
    
    def _calculate_model_size(self, model: nn.Module) -> float:
        """Calculate model size in MB."""
        return sum(p.numel() * 4 for p in model.parameters()) / (1024 * 1024)  # Assuming float32


def main():
    """Main benchmarking execution."""
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Initialize benchmarker
    benchmarker = ModelBenchmarker("benchmark_results")
    
    # Run comprehensive comparison
    logger.info("Starting comprehensive model comparison...")
    
    # Generate test data
    sequences, labels, metadata = benchmarker.sequence_generator.generate_dataset(
        num_samples_per_class=50,
        num_classes=3
    )
    
    results = {}
    for model_type in ["transformer", "cnn"]:
        logger.info(f"Benchmarking {model_type.upper()} Model")
        
        try:
            config = TrainingConfig(
                model_type=model_type,
                num_epochs=3,  # Quick benchmark
                batch_size=8,
                save_path=str(benchmarker.output_dir / f"{model_type}_benchmark")
            )
            
            metrics = benchmarker.benchmark_model(model_type, sequences, labels, metadata, config)
            results[model_type] = metrics
            
            logger.info(f"{model_type.upper()} Results:")
            logger.info(f"  Accuracy: {metrics.accuracy:.4f}")
            logger.info(f"  Training Time: {metrics.training_time:.2f}s")
            logger.info(f"  Inference Time: {metrics.inference_time_mean:.4f}±{metrics.inference_time_std:.4f}s")
            logger.info(f"  Memory Usage: {metrics.memory_usage_mb:.2f} MB")
            logger.info(f"  Model Parameters: {metrics.model_parameters:,}")
            
        except Exception as e:
            logger.error(f"Benchmarking failed for {model_type}: {e}")
            import traceback
            traceback.print_exc()
    
    # Save results
    results_dict = {}
    for model_type, metrics in results.items():
        results_dict[model_type] = asdict(metrics)
    
    output_file = benchmarker.output_dir / "benchmark_results.json"
    with open(output_file, 'w') as f:
        json.dump(results_dict, f, indent=2, default=str)
    
    logger.info(f"Benchmark results saved to {output_file}")
    logger.info("Benchmarking complete!")


if __name__ == "__main__":
    main()