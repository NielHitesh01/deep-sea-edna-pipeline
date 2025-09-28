"""
GPU-Optimized Training Pipeline for Deep-Sea eDNA Analysis
=========================================================

This module integrates GPU acceleration with the existing eDNA pipeline,
providing optimized training workflows for CNN and Transformer models
with automatic performance monitoring and benchmarking.

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import sys
import os
from pathlib import Path
import numpy as np
import tensorflow as tf
import time
from typing import Optional, Dict, Any, List, Tuple

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from optimization.gpu_acceleration import GPUAccelerator, create_gpu_optimized_cnn_model
    from optimization.performance_benchmark import PerformanceBenchmark
    from models.cnn_classifier import create_cnn_model
    from models.frequency_chaos_game import FCGRGenerator
    from data_processing.sequence_processor import SequenceProcessor
except ImportError as e:
    print(f"⚠️  Import warning: {e}")
    print("Some modules may not be available - using fallback implementations")

class GPUOptimizedTrainingPipeline:
    """GPU-optimized training pipeline for eDNA analysis"""
    
    def __init__(self, enable_gpu: bool = True, enable_benchmarking: bool = True):
        self.enable_gpu = enable_gpu
        self.enable_benchmarking = enable_benchmarking
        
        # Initialize GPU acceleration
        self.gpu_accelerator = GPUAccelerator() if enable_gpu else None
        
        # Initialize performance benchmarking
        self.benchmark = PerformanceBenchmark() if enable_benchmarking else None
        
        # Pipeline components
        self.fcgr_generator = None
        self.sequence_processor = None
        
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize pipeline components"""
        try:
            # Initialize FCGR generator
            self.fcgr_generator = FCGRGenerator(k=4, resolution=64)
            print("✅ FCGR generator initialized")
            
            # Initialize sequence processor
            self.sequence_processor = SequenceProcessor()
            print("✅ Sequence processor initialized")
            
        except Exception as e:
            print(f"⚠️  Component initialization warning: {e}")
    
    def prepare_training_data(self, sequences: List[str], labels: List[int], 
                            use_fcgr: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data with optional FCGR transformation"""
        
        if self.benchmark:
            self.benchmark.start_benchmark("Data_Preparation", "Converting sequences to training format")
        
        try:
            if use_fcgr and self.fcgr_generator:
                print("🔄 Converting sequences to FCGR representations...")
                
                # Convert sequences to FCGR matrices
                fcgr_matrices = []
                for i, seq in enumerate(sequences):
                    if i % 100 == 0:
                        print(f"   Processed {i}/{len(sequences)} sequences")
                    
                    # Generate FCGR
                    fcgr_matrix = self.fcgr_generator.generate_fcgr(seq)
                    fcgr_matrices.append(fcgr_matrix.flatten())  # Flatten for CNN input
                
                X = np.array(fcgr_matrices)
                print(f"✅ FCGR conversion complete. Shape: {X.shape}")
                
            else:
                print("🔄 Using direct sequence encoding...")
                # Simple one-hot encoding fallback
                max_length = min(1000, max(len(seq) for seq in sequences))
                X = np.zeros((len(sequences), max_length, 4))
                
                base_to_index = {'A': 0, 'T': 1, 'G': 2, 'C': 3}
                
                for i, seq in enumerate(sequences):
                    for j, base in enumerate(seq[:max_length]):
                        if base in base_to_index:
                            X[i, j, base_to_index[base]] = 1
                
                # Reshape for CNN
                X = X.reshape(X.shape[0], -1)
            
            y = np.array(labels)
            
            if self.benchmark:
                self.benchmark.record_metric(0, "data_samples", len(sequences))
                self.benchmark.record_metric(0, "feature_dimension", X.shape[1])
                self.benchmark.end_benchmark()
            
            return X, y
            
        except Exception as e:
            print(f"❌ Data preparation failed: {e}")
            if self.benchmark:
                self.benchmark.end_benchmark()
            raise
    
    def train_cnn_model(self, X: np.ndarray, y: np.ndarray, 
                       validation_split: float = 0.2,
                       epochs: int = 50,
                       verbose: bool = True) -> tf.keras.Model:
        """Train CNN model with GPU acceleration"""
        
        device_name = "GPU" if (self.gpu_accelerator and self.gpu_accelerator.tf_gpu_available) else "CPU"
        benchmark_name = f"CNN_Training_{device_name}"
        
        if self.benchmark:
            self.benchmark.start_benchmark(benchmark_name, f"CNN training on {device_name}")
        
        try:
            # Determine input shape and number of classes
            input_shape = (X.shape[1], 1) if len(X.shape) == 2 else X.shape[1:]
            num_classes = len(np.unique(y))
            
            print(f"🏗️  Building CNN model...")
            print(f"   Input shape: {input_shape}")
            print(f"   Number of classes: {num_classes}")
            print(f"   Training device: {device_name}")
            
            # Create GPU-optimized model if available
            if self.gpu_accelerator and self.gpu_accelerator.tf_gpu_available:
                model = create_gpu_optimized_cnn_model(input_shape, num_classes, self.gpu_accelerator)
                batch_size = self.gpu_accelerator.get_optimal_batch_size("cnn", input_shape[0])
            else:
                # Fallback to regular CNN model
                model = create_cnn_model(input_shape, num_classes)
                batch_size = 32
            
            print(f"   Optimal batch size: {batch_size}")
            
            # Reshape data if needed
            if len(X.shape) == 2:
                X = X.reshape(X.shape[0], X.shape[1], 1)
            
            # Custom callback for performance monitoring
            class BenchmarkCallback(tf.keras.callbacks.Callback):
                def __init__(self, benchmark_instance):
                    super().__init__()
                    self.benchmark = benchmark_instance
                
                def on_epoch_end(self, epoch, logs=None):
                    if self.benchmark and logs:
                        self.benchmark.record_metric(epoch, "loss", logs.get("loss", 0))
                        self.benchmark.record_metric(epoch, "accuracy", logs.get("accuracy", 0))
                        if "val_loss" in logs:
                            self.benchmark.record_metric(epoch, "val_loss", logs.get("val_loss", 0))
                        if "val_accuracy" in logs:
                            self.benchmark.record_metric(epoch, "val_accuracy", logs.get("val_accuracy", 0))
            
            callbacks = []
            if self.benchmark:
                callbacks.append(BenchmarkCallback(self.benchmark))
            
            # Add early stopping and learning rate reduction
            callbacks.extend([
                tf.keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
                tf.keras.callbacks.ReduceLROnPlateau(patience=5, factor=0.5),
            ])
            
            # Train the model
            print(f"🚀 Starting training for {epochs} epochs...")
            start_time = time.time()
            
            history = model.fit(
                X, y,
                batch_size=batch_size,
                epochs=epochs,
                validation_split=validation_split,
                callbacks=callbacks,
                verbose=1 if verbose else 0
            )
            
            training_time = time.time() - start_time
            
            print(f"✅ Training completed in {training_time:.2f} seconds ({training_time/60:.2f} minutes)")
            
            # Final performance metrics
            if self.benchmark:
                final_loss = history.history['loss'][-1]
                final_accuracy = history.history['accuracy'][-1]
                
                self.benchmark.record_metric(epochs-1, "final_loss", final_loss)
                self.benchmark.record_metric(epochs-1, "final_accuracy", final_accuracy)
                self.benchmark.record_metric(epochs-1, "total_training_time", training_time)
                
                self.benchmark.end_benchmark()
            
            return model
            
        except Exception as e:
            print(f"❌ CNN training failed: {e}")
            if self.benchmark:
                self.benchmark.end_benchmark()
            raise
    
    def run_performance_comparison(self, sequences: List[str], labels: List[int], 
                                 epochs: int = 10) -> Dict[str, Any]:
        """Run performance comparison between CPU and GPU training"""
        
        print("🏁 Starting GPU vs CPU Performance Comparison")
        print("=" * 60)
        
        # Prepare data once
        X, y = self.prepare_training_data(sequences, labels)
        print(f"📊 Training data shape: {X.shape}")
        print(f"📊 Number of classes: {len(np.unique(y))}")
        
        results = {}
        
        # Test CPU training
        print("\n1️⃣ Testing CPU Training...")
        try:
            # Temporarily disable GPU for CPU test
            if self.gpu_accelerator:
                original_gpu_state = self.gpu_accelerator.tf_gpu_available
                self.gpu_accelerator.tf_gpu_available = False
            
            cpu_model = self.train_cnn_model(X, y, epochs=epochs, verbose=False)
            results["cpu_training"] = "success"
            
            # Restore GPU state
            if self.gpu_accelerator:
                self.gpu_accelerator.tf_gpu_available = original_gpu_state
                
        except Exception as e:
            print(f"❌ CPU training failed: {e}")
            results["cpu_training"] = f"failed: {e}"
        
        # Test GPU training (if available)
        if self.gpu_accelerator and self.gpu_accelerator.tf_gpu_available:
            print("\n2️⃣ Testing GPU Training...")
            try:
                gpu_model = self.train_cnn_model(X, y, epochs=epochs, verbose=False)
                results["gpu_training"] = "success"
            except Exception as e:
                print(f"❌ GPU training failed: {e}")
                results["gpu_training"] = f"failed: {e}"
        else:
            print("\n⚠️  GPU not available - skipping GPU training test")
            results["gpu_training"] = "gpu_not_available"
        
        # Generate comparison report if benchmarking is enabled
        if self.benchmark and len(self.benchmark.benchmarks) >= 2:
            print("\n📊 Generating Performance Comparison...")
            
            benchmark_names = [b["name"] for b in self.benchmark.benchmarks[-2:]]  # Last 2 benchmarks
            comparison = self.benchmark.compare_benchmarks(benchmark_names)
            results["performance_comparison"] = comparison
            
            # Print summary
            if comparison and "speed_improvements" in comparison:
                for name, improvement in comparison["speed_improvements"].items():
                    speedup = improvement.get("speedup_factor", 1)
                    percent_improvement = improvement.get("improvement_percent", 0)
                    print(f"🚀 {name}: {speedup:.2f}x speedup ({percent_improvement:.1f}% improvement)")
            
            # Print recommendations
            for rec in comparison.get("recommendations", []):
                print(f"💡 {rec}")
        
        return results
    
    def save_models_and_reports(self, model: tf.keras.Model, save_dir: Path = None):
        """Save trained models and performance reports"""
        
        if save_dir is None:
            save_dir = Path("gpu_optimization_results")
        save_dir.mkdir(exist_ok=True)
        
        try:
            # Save model
            model_path = save_dir / "gpu_optimized_cnn_model.keras"
            model.save(str(model_path))
            print(f"💾 Model saved: {model_path}")
            
            # Save performance benchmarks
            if self.benchmark:
                benchmark_path = save_dir / "performance_benchmarks.json"
                self.benchmark.export_benchmarks(benchmark_path)
                
                # Generate and save performance report
                report = self.benchmark.generate_performance_report()
                report_path = save_dir / "performance_report.md"
                with open(report_path, 'w') as f:
                    f.write(report)
                print(f"📊 Performance report saved: {report_path}")
                
                # Create performance visualizations for each benchmark
                for benchmark in self.benchmark.benchmarks:
                    viz_path = save_dir / f"performance_{benchmark['name']}.png"
                    self.benchmark.visualize_performance(benchmark['name'], viz_path)
        
        except Exception as e:
            print(f"⚠️  Error saving results: {e}")

def demo_gpu_optimization():
    """Demonstration of GPU optimization capabilities"""
    
    print("🌊 Deep-Sea eDNA Pipeline - GPU Optimization Demo")
    print("=" * 60)
    
    # Generate synthetic eDNA data for demonstration
    np.random.seed(42)
    n_samples = 1000
    
    # Generate synthetic DNA sequences
    bases = ['A', 'T', 'G', 'C']
    sequences = []
    labels = []
    
    for i in range(n_samples):
        # Generate sequence of random length
        seq_length = np.random.randint(200, 800)
        sequence = ''.join(np.random.choice(bases, seq_length))
        sequences.append(sequence)
        
        # Generate synthetic labels (5 classes representing different taxa)
        labels.append(np.random.randint(0, 5))
    
    print(f"📊 Generated {n_samples} synthetic eDNA sequences")
    print(f"📊 Sequence lengths: {min(len(s) for s in sequences)}-{max(len(s) for s in sequences)} bp")
    print(f"📊 Number of classes: {len(set(labels))}")
    
    # Initialize GPU-optimized pipeline
    pipeline = GPUOptimizedTrainingPipeline(enable_gpu=True, enable_benchmarking=True)
    
    # Run performance comparison
    results = pipeline.run_performance_comparison(sequences, labels, epochs=5)
    
    # Display final results
    print("\n" + "=" * 60)
    print("🎉 GPU Optimization Demo Complete!")
    print("=" * 60)
    
    for test_type, result in results.items():
        if test_type == "performance_comparison":
            continue
        status = "✅" if result == "success" else "❌" if "failed" in result else "⚠️"
        print(f"{status} {test_type.replace('_', ' ').title()}: {result}")
    
    return pipeline, results

if __name__ == "__main__":
    # Run the GPU optimization demo
    try:
        demo_pipeline, demo_results = demo_gpu_optimization()
        print("\n🚀 Demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()