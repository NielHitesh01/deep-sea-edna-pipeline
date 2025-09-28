# Real-Time Stream Processing Module

This module implements real-time streaming capabilities for the Deep-Sea eDNA Pipeline, enabling live analysis of sequencing data as it's generated.

## Features

### Core Streaming Components

1. **RealTimeStreamProcessor** - Main coordinator for real-time processing
2. **FASTQStreamReader** - Reads FASTQ streams from various sources
3. **RealTimeAnalysisEngine** - Core engine for real-time eDNA analysis
4. **WebSocketDashboard** - Live dashboard for monitoring analysis
5. **SequenceBuffer** - Efficient buffering for streaming sequences

### Supported Sequencing Platforms

- **Oxford Nanopore MinION/GridION**: Real-time monitoring of FASTQ output
- **Illumina MiSeq/NextSeq**: Live analysis during sequencing runs
- **File-based streams**: Processing existing FASTQ files as streams

### Real-Time Analysis Features

- **Live Quality Control**: Immediate sequence quality assessment
- **Marine Contamination Detection**: Real-time identification of contaminants
- **Novel Species Discovery**: Live alerts for potential new species
- **GPU Acceleration**: High-performance processing with CUDA support
- **WebSocket Dashboard**: Browser-based real-time monitoring

## Quick Start

### Basic Real-Time Processing

```python
from streaming.realtime_processor import RealTimeStreamProcessor
import asyncio

# Initialize processor
processor = RealTimeStreamProcessor(
    source_type="file",  # or "nanopore", "illumina"
    source_path=Path("data/live_stream.fastq"),
    batch_size=100,
    enable_dashboard=True,
    dashboard_port=8765
)

# Run processing
asyncio.run(processor.start_processing())
```

### Oxford Nanopore Integration

```python
# Monitor MinION output directory
processor = RealTimeStreamProcessor(
    source_type="nanopore",
    source_path=Path("/path/to/nanopore/output"),
    batch_size=50
)
```

### Illumina Run Monitoring

```python
# Monitor Illumina run folder
processor = RealTimeStreamProcessor(
    source_type="illumina",
    source_path=Path("/path/to/illumina/run/folder"),
    batch_size=200
)
```

## Live Dashboard

### Starting the Dashboard

The dashboard automatically starts when `enable_dashboard=True`:

```python
processor = RealTimeStreamProcessor(
    enable_dashboard=True,
    dashboard_port=8765
)
```

### Accessing the Dashboard

1. Generate the dashboard HTML file:
```python
from streaming.dashboard import create_dashboard_file
create_dashboard_file("dashboard.html")
```

2. Open `dashboard.html` in your web browser
3. Dashboard connects to `ws://localhost:8765`

### Dashboard Features

- **Live Metrics**: Sequences processed, processing rate, quality statistics
- **Real-Time Alerts**: Novel species, contamination, quality failures
- **Processing Rate Chart**: Historical processing performance
- **Connection Status**: WebSocket connection monitoring

## Architecture

### Stream Processing Pipeline

```
FASTQ Source → Stream Reader → Sequence Buffer → Analysis Engine → Dashboard
                    ↓              ↓                ↓              ↓
              File/Nanopore/    Batching &      Quality Control   WebSocket
              Illumina Input    Threading       Species Discovery  Updates
```

### Processing Components

1. **Stream Producer**: Reads sequences from various sources
2. **Sequence Buffer**: Thread-safe buffering with configurable batch sizes
3. **Batch Processor**: Processes sequence batches with quality control
4. **Metrics Collection**: Real-time performance and analysis metrics
5. **Alert System**: Immediate notifications for interesting findings

### Quality Control Integration

The real-time processor leverages the existing Quality Control Pipeline:

- **Marine Contamination Detection**: 5 contamination patterns
- **Sequence Quality Filtering**: Shannon entropy and complexity analysis
- **PCR Bias Analysis**: Amplification bias detection
- **Real-time Scoring**: Immediate quality assessment

## Configuration

### Processing Parameters

```python
processor = RealTimeStreamProcessor(
    source_type="file",           # Source type: file, nanopore, illumina
    source_path=Path("data/"),    # Source path for monitoring
    batch_size=100,               # Sequences per processing batch
    enable_dashboard=True,        # Enable WebSocket dashboard
    dashboard_port=8765           # Dashboard WebSocket port
)
```

### Analysis Engine Settings

```python
engine = RealTimeAnalysisEngine(
    enable_quality_control=True,      # Enable QC pipeline
    enable_species_discovery=True,    # Enable novel species detection
    enable_gpu_acceleration=True,     # Use GPU acceleration
    batch_size=100                    # Analysis batch size
)
```

## Performance Optimization

### GPU Acceleration

Real-time processing automatically uses GPU acceleration when available:

- **Automatic Detection**: CUDA device detection and configuration
- **Mixed Precision**: FP16 training for faster processing
- **Memory Optimization**: Efficient GPU memory management

### Batch Processing

Optimized batch sizes for different scenarios:

- **High-throughput sequencing**: Batch size 200-500
- **Low-latency analysis**: Batch size 50-100
- **Memory-limited systems**: Batch size 20-50

### Threading and Async

- **Async Stream Reading**: Non-blocking sequence ingestion
- **Threaded Buffering**: Thread-safe sequence buffering
- **Concurrent Processing**: Parallel batch processing

## Monitoring and Alerts

### Real-Time Metrics

The system tracks comprehensive metrics:

```python
class StreamingMetrics:
    sequences_processed: int          # Total sequences analyzed
    sequences_per_second: float       # Processing throughput
    quality_pass_rate: float          # QC pass percentage
    contamination_rate: float         # Contamination detection rate
    novel_species_candidates: int     # Potential novel species found
    processing_latency_ms: float      # Analysis latency
```

### Alert System

Three types of real-time alerts:

1. **Novel Species Alerts**: High sequence diversity indicators
2. **Contamination Alerts**: Known contaminant detection
3. **Quality Failure Alerts**: Low quality score batches

### WebSocket API

Dashboard receives JSON updates:

```json
{
    "timestamp": "2025-09-15T10:30:45",
    "metrics": {
        "sequences_processed": 12500,
        "sequences_per_second": 125.5,
        "quality_pass_rate": 0.891,
        "contamination_rate": 0.023,
        "novel_species_candidates": 3,
        "processing_latency_ms": 45.2
    },
    "recent_alerts": [
        {
            "sequence_id": "novelty_alert",
            "alert_type": "novel_species",
            "confidence": 0.847,
            "description": "High sequence diversity detected",
            "timestamp": "2025-09-15T10:30:44"
        }
    ],
    "status": "active"
}
```

## Integration with Existing Pipeline

### Quality Control Integration

Real-time processing uses the existing `QualityControlPipeline`:

```python
from quality_control.marine_qc_pipeline import QualityControlPipeline

qc_pipeline = QualityControlPipeline(
    enable_contamination_detection=True,
    enable_quality_filtering=True,
    enable_pcr_bias_analysis=True
)
```

### Species Discovery Integration

Leverages existing novel species detection:

```python
from models.novel_species_discovery import NovelSpeciesDiscovery

species_discovery = NovelSpeciesDiscovery()
```

### GPU Acceleration Integration

Uses existing GPU acceleration framework:

```python
from optimization.gpu_acceleration import GPUAccelerator

gpu_accelerator = GPUAccelerator()
```

## Example Usage Scenarios

### 1. Oxford Nanopore Live Analysis

```python
import asyncio
from pathlib import Path
from streaming.realtime_processor import RealTimeStreamProcessor

async def nanopore_live_analysis():
    processor = RealTimeStreamProcessor(
        source_type="nanopore",
        source_path=Path("/data/nanopore_output"),
        batch_size=50,
        enable_dashboard=True
    )
    
    await processor.start_processing()

# Run analysis
asyncio.run(nanopore_live_analysis())
```

### 2. Illumina Run Monitoring

```python
async def illumina_run_monitoring():
    processor = RealTimeStreamProcessor(
        source_type="illumina",
        source_path=Path("/data/illumina_runs/current_run"),
        batch_size=200,
        enable_dashboard=True
    )
    
    # Monitor run progress
    await processor.start_processing()

asyncio.run(illumina_run_monitoring())
```

### 3. High-Throughput File Processing

```python
async def high_throughput_processing():
    processor = RealTimeStreamProcessor(
        source_type="file",
        source_path=Path("large_dataset.fastq"),
        batch_size=500,  # Large batches for throughput
        enable_dashboard=True
    )
    
    await processor.start_processing()

asyncio.run(high_throughput_processing())
```

## Testing and Validation

### Demo Mode

Run the included demo:

```bash
python src/streaming/realtime_processor.py
```

This creates a synthetic FASTQ stream and demonstrates:
- Real-time sequence processing
- Quality control analysis
- Live dashboard updates
- Alert generation

### Performance Benchmarking

The system includes built-in performance monitoring:

- Processing latency measurement
- Throughput calculation
- Memory usage tracking
- GPU utilization monitoring

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Check if port 8765 is available
   - Verify firewall settings
   - Ensure dashboard HTML file connects to correct port

2. **Low Processing Throughput**
   - Reduce batch size for lower latency
   - Enable GPU acceleration
   - Check system resources

3. **Memory Issues**
   - Reduce buffer size: `SequenceBuffer(max_size=5000)`
   - Lower batch size
   - Monitor system memory usage

### Logging

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

## Future Enhancements

### Planned Features

1. **Multiple Stream Sources**: Simultaneous monitoring of multiple sequencers
2. **Cloud Integration**: AWS/Azure stream processing
3. **Advanced Visualization**: 3D plotting and interactive charts
4. **Machine Learning Integration**: Real-time model inference
5. **Database Integration**: Direct database writes for processed sequences

### Performance Optimizations

1. **Distributed Processing**: Multi-node stream processing
2. **Advanced GPU Utilization**: Multi-GPU support
3. **Compression**: On-the-fly sequence compression
4. **Caching**: Intelligent result caching

## Dependencies

### Required Packages

```txt
asyncio
aiofiles
websockets
numpy
pandas
```

### Optional Dependencies

```txt
tensorflow  # For GPU acceleration
torch       # Alternative GPU backend
redis       # For distributed processing
influxdb    # For metrics storage
```

## License

Part of the CMLRE Deep-Sea eDNA Pipeline
Marine Biodiversity Analysis System