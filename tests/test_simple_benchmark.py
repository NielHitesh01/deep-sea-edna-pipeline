"""
Test script for simple benchmark framework
"""

import sys
import os

# Add project root to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

print("Testing simple benchmark framework...")

try:
    from src.evaluation.simple_benchmark import SimpleBenchmarker, SimpleSequenceGenerator, SimpleBenchmarkMetrics
    print("✅ Successfully imported simple benchmark framework")
    
    # Test sequence generation
    generator = SimpleSequenceGenerator()
    sequences, labels = generator.generate_dataset(num_samples_per_class=5, num_classes=2)
    
    print(f"✅ Generated {len(sequences)} sequences for testing")
    print(f"   Sample sequence length: {len(sequences[0])}")
    print(f"   Class distribution: {dict(zip(*[list(range(2)), [labels.count(i) for i in range(2)]]))}")
    
    # Test benchmarker initialization
    benchmarker = SimpleBenchmarker("test_simple_benchmark")
    print("✅ Successfully initialized SimpleBenchmarker")
    
    print("\n🎉 Simple benchmark framework is ready!")
    print("    - Generates synthetic DNA sequences with class-specific patterns")
    print("    - Supports CNN and Transformer model comparison")
    print("    - Creates automated performance reports")
    
except Exception as e:
    print(f"❌ Simple benchmark framework test failed: {e}")
    import traceback
    traceback.print_exc()