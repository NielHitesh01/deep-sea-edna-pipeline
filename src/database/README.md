# Advanced Database Integration Module

This module provides comprehensive database operations optimized for marine biodiversity research, including taxonomic hierarchy management, biodiversity indexing, and high-performance batch processing for eDNA analysis results.

## Features

### Core Database Components

1. **MarineDBManager** - Advanced database operations with connection pooling
2. **TaxonomicHierarchyManager** - NCBI taxonomy integration and phylogenetic analysis
3. **BiodiversityIndexer** - Comprehensive ecological diversity calculations

### Database Schema

#### Sample Management
- **Samples Table**: Expedition metadata, environmental parameters, location data
- **Sequences Table**: DNA sequences with quality metrics and abundance data
- **Taxonomic Classifications**: Species identification with confidence scores
- **Biodiversity Indices**: Calculated diversity metrics with temporal tracking
- **Marine Environment**: Habitat-specific environmental data

#### Performance Features
- **Connection Pooling**: High-performance database connections
- **Batch Processing**: Efficient bulk operations for large datasets
- **Indexing Strategy**: Optimized queries for taxonomic and spatial data
- **JSON Metadata**: Flexible schema for additional sample information

## Quick Start

### Basic Database Operations

```python
from database.marine_db_manager import MarineDBManager
from datetime import datetime

# Initialize database manager
db_manager = MarineDBManager(
    database_url="sqlite:///marine_edna.db",
    enable_connection_pooling=True,
    pool_size=10
)

# Create sample
sample_data = {
    'expedition_id': 'CMLRE_2025_001',
    'collection_date': datetime(2025, 9, 15),
    'latitude': -23.5505,
    'longitude': -46.6333,
    'depth_meters': 4500.0,
    'temperature_celsius': 2.1,
    'sample_type': 'water',
    'metadata': {'station': 'S001'}
}

sample_id = db_manager.create_sample(sample_data)
```

### Batch Sequence Processing

```python
# Prepare sequence data
sequences = [
    {
        'sample_id': sample_id,
        'sequence_data': 'ATGCGATCGATC...',
        'quality_score': 85.0,
        'abundance': 5
    }
    # ... more sequences
]

# Batch insert for performance
inserted_count = db_manager.batch_insert_sequences(sequences)
```

### Biodiversity Analysis

```python
# Calculate comprehensive biodiversity indices
biodiversity = db_manager.calculate_biodiversity_indices(sample_id)

print(f"Shannon Diversity: {biodiversity.shannon_diversity:.3f}")
print(f"Species Count: {biodiversity.species_count}")
print(f"Dominant Species: {biodiversity.dominant_species}")
```

## Taxonomic Hierarchy Management

### NCBI Integration

```python
from database.taxonomic_hierarchy import TaxonomicHierarchyManager

# Initialize with NCBI support
hierarchy_manager = TaxonomicHierarchyManager(use_ncbi=True)

# Resolve taxonomic lineage
lineage = hierarchy_manager.resolve_taxonomy("Alteromonas macleodii")

print(f"Lineage: {lineage.get_lineage_string()}")
print(f"Completeness: {lineage.completeness_score:.2f}")
print(f"Marine relevance: {lineage.marine_habitat}")
```

### Marine Organism Database

The system includes a curated database of marine organisms:

- **Bacteria**: Marine heterotrophs, psychrotolerants
- **Archaea**: Hyperthermophiles, deep-sea specialists  
- **Eukaryotes**: Copepods, diatoms, dinoflagellates
- **Habitat Information**: Depth ranges, geographic distribution
- **Ecological Traits**: Feeding strategies, environmental preferences

### Taxonomic Validation

```python
# Validate marine taxonomy
validation = hierarchy_manager.validate_marine_taxonomy(lineage)

print(f"Marine relevance: {validation['marine_relevance']:.2f}")
print(f"Warnings: {validation['warnings']}")
print(f"Suggestions: {validation['suggestions']}")
```

## Biodiversity Indexing

### Comprehensive Diversity Metrics

```python
from database.biodiversity_indexing import BiodiversityIndexer

# Initialize indexer
indexer = BiodiversityIndexer(
    confidence_level=0.95,
    rare_species_threshold=0.01
)

# Calculate diversity indices
species_abundances = {
    'Alteromonas macleodii': 150,
    'Calanus finmarchicus': 45,
    'Pyrococcus furiosus': 8
    # ... more species
}

diversity_index = indexer.calculate_diversity_indices(
    species_abundances, 
    sample_id="sample_001"
)
```

### Available Indices

#### Basic Diversity
- **Shannon Diversity**: Information-theoretic diversity measure
- **Simpson Diversity**: Probability of interspecific encounter
- **Inverse Simpson**: Effective number of species
- **Gini-Simpson**: Probability of intraspecific encounter

#### Evenness Measures
- **Pielou's Evenness**: Shannon evenness index
- **Simpson Evenness**: Simpson-based evenness

#### Richness Estimators
- **Chao1**: Abundance-based richness estimator
- **Chao2**: Incidence-based richness estimator
- **ACE**: Abundance-based Coverage Estimator
- **Jackknife 1 & 2**: Bootstrap richness estimators

#### Marine-Specific Indices
- **Endemic Richness**: Species unique to location/depth
- **Rare Species Count**: Low-abundance species
- **Depth Diversity Index**: Depth-stratified diversity
- **Functional Diversity**: Trait-based diversity measures

### Community Comparison

```python
# Compare two communities
comparison = indexer.compare_communities(
    sample1_abundances, sample2_abundances,
    "sample_1", "sample_2"
)

print(f"Jaccard Similarity: {comparison.jaccard_similarity:.3f}")
print(f"Shared Species: {comparison.shared_species}")
print(f"Significance: p = {comparison.permutation_p_value:.3f}")
```

### Temporal Analysis

```python
# Analyze biodiversity changes over time
time_series_data = [
    (datetime(2025, 1, 1), species_abundances_t1),
    (datetime(2025, 3, 1), species_abundances_t2),
    (datetime(2025, 6, 1), species_abundances_t3)
]

temporal_analysis = indexer.analyze_temporal_biodiversity(
    time_series_data, "temporal_study"
)

print(f"Shannon trend: {temporal_analysis['diversity_trends']['shannon_trend']:.4f}")
print(f"Temporal stability: {temporal_analysis['stability_metrics']['shannon_coefficient_variation']:.3f}")
```

## Database Schema Details

### Tables and Relationships

```sql
-- Samples table with environmental metadata
CREATE TABLE samples (
    id VARCHAR PRIMARY KEY,
    expedition_id VARCHAR NOT NULL,
    collection_date DATETIME NOT NULL,
    latitude FLOAT,
    longitude FLOAT,
    depth_meters FLOAT,
    temperature_celsius FLOAT,
    salinity_psu FLOAT,
    ph FLOAT,
    sample_type VARCHAR NOT NULL,
    sample_metadata JSON
);

-- Sequences with quality metrics
CREATE TABLE sequences (
    id VARCHAR PRIMARY KEY,
    sample_id VARCHAR REFERENCES samples(id),
    sequence_data TEXT NOT NULL,
    length INTEGER NOT NULL,
    gc_content FLOAT,
    quality_score FLOAT,
    abundance INTEGER DEFAULT 1
);

-- Taxonomic classifications
CREATE TABLE taxonomic_classifications (
    id VARCHAR PRIMARY KEY,
    sequence_id VARCHAR REFERENCES sequences(id),
    kingdom VARCHAR,
    phylum VARCHAR,
    class_name VARCHAR,
    order VARCHAR,
    family VARCHAR,
    genus VARCHAR,
    species VARCHAR,
    confidence_score FLOAT NOT NULL,
    classification_method VARCHAR NOT NULL
);

-- Calculated biodiversity indices
CREATE TABLE biodiversity_indices (
    id VARCHAR PRIMARY KEY,
    sample_id VARCHAR REFERENCES samples(id),
    shannon_diversity FLOAT,
    simpson_diversity FLOAT,
    species_count INTEGER NOT NULL,
    calculation_date DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Indexing Strategy

**Performance Indexes:**
- `idx_samples_expedition_date`: Query by expedition and time
- `idx_samples_location`: Spatial queries by lat/lon
- `idx_sequences_sample`: Sequence lookup by sample
- `idx_taxonomy_species`: Species-level queries
- `idx_biodiversity_sample`: Diversity metrics lookup

## Advanced Queries

### Geographic Queries

```python
# Find samples in a geographic region
samples = db_manager.query_by_location(
    latitude_range=(-25.0, -20.0),
    longitude_range=(-50.0, -40.0),
    depth_range=(4000, 6000)
)
```

### Temporal Trends

```python
# Query biodiversity trends over time
trends = db_manager.query_temporal_trends(
    start_date=datetime(2025, 1, 1),
    end_date=datetime(2025, 12, 31),
    species_name="Calanus finmarchicus"
)
```

### Rare Species Analysis

```python
# Generate rare species report
rare_species = db_manager.get_rare_species_report(min_confidence=0.8)

for species in rare_species:
    print(f"{species['species']}: {species['sample_count']} samples")
    print(f"  Rarity index: {species['rarity_index']:.3f}")
```

## Performance Optimization

### Connection Pooling

```python
# Configure connection pool for high throughput
db_manager = MarineDBManager(
    database_url="postgresql://user:pass@host/db",
    enable_connection_pooling=True,
    pool_size=20,        # Base connections
    max_overflow=50      # Additional connections
)
```

### Batch Processing

**Optimized Batch Sizes:**
- **Small datasets**: 100-500 sequences per batch
- **Large datasets**: 1000-5000 sequences per batch
- **Memory-limited**: 50-100 sequences per batch

### Database Selection

**SQLite**: Development, small studies (<10,000 sequences)
```python
database_url = "sqlite:///marine_edna.db"
```

**PostgreSQL**: Production, large studies (>10,000 sequences)
```python
database_url = "postgresql://user:password@localhost/marine_edna"
```

## Marine-Specific Features

### Habitat Classification

```python
# Marine environment data
environment_data = {
    'habitat_type': 'deep_sea',
    'ocean_basin': 'atlantic',
    'water_mass': 'NADW',
    'light_level': 'aphotic',
    'distance_to_shore_km': 2000,
    'tectonic_activity': False
}
```

### Depth Stratification

**Depth Zones:**
- **Euphotic (0-200m)**: High diversity expectation
- **Dysphotic (200-1000m)**: Moderate diversity
- **Bathyal (1000-4000m)**: Lower diversity
- **Abyssal (4000-6000m)**: Low diversity
- **Hadal (>6000m)**: Very low diversity

### Marine Contamination Detection

**Built-in Contamination Patterns:**
- Human DNA contamination
- Bacterial laboratory contamination
- Cross-sample contamination
- Environmental contaminants

## Data Export and Reporting

### Biodiversity Summary

```python
# Export comprehensive summary
summary = db_manager.export_biodiversity_summary("biodiversity_report.json")

# Includes:
# - Overall statistics
# - Taxonomic distribution
# - Depth coverage
# - Top kingdoms/phyla
```

### Analysis Reports

```python
# Generate detailed analysis report
report = indexer.export_biodiversity_report(
    biodiversity_indices,
    community_comparisons,
    "detailed_analysis.json"
)
```

## Integration with Existing Pipeline

### Quality Control Integration

```python
# Use with existing quality control
from quality_control.marine_qc_pipeline import QualityControlPipeline

qc_pipeline = QualityControlPipeline()
qc_results = qc_pipeline.run_quality_control(sequences)

# Store QC results in database
for seq_id, passed in qc_results['passed_sequences'].items():
    # Update sequence quality scores
    pass
```

### Real-time Processing

```python
# Integration with streaming processor
from streaming.realtime_processor import RealTimeStreamProcessor

# Stream directly to database
def process_batch_callback(sequences, metadata):
    db_manager.batch_insert_sequences(sequences)
    # Calculate biodiversity in real-time
    biodiversity = db_manager.calculate_biodiversity_indices(sample_id)
    return biodiversity
```

## Testing and Validation

### Demo Scripts

Run the included demonstrations:

```bash
# Test database operations
python src/database/marine_db_manager.py

# Test taxonomic hierarchy
python src/database/taxonomic_hierarchy.py

# Test biodiversity indexing
python src/database/biodiversity_indexing.py
```

### Performance Benchmarks

**Typical Performance:**
- **Sample creation**: <10ms per sample
- **Batch sequence insert**: 1000 sequences/second
- **Biodiversity calculation**: <100ms per sample
- **Taxonomic resolution**: <500ms per organism (with NCBI)

## Troubleshooting

### Common Issues

1. **Connection Pool Exhaustion**
   ```python
   # Increase pool size or reduce concurrent operations
   pool_size=20, max_overflow=50
   ```

2. **Slow Biodiversity Calculations**
   ```python
   # Use batch processing for multiple samples
   # Reduce richness estimator calculations if needed
   ```

3. **NCBI Rate Limiting**
   ```python
   # Disable NCBI for bulk operations
   hierarchy_manager = TaxonomicHierarchyManager(use_ncbi=False)
   ```

4. **Large Memory Usage**
   ```python
   # Reduce batch sizes
   batch_size=100
   # Use SQLite for development
   ```

## Dependencies

### Required Packages

```txt
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.0  # PostgreSQL support
asyncpg>=0.29.0         # Async PostgreSQL
networkx>=3.0           # Graph analysis
numpy>=1.21.0
pandas>=1.3.0
scipy>=1.7.0            # Statistical analysis
scikit-learn>=1.0.0     # Clustering
requests>=2.25.0        # NCBI API
```

### Optional Dependencies

```txt
biopython>=1.79         # Phylogenetic analysis
matplotlib>=3.5.0       # Visualization
seaborn>=0.11.0         # Statistical plots
```

## Future Enhancements

### Planned Features

1. **Distributed Processing**: Multi-database support with sharding
2. **Advanced Phylogenetics**: Full phylogenetic tree construction
3. **Machine Learning Integration**: Automated taxonomy prediction
4. **Cloud Database Support**: AWS RDS, Azure Database integration
5. **Real-time Visualization**: Live biodiversity dashboards

### Performance Optimizations

1. **Caching Layer**: Redis integration for frequent queries
2. **Parallel Processing**: Multi-threaded biodiversity calculations
3. **Database Partitioning**: Time-based and geographic partitioning
4. **Compression**: Sequence data compression for storage efficiency

## License

Part of the CMLRE Deep-Sea eDNA Pipeline
Marine Biodiversity Analysis System