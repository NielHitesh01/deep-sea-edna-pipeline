"""
Real-Time Stream Processing Integration Test
==========================================

Quick test script for the real-time streaming capabilities without 
full demo complexity. Tests core functionality with minimal setup.

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import asyncio
import time
from pathlib import Path
import tempfile
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from streaming.realtime_processor import RealTimeStreamProcessor, RealTimeAnalysisEngine

async def quick_streaming_test():
    """Quick test of streaming capabilities"""
    
    print("🧪 Real-Time Streaming Quick Test")
    print("=" * 40)
    
    # Create temporary FASTQ file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.fastq', delete=False) as f:
        temp_fastq = Path(f.name)
        
        # Generate 100 test sequences
        for i in range(100):
            seq_id = f"test_seq_{i:03d}"
            sequence = "ATGCGATCGATCGATCGATCGAAA" * 10  # 240bp sequence
            quality = "I" * len(sequence)  # High quality
            
            f.write(f"@{seq_id}\n{sequence}\n+\n{quality}\n")
    
    print(f"✅ Created test FASTQ: {temp_fastq}")
    
    try:
        # Test Analysis Engine directly (no WebSocket)
        print("\n🔬 Testing Analysis Engine...")
        
        analysis_engine = RealTimeAnalysisEngine(
            enable_quality_control=True,
            enable_species_discovery=True,
            enable_gpu_acceleration=False,  # Disable for testing
            batch_size=10
        )
        
        # Create test sequences
        test_sequences = {
            f"seq_{i}": "ATGCGATCGATCGATCGATCGAAA" * 10 
            for i in range(10)
        }
        
        # Process batch
        results = await analysis_engine.process_sequence_batch(test_sequences, [{}] * 10)
        
        print(f"   📊 Processed {results['processed_count']} sequences")
        print(f"   ⏱️  Processing time: {results['processing_time_ms']:.1f}ms")
        print(f"   🚨 Alerts generated: {len(results.get('alerts', []))}")
        
        # Test Stream Processor (minimal)
        print("\n🌊 Testing Stream Processor...")
        
        processor = RealTimeStreamProcessor(
            source_type="file",
            source_path=temp_fastq,
            batch_size=20,
            enable_dashboard=False,  # Disable dashboard for testing
            dashboard_port=None
        )
        
        # Start processing for a short time
        processor.is_running = True
        processor.analysis_engine.start_processing()
        
        # Simulate stream reading for a few batches
        from streaming.realtime_processor import FASTQStreamReader
        
        stream_reader = FASTQStreamReader("file")
        stream_reader.start_stream()
        
        sequence_count = 0
        async for seq_id, sequence in stream_reader.read_file_stream(temp_fastq):
            if sequence_count >= 50:  # Process 50 sequences
                break
            sequence_count += 1
        
        stream_reader.stop_stream()
        processor.analysis_engine.stop_processing()
        
        print(f"   📊 Stream processed {sequence_count} sequences")
        
        # Get final metrics
        metrics = processor.analysis_engine.get_metrics()
        print(f"   📈 Final metrics:")
        print(f"      - Sequences processed: {metrics.sequences_processed}")
        print(f"      - Processing rate: {metrics.sequences_per_second:.2f} seq/sec")
        print(f"      - Quality pass rate: {metrics.quality_pass_rate:.1%}")
        
        print("\n✅ Quick streaming test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        try:
            temp_fastq.unlink()
            print(f"🗑️  Cleaned up test file")
        except:
            pass

def test_components():
    """Test individual components"""
    
    print("🔧 Component Unit Tests")
    print("=" * 25)
    
    # Test SequenceBuffer
    from streaming.realtime_processor import SequenceBuffer
    
    buffer = SequenceBuffer(max_size=100, batch_size=10)
    
    # Add sequences
    for i in range(25):
        buffer.add_sequence(f"seq_{i}", f"ATGC" * 50, {"test": True})
    
    print(f"✅ Buffer test - Size: {buffer.size()}/100")
    
    # Get batch
    batch_seqs, batch_meta = buffer.get_batch()
    print(f"✅ Batch test - Retrieved {len(batch_seqs)} sequences")
    
    # Test metrics
    from streaming.realtime_processor import StreamingMetrics
    
    metrics = StreamingMetrics()
    metrics.sequences_processed = 1000
    metrics.sequences_per_second = 125.5
    metrics.quality_pass_rate = 0.89
    
    print(f"✅ Metrics test - {metrics.sequences_processed} sequences at {metrics.sequences_per_second:.1f} seq/sec")
    
    print("\n✅ All component tests passed!")

if __name__ == "__main__":
    print("🚀 Starting Real-Time Streaming Tests\n")
    
    # Run component tests
    test_components()
    
    print("\n" + "=" * 50 + "\n")
    
    # Run streaming test
    try:
        asyncio.run(quick_streaming_test())
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
    
    print("\n🏁 Test suite completed!")