"""
Performance Monitoring and Benchmarking for GPU Acceleration
===========================================================

This module provides comprehensive performance monitoring and benchmarking
capabilities to measure the speed improvements from GPU acceleration.

Features:
- Real-time performance monitoring during training
- Comparative benchmarks between CPU and GPU
- Memory usage tracking
- Training time optimization analysis

Author: CMLRE Deep-Sea eDNA Pipeline  
Date: September 2025
"""

import time
import psutil
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json
from datetime import datetime
import tensorflow as tf
import torch

class PerformanceBenchmark:
    """Performance benchmarking and monitoring for GPU acceleration"""
    
    def __init__(self):
        self.benchmarks = []
        self.current_benchmark = None
        self.start_time = None
        
    def start_benchmark(self, name: str, description: str = "", device: str = "auto") -> Dict[str, Any]:
        """Start a new performance benchmark"""
        
        benchmark = {
            "name": name,
            "description": description,
            "device": device,
            "start_time": time.time(),
            "start_datetime": datetime.now().isoformat(),
            "cpu_percent_start": psutil.cpu_percent(),
            "memory_start_mb": psutil.virtual_memory().used / 1024 / 1024,
            "metrics": []
        }
        
        # Add GPU memory info if available
        if torch.cuda.is_available():
            benchmark["gpu_memory_start_mb"] = torch.cuda.memory_allocated() / 1024 / 1024
            benchmark["gpu_memory_reserved_start_mb"] = torch.cuda.memory_reserved() / 1024 / 1024
        
        self.current_benchmark = benchmark
        self.start_time = time.time()
        
        print(f"🚀 Starting benchmark: {name}")
        if description:
            print(f"📝 Description: {description}")
        
        return benchmark
    
    def record_metric(self, epoch: int, metric_name: str, value: float, additional_info: Dict[str, Any] = None):
        """Record a performance metric during training"""
        if not self.current_benchmark:
            return
        
        metric = {
            "epoch": epoch,
            "metric_name": metric_name,
            "value": value,
            "timestamp": time.time(),
            "elapsed_time": time.time() - self.start_time,
            "cpu_percent": psutil.cpu_percent(),
            "memory_mb": psutil.virtual_memory().used / 1024 / 1024
        }
        
        # Add GPU metrics if available
        if torch.cuda.is_available():
            metric["gpu_memory_mb"] = torch.cuda.memory_allocated() / 1024 / 1024
            metric["gpu_utilization"] = self._get_gpu_utilization()
        
        if additional_info:
            metric.update(additional_info)
        
        self.current_benchmark["metrics"].append(metric)
    
    def end_benchmark(self) -> Dict[str, Any]:
        """End the current benchmark and calculate summary statistics"""
        if not self.current_benchmark:
            return {}
        
        end_time = time.time()
        total_time = end_time - self.current_benchmark["start_time"]
        
        self.current_benchmark.update({
            "end_time": end_time,
            "end_datetime": datetime.now().isoformat(),
            "total_time_seconds": total_time,
            "total_time_minutes": total_time / 60,
            "cpu_percent_end": psutil.cpu_percent(),
            "memory_end_mb": psutil.virtual_memory().used / 1024 / 1024,
            "memory_peak_mb": max([m.get("memory_mb", 0) for m in self.current_benchmark["metrics"]] + [0])
        })
        
        # Add GPU end metrics
        if torch.cuda.is_available():
            self.current_benchmark["gpu_memory_end_mb"] = torch.cuda.memory_allocated() / 1024 / 1024
            self.current_benchmark["gpu_memory_peak_mb"] = max([m.get("gpu_memory_mb", 0) for m in self.current_benchmark["metrics"]] + [0])
        
        # Calculate performance statistics
        metrics_df = pd.DataFrame(self.current_benchmark["metrics"])
        if not metrics_df.empty:
            self.current_benchmark["performance_summary"] = {
                "avg_time_per_epoch": metrics_df["elapsed_time"].diff().mean(),
                "total_epochs": len(metrics_df["epoch"].unique()) if "epoch" in metrics_df.columns else 0,
                "avg_cpu_usage": metrics_df["cpu_percent"].mean(),
                "peak_memory_usage_mb": metrics_df["memory_mb"].max(),
            }
            
            if "gpu_memory_mb" in metrics_df.columns:
                self.current_benchmark["performance_summary"]["avg_gpu_memory_mb"] = metrics_df["gpu_memory_mb"].mean()
                self.current_benchmark["performance_summary"]["peak_gpu_memory_mb"] = metrics_df["gpu_memory_mb"].max()
        
        # Store completed benchmark
        self.benchmarks.append(self.current_benchmark.copy())
        
        print(f"✅ Benchmark completed: {self.current_benchmark['name']}")
        print(f"⏱️  Total time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)")
        
        result = self.current_benchmark.copy()
        self.current_benchmark = None
        return result
    
    def _get_gpu_utilization(self) -> float:
        """Get GPU utilization percentage (simplified version)"""
        try:
            if torch.cuda.is_available():
                # This is an approximation - real GPU utilization requires nvidia-ml-py
                allocated = torch.cuda.memory_allocated()
                reserved = torch.cuda.memory_reserved()
                return (allocated / reserved * 100) if reserved > 0 else 0
        except:
            pass
        return 0.0
    
    def compare_benchmarks(self, benchmark_names: List[str]) -> Dict[str, Any]:
        """Compare multiple benchmarks and generate performance analysis"""
        
        selected_benchmarks = [b for b in self.benchmarks if b["name"] in benchmark_names]
        
        if len(selected_benchmarks) < 2:
            print("⚠️  Need at least 2 benchmarks for comparison")
            return {}
        
        comparison = {
            "benchmarks": selected_benchmarks,
            "comparison_datetime": datetime.now().isoformat(),
            "speed_improvements": {},
            "memory_comparisons": {},
            "recommendations": []
        }
        
        # Calculate speed improvements
        base_benchmark = selected_benchmarks[0]  # Use first as baseline
        for i, benchmark in enumerate(selected_benchmarks[1:], 1):
            if base_benchmark["total_time_seconds"] > 0:
                speed_improvement = (
                    (base_benchmark["total_time_seconds"] - benchmark["total_time_seconds"]) 
                    / base_benchmark["total_time_seconds"] * 100
                )
                comparison["speed_improvements"][benchmark["name"]] = {
                    "improvement_percent": speed_improvement,
                    "time_saved_seconds": base_benchmark["total_time_seconds"] - benchmark["total_time_seconds"],
                    "speedup_factor": base_benchmark["total_time_seconds"] / benchmark["total_time_seconds"]
                }
        
        # Memory usage comparison
        for benchmark in selected_benchmarks:
            comparison["memory_comparisons"][benchmark["name"]] = {
                "peak_memory_mb": benchmark.get("memory_peak_mb", 0),
                "avg_memory_mb": benchmark.get("performance_summary", {}).get("peak_memory_usage_mb", 0),
                "peak_gpu_memory_mb": benchmark.get("gpu_memory_peak_mb", 0)
            }
        
        # Generate recommendations
        best_speed = min(selected_benchmarks, key=lambda x: x["total_time_seconds"])
        if "gpu" in best_speed["name"].lower():
            improvement = comparison["speed_improvements"].get(best_speed["name"], {}).get("improvement_percent", 0)
            if improvement > 30:
                comparison["recommendations"].append(f"🚀 GPU acceleration provides {improvement:.1f}% speed improvement - highly recommended!")
            elif improvement > 10:
                comparison["recommendations"].append(f"⚡ GPU acceleration provides {improvement:.1f}% speed improvement - recommended for large datasets")
            else:
                comparison["recommendations"].append("📊 GPU acceleration shows modest improvements - consider for very large datasets")
        
        return comparison
    
    def visualize_performance(self, benchmark_name: str, save_path: Optional[Path] = None):
        """Create performance visualization for a benchmark"""
        
        benchmark = next((b for b in self.benchmarks if b["name"] == benchmark_name), None)
        if not benchmark or not benchmark["metrics"]:
            print(f"❌ No benchmark data found for: {benchmark_name}")
            return
        
        metrics_df = pd.DataFrame(benchmark["metrics"])
        
        # Create subplot figure
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle(f'Performance Analysis: {benchmark_name}', fontsize=16, fontweight='bold')
        
        # Plot 1: Time per epoch
        if "epoch" in metrics_df.columns:
            axes[0, 0].plot(metrics_df["epoch"], metrics_df["elapsed_time"], marker='o', linewidth=2)
            axes[0, 0].set_title("Training Time Progress")
            axes[0, 0].set_xlabel("Epoch")
            axes[0, 0].set_ylabel("Elapsed Time (seconds)")
            axes[0, 0].grid(True, alpha=0.3)
        
        # Plot 2: Memory usage
        axes[0, 1].plot(metrics_df.index, metrics_df["memory_mb"], label="CPU Memory", linewidth=2)
        if "gpu_memory_mb" in metrics_df.columns:
            axes[0, 1].plot(metrics_df.index, metrics_df["gpu_memory_mb"], label="GPU Memory", linewidth=2)
        axes[0, 1].set_title("Memory Usage Over Time")
        axes[0, 1].set_xlabel("Step")
        axes[0, 1].set_ylabel("Memory (MB)")
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Plot 3: CPU utilization
        axes[1, 0].plot(metrics_df.index, metrics_df["cpu_percent"], color='red', linewidth=2)
        axes[1, 0].set_title("CPU Utilization")
        axes[1, 0].set_xlabel("Step")
        axes[1, 0].set_ylabel("CPU Usage (%)")
        axes[1, 0].set_ylim(0, 100)
        axes[1, 0].grid(True, alpha=0.3)
        
        # Plot 4: Performance metrics (if available)
        metric_columns = [col for col in metrics_df.columns if "loss" in col.lower() or "accuracy" in col.lower()]
        if metric_columns:
            for col in metric_columns[:3]:  # Plot up to 3 metrics
                axes[1, 1].plot(metrics_df.index, metrics_df[col], label=col, linewidth=2)
            axes[1, 1].set_title("Training Metrics")
            axes[1, 1].set_xlabel("Step")
            axes[1, 1].set_ylabel("Metric Value")
            axes[1, 1].legend()
            axes[1, 1].grid(True, alpha=0.3)
        else:
            # Show GPU utilization if available
            if "gpu_utilization" in metrics_df.columns:
                axes[1, 1].plot(metrics_df.index, metrics_df["gpu_utilization"], color='green', linewidth=2)
                axes[1, 1].set_title("GPU Utilization")
                axes[1, 1].set_xlabel("Step")
                axes[1, 1].set_ylabel("GPU Usage (%)")
                axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"📊 Performance visualization saved: {save_path}")
        
        plt.show()
    
    def export_benchmarks(self, file_path: Path):
        """Export all benchmarks to JSON file"""
        try:
            with open(file_path, 'w') as f:
                json.dump(self.benchmarks, f, indent=2, default=str)
            print(f"💾 Benchmarks exported to: {file_path}")
        except Exception as e:
            print(f"❌ Failed to export benchmarks: {e}")
    
    def generate_performance_report(self) -> str:
        """Generate a comprehensive performance report"""
        
        if not self.benchmarks:
            return "No benchmarks available for reporting."
        
        report = ["# GPU Acceleration Performance Report", ""]
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Total Benchmarks: {len(self.benchmarks)}")
        report.append("")
        
        # Summary statistics
        report.append("## Benchmark Summary")
        report.append("")
        for benchmark in self.benchmarks:
            report.append(f"### {benchmark['name']}")
            report.append(f"- **Duration**: {benchmark['total_time_minutes']:.2f} minutes")
            report.append(f"- **Device**: {benchmark.get('device', 'Unknown')}")
            report.append(f"- **Peak Memory**: {benchmark.get('memory_peak_mb', 0):.1f} MB")
            
            if 'gpu_memory_peak_mb' in benchmark:
                report.append(f"- **Peak GPU Memory**: {benchmark['gpu_memory_peak_mb']:.1f} MB")
            
            performance = benchmark.get('performance_summary', {})
            if performance:
                report.append(f"- **Avg Time/Epoch**: {performance.get('avg_time_per_epoch', 0):.2f}s")
                report.append(f"- **Avg CPU Usage**: {performance.get('avg_cpu_usage', 0):.1f}%")
            
            report.append("")
        
        # Performance comparisons
        if len(self.benchmarks) >= 2:
            cpu_benchmarks = [b for b in self.benchmarks if 'cpu' in b['name'].lower()]
            gpu_benchmarks = [b for b in self.benchmarks if 'gpu' in b['name'].lower()]
            
            if cpu_benchmarks and gpu_benchmarks:
                report.append("## CPU vs GPU Performance")
                report.append("")
                
                avg_cpu_time = np.mean([b['total_time_seconds'] for b in cpu_benchmarks])
                avg_gpu_time = np.mean([b['total_time_seconds'] for b in gpu_benchmarks])
                
                if avg_cpu_time > 0:
                    speedup = avg_cpu_time / avg_gpu_time
                    improvement = (avg_cpu_time - avg_gpu_time) / avg_cpu_time * 100
                    
                    report.append(f"- **Average CPU Time**: {avg_cpu_time:.2f} seconds")
                    report.append(f"- **Average GPU Time**: {avg_gpu_time:.2f} seconds")
                    report.append(f"- **Speedup Factor**: {speedup:.2f}x")
                    report.append(f"- **Performance Improvement**: {improvement:.1f}%")
                    report.append("")
        
        # Recommendations
        report.append("## Recommendations")
        report.append("")
        
        if any('gpu' in b['name'].lower() for b in self.benchmarks):
            report.append("✅ GPU acceleration is configured and active")
        else:
            report.append("⚠️  Consider enabling GPU acceleration for better performance")
        
        fastest_benchmark = min(self.benchmarks, key=lambda x: x['total_time_seconds'])
        report.append(f"🏆 Fastest configuration: {fastest_benchmark['name']}")
        
        return "\n".join(report)

# Usage example
def benchmark_gpu_vs_cpu_example():
    """Example function demonstrating GPU vs CPU benchmarking"""
    
    benchmark = PerformanceBenchmark()
    
    # Simulate CPU training
    print("🔄 Running CPU benchmark...")
    benchmark.start_benchmark("CPU_Training", "CNN model training on CPU", "CPU")
    
    # Simulate training epochs
    for epoch in range(5):
        time.sleep(0.1)  # Simulate training time
        benchmark.record_metric(epoch, "loss", np.random.random(), {"accuracy": np.random.random()})
    
    cpu_result = benchmark.end_benchmark()
    
    # Simulate GPU training  
    print("🔄 Running GPU benchmark...")
    benchmark.start_benchmark("GPU_Training", "CNN model training on GPU", "GPU")
    
    # Simulate faster GPU training
    for epoch in range(5):
        time.sleep(0.05)  # GPU is faster
        benchmark.record_metric(epoch, "loss", np.random.random(), {"accuracy": np.random.random()})
    
    gpu_result = benchmark.end_benchmark()
    
    # Compare results
    comparison = benchmark.compare_benchmarks(["CPU_Training", "GPU_Training"])
    
    # Generate report
    report = benchmark.generate_performance_report()
    print("\n" + "="*60)
    print(report)
    
    return benchmark

if __name__ == "__main__":
    # Run example benchmark
    benchmark_example = benchmark_gpu_vs_cpu_example()