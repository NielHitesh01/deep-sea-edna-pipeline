"""
Quick test of the benchmark framework
"""

import sys
import os

# Add project root to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

print("Testing benchmark framework imports...")

try:
    from src.evaluation.benchmark_framework import ModelBenchmarker, SequenceGenerator, BenchmarkMetrics
    print("✅ Successfully imported benchmark framework")
    
    # Test sequence generation
    generator = SequenceGenerator()
    sequences, labels, metadata = generator.generate_dataset(
        num_samples_per_class=10,  # Very small for testing
        num_classes=2,
        length_ranges=[(50, 100)],
        noise_levels=[0.0]
    )
    
    print(f"✅ Generated {len(sequences)} sequences for testing")
    print(f"   Sample sequence length: {len(sequences[0])}")
    print(f"   Sample GC content: {metadata[0]['gc_content']:.3f}")
    print(f"   Class distribution: {dict(zip(*[list(range(2)), [labels.count(i) for i in range(2)]]))}")
    
    # Test benchmarker initialization
    benchmarker = ModelBenchmarker("test_benchmark")
    print("✅ Successfully initialized ModelBenchmarker")
    
    print("\n🎉 Benchmark framework is ready!")
    print("    - SequenceGenerator: Creates diverse synthetic DNA sequences")
    print("    - ModelBenchmarker: Comprehensive model evaluation")
    print("    - BenchmarkMetrics: Detailed performance tracking")
    
except Exception as e:
    print(f"❌ Benchmark framework test failed: {e}")
    import traceback
    traceback.print_exc()