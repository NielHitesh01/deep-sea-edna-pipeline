#!/usr/bin/env python3
"""
Debug script to test package imports
"""

def test_imports():
    """Test if all required packages can be imported."""
    
    results = {}
    
    # Test BioPython
    try:
        import Bio
        results['biopython'] = True
        print(f"✅ BioPython {Bio.__version__} - Available")
    except ImportError as e:
        results['biopython'] = False
        print(f"❌ BioPython - Not available: {e}")
    
    # Test sklearn
    try:
        import sklearn
        results['sklearn'] = True
        print(f"✅ sklearn {sklearn.__version__} - Available")
    except ImportError as e:
        results['sklearn'] = False
        print(f"❌ sklearn - Not available: {e}")
    
    # Test tensorflow
    try:
        import tensorflow as tf
        results['tensorflow'] = True
        print(f"✅ TensorFlow {tf.__version__} - Available")
    except ImportError as e:
        results['tensorflow'] = False
        print(f"❌ TensorFlow - Not available: {e}")
    
    # Test requests
    try:
        import requests
        results['requests'] = True
        print(f"✅ requests {requests.__version__} - Available")
    except ImportError as e:
        results['requests'] = False
        print(f"❌ requests - Not available: {e}")
    
    # Test tqdm
    try:
        import tqdm
        results['tqdm'] = True
        print(f"✅ tqdm {tqdm.__version__} - Available")
    except ImportError as e:
        results['tqdm'] = False
        print(f"❌ tqdm - Not available: {e}")
    
    return results

if __name__ == "__main__":
    print("Testing package imports...")
    print("=" * 40)
    
    test_results = test_imports()
    
    print("=" * 40)
    print("Summary:")
    for package, available in test_results.items():
        status = "✅" if available else "❌"
        print(f"{status} {package}: {'Available' if available else 'Missing'}")
    
    all_available = all(test_results.values())
    print(f"\n{'✅ All packages available!' if all_available else '❌ Some packages missing'}")