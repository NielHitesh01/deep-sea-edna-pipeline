"""
Comprehensive Examples for Novel Species Discovery
=================================================

This module provides complete working examples demonstrating the novel
species discovery framework using FCGR and clustering algorithms.
These examples show how to identify potential new taxa in deep-sea eDNA samples.

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import os
import sys
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import logging
import tempfile
import json

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Import our components
from src.models.novel_species_discovery import NovelSpeciesDiscovery
from src.training.real_world_pipeline import RealWorldTrainingPipeline

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_synthetic_deep_sea_data() -> Dict[str, str]:
    """
    Create synthetic deep-sea eDNA sequences for demonstration.
    
    This simulates sequences from known and unknown species that might
    be found in deep-sea environments.
    
    Returns:
        Dictionary mapping sequence names to DNA sequences
    """
    logger.info("Creating synthetic deep-sea eDNA dataset...")
    
    # Base patterns inspired by real deep-sea organisms
    species_patterns = {
        # Known species (simulating existing database entries)
        'bathymodiolus': 'ATCGATCGATCGATCGATCGATCGATCGATCGATCG',
        'alvinella': 'GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA',
        'calyptogena': 'CGTACGTACGTACGTACGTACGTACGTACGTACGTA',
        
        # Novel species candidates (unknown patterns)
        'novel_hydrothermal_1': 'ATGCATGCATGCATGCATGCATGCATGCATGCATGC',
        'novel_hydrothermal_2': 'TGCATGCATGCATGCATGCATGCATGCATGCATGCA',
        'novel_cold_seep_1': 'AGTCAGTCAGTCAGTCAGTCAGTCAGTCAGTCAGTC',
        'novel_abyssal_1': 'CTGACTGACTGACTGACTGACTGACTGACTGACTGA'
    }
    
    sequences = {}
    
    for species_type, base_pattern in species_patterns.items():
        # Create multiple sequences per species with variations
        num_sequences = 5 if 'novel' in species_type else 3
        
        for i in range(num_sequences):
            # Create longer sequences by repeating pattern
            sequence = base_pattern * 8  # 8x repetition for ~250-350 bp sequences
            
            # Add realistic variations
            sequence_list = list(sequence)
            
            # Add some random mutations (1-3% mutation rate)
            num_mutations = max(1, len(sequence) // 50)
            for _ in range(num_mutations):
                pos = np.random.randint(0, len(sequence_list))
                sequence_list[pos] = np.random.choice(['A', 'T', 'C', 'G'])
            
            # Add some indels occasionally
            if np.random.random() < 0.3:
                # Small insertion
                pos = np.random.randint(0, len(sequence_list))
                insert_base = np.random.choice(['A', 'T', 'C', 'G'])
                sequence_list.insert(pos, insert_base)
            
            sequences[f"{species_type}_seq_{i+1:02d}"] = ''.join(sequence_list)
    
    logger.info(f"Created {len(sequences)} synthetic sequences from {len(species_patterns)} species types")
    return sequences

def create_known_taxa_mapping() -> Dict[str, str]:
    """
    Create mapping of known taxonomic assignments.
    
    In a real scenario, this would come from existing databases.
    
    Returns:
        Dictionary mapping sequence names to taxonomic labels
    """
    known_taxa = {
        # Bathymodiolus (deep-sea mussel)
        'bathymodiolus_seq_01': 'Bathymodiolus_thermophilus',
        'bathymodiolus_seq_02': 'Bathymodiolus_thermophilus',
        'bathymodiolus_seq_03': 'Bathymodiolus_thermophilus',
        
        # Alvinella (Pompeii worm)
        'alvinella_seq_01': 'Alvinella_pompejana',
        'alvinella_seq_02': 'Alvinella_pompejana',
        'alvinella_seq_03': 'Alvinella_pompejana',
        
        # Calyptogena (clam)
        'calyptogena_seq_01': 'Calyptogena_magnifica',
        'calyptogena_seq_02': 'Calyptogena_magnifica',
        'calyptogena_seq_03': 'Calyptogena_magnifica',
        
        # Note: novel species sequences are intentionally NOT included here
        # This simulates the real-world scenario where new species are unknown
    }
    
    logger.info(f"Created known taxa mapping for {len(known_taxa)} sequences")
    return known_taxa

def example_1_basic_novel_species_discovery():
    """
    Example 1: Basic novel species discovery workflow.
    
    This example shows how to:
    1. Load sequences
    2. Generate FCGR matrices
    3. Perform clustering
    4. Identify novel species candidates
    """
    logger.info("=" * 60)
    logger.info("EXAMPLE 1: Basic Novel Species Discovery")
    logger.info("=" * 60)
    
    # Create synthetic data
    sequences = create_synthetic_deep_sea_data()
    known_taxa = create_known_taxa_mapping()
    
    # Initialize discovery pipeline
    discovery = NovelSpeciesDiscovery(
        k=6,                           # k-mer length for FCGR
        fcgr_resolution=64,            # Lower resolution for faster processing
        clustering_algorithm='dbscan', # Density-based clustering
        min_cluster_size=3,            # At least 3 sequences per cluster
        confidence_threshold=0.6       # 60% confidence threshold
    )
    
    # Run complete discovery pipeline
    results = discovery.run_complete_pipeline(
        sequences=sequences,
        known_taxa=known_taxa,
        save_results=True,
        output_dir="example_1_results"
    )
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"NOVEL SPECIES DISCOVERY RESULTS")
    print(f"{'='*50}")
    print(f"Total sequences analyzed: {results.total_sequences}")
    print(f"Clusters found: {results.n_clusters}")
    print(f"Novel species candidates: {results.n_novel_candidates}")
    print(f"Processing time: {results.processing_time:.2f} seconds")
    
    if results.candidates:
        print(f"\nTOP NOVEL SPECIES CANDIDATES:")
        print(f"{'-'*50}")
        for i, candidate in enumerate(results.candidates[:3], 1):
            print(f"{i}. Cluster {candidate.cluster_id}")
            print(f"   Size: {candidate.size} sequences")
            print(f"   Confidence: {candidate.confidence:.3f}")
            print(f"   Validation Score: {candidate.validation_score:.3f}")
            print(f"   Example sequences: {candidate.sequences[:3]}")
            print(f"   Pattern consistency: {candidate.fcgr_patterns.get('pattern_consistency', 'N/A'):.3f}")
            print()
    
    return results

def example_2_parameter_optimization():
    """
    Example 2: Parameter optimization and comparison.
    
    This example shows how to optimize clustering parameters
    and compare different algorithms.
    """
    logger.info("=" * 60)
    logger.info("EXAMPLE 2: Parameter Optimization & Algorithm Comparison")
    logger.info("=" * 60)
    
    sequences = create_synthetic_deep_sea_data()
    known_taxa = create_known_taxa_mapping()
    
    # Test different clustering algorithms
    algorithms = [
        ('dbscan', {'eps': 0.3, 'min_samples': 3}),
        ('hierarchical', {'n_clusters': 5}),
        ('kmeans', {'n_clusters': 5})
    ]
    
    results_comparison = {}
    
    for algorithm, params in algorithms:
        logger.info(f"Testing {algorithm} with parameters: {params}")
        
        discovery = NovelSpeciesDiscovery(
            k=6,
            fcgr_resolution=32,  # Smaller for speed
            clustering_algorithm=algorithm,
            min_cluster_size=2,
            confidence_threshold=0.5
        )
        
        # Run pipeline
        results = discovery.run_complete_pipeline(
            sequences=sequences,
            known_taxa=known_taxa,
            save_results=True,
            output_dir=f"example_2_{algorithm}_results"
        )
        
        results_comparison[algorithm] = {
            'n_clusters': results.n_clusters,
            'n_candidates': results.n_novel_candidates,
            'processing_time': results.processing_time,
            'silhouette_score': results.clustering_result.silhouette_score
        }
    
    # Print comparison
    print(f"\n{'='*60}")
    print(f"ALGORITHM COMPARISON RESULTS")
    print(f"{'='*60}")
    print(f"{'Algorithm':<12} {'Clusters':<10} {'Candidates':<12} {'Time (s)':<10} {'Silhouette':<12}")
    print(f"{'-'*60}")
    
    for algorithm, metrics in results_comparison.items():
        print(f"{algorithm:<12} {metrics['n_clusters']:<10} {metrics['n_candidates']:<12} "
              f"{metrics['processing_time']:<10.2f} {metrics['silhouette_score']:<12.3f}")
    
    return results_comparison

def example_3_fcgr_visualization():
    """
    Example 3: FCGR pattern visualization and analysis.
    
    This example demonstrates how to visualize FCGR patterns
    to understand sequence characteristics.
    """
    logger.info("=" * 60)
    logger.info("EXAMPLE 3: FCGR Pattern Visualization")
    logger.info("=" * 60)
    
    sequences = create_synthetic_deep_sea_data()
    
    # Initialize discovery pipeline
    discovery = NovelSpeciesDiscovery(
        k=4,  # Lower k for clearer visualization
        fcgr_resolution=64,
        clustering_algorithm='dbscan'
    )
    
    # Load and process sequences
    discovery.load_sequences(sequences=sequences)
    fcgr_data = discovery.generate_fcgr_matrices()
    
    # Create visualizations
    import matplotlib.pyplot as plt
    
    # Select representative sequences
    viz_sequences = {
        'known_bathymodiolus': sequences['bathymodiolus_seq_01'],
        'known_alvinella': sequences['alvinella_seq_01'], 
        'novel_hydrothermal': sequences['novel_hydrothermal_1_seq_01'],
        'novel_cold_seep': sequences['novel_cold_seep_1_seq_01']
    }
    
    # Generate FCGR for visualization
    viz_fcgr = {}
    for name, seq in viz_sequences.items():
        if any(key.startswith(name.split('_')[-1]) for key in fcgr_data.keys()):
            # Find matching key
            for key in fcgr_data.keys():
                if name.split('_')[-1] in key:
                    viz_fcgr[name] = fcgr_data[key]
                    break
    
    if viz_fcgr:
        # Compare FCGR patterns
        fig = discovery.fcgr_generator.compare_fcgr_matrices(
            viz_fcgr, 
            max_plots=4
        )
        fig.suptitle("FCGR Patterns: Known vs Novel Species", fontsize=16)
        plt.savefig("example_3_fcgr_comparison.png", dpi=300, bbox_inches='tight')
        plt.close()
        logger.info("FCGR visualization saved to example_3_fcgr_comparison.png")
    
    # Analyze FCGR statistics
    fcgr_stats = discovery._calculate_fcgr_ensemble_statistics()
    
    print(f"\n{'='*50}")
    print(f"FCGR PATTERN ANALYSIS")
    print(f"{'='*50}")
    print(f"Total sequences: {fcgr_stats['n_sequences']}")
    print(f"Mean entropy: {fcgr_stats['mean_entropy']:.3f} ± {fcgr_stats['entropy_std']:.3f}")
    print(f"Mean complexity: {fcgr_stats['mean_complexity']:.3f} ± {fcgr_stats['complexity_std']:.3f}")
    print(f"Mean sparsity: {fcgr_stats['mean_sparsity']:.3f}")
    
    return fcgr_stats

def example_4_integrated_pipeline():
    """
    Example 4: Integration with supervised learning pipeline.
    
    This example shows how to combine supervised learning (CNN)
    with unsupervised novel species discovery.
    """
    logger.info("=" * 60)
    logger.info("EXAMPLE 4: Integrated Supervised + Unsupervised Pipeline")
    logger.info("=" * 60)
    
    # Create temporary FASTQ files for realistic example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create synthetic FASTQ files
        sequences = create_synthetic_deep_sea_data()
        fastq_files = []
        
        for i, (seq_name, sequence) in enumerate(sequences.items()):
            fastq_file = temp_path / f"{seq_name}.fastq"
            
            # Write FASTQ format
            with open(fastq_file, 'w') as f:
                f.write(f"@{seq_name}\n")
                f.write(f"{sequence}\n")
                f.write("+\n")
                f.write("I" * len(sequence) + "\n")  # High quality scores
            
            fastq_files.append(str(fastq_file))
        
        # Create taxonomic labels file
        known_taxa = create_known_taxa_mapping()
        labels_file = temp_path / "taxonomic_labels.csv"
        
        with open(labels_file, 'w') as f:
            f.write("sequence_name,taxonomic_label\n")
            for seq_name, taxon in known_taxa.items():
                f.write(f"{seq_name},{taxon}\n")
        
        # Configure integrated pipeline
        config = {
            'kmer_length': 6,
            'min_quality': 20,
            'min_kmer_frequency': 2,
            'output_dir': 'example_4_integrated_results',
            'epochs': 10,  # Reduced for demo
            'batch_size': 8,
            'validation_split': 0.2,
            
            # Enable novel species discovery
            'enable_novel_discovery': True,
            'novel_discovery_config': {
                'k': 6,
                'fcgr_resolution': 32,  # Smaller for speed
                'clustering_algorithm': 'dbscan',
                'min_cluster_size': 2,
                'confidence_threshold': 0.6
            }
        }
        
        # Run integrated pipeline
        pipeline = RealWorldTrainingPipeline(config)
        
        results = pipeline.run_complete_pipeline(
            fastq_files=fastq_files,
            labels_file=str(labels_file)
        )
        
        # Print results
        print(f"\n{'='*60}")
        print(f"INTEGRATED PIPELINE RESULTS")
        print(f"{'='*60}")
        print(f"Samples processed: {results['num_samples']}")
        print(f"Features extracted: {results['num_features']}")
        
        if 'num_classes' in results:
            print(f"CNN classes trained: {results['num_classes']}")
            print(f"Class names: {results['class_names']}")
        
        if 'novel_species_discovery' in results:
            novel_results = results['novel_species_discovery']
            print(f"\nNovel Species Discovery:")
            print(f"  Sequences analyzed: {novel_results['total_sequences']}")
            print(f"  Clusters found: {novel_results['n_clusters']}")
            print(f"  Novel candidates: {novel_results['n_novel_candidates']}")
            print(f"  Processing time: {novel_results['processing_time']:.2f}s")
            
            if novel_results['candidates']:
                print(f"  Top candidate: Cluster {novel_results['candidates'][0]['cluster_id']} "
                      f"(size: {novel_results['candidates'][0]['size']}, "
                      f"confidence: {novel_results['candidates'][0]['confidence']:.3f})")
        
        return results

def example_5_real_world_simulation():
    """
    Example 5: Realistic deep-sea expedition scenario.
    
    This example simulates analyzing samples from a deep-sea expedition
    where you expect to find both known and novel species.
    """
    logger.info("=" * 60)
    logger.info("EXAMPLE 5: Deep-Sea Expedition Simulation")
    logger.info("=" * 60)
    
    # Simulate expedition samples with realistic diversity
    expedition_samples = {}
    
    # Station 1: Hydrothermal vent (high novelty expected)
    station1_patterns = {
        'known_vent_species': 'ATCGATCGATCGATCGATCGATCGATCG',
        'novel_vent_1': 'ATGCATGCATGCATGCATGCATGCATGC',
        'novel_vent_2': 'TGCATGCATGCATGCATGCATGCATGCA'
    }
    
    # Station 2: Cold seep (moderate novelty)
    station2_patterns = {
        'known_seep_species': 'GCTAGCTAGCTAGCTAGCTAGCTAGCTA',
        'novel_seep_1': 'AGTCAGTCAGTCAGTCAGTCAGTCAGTC'
    }
    
    # Station 3: Abyssal plain (low novelty, mostly known)
    station3_patterns = {
        'known_abyssal_1': 'CGTACGTACGTACGTACGTACGTACGTA',
        'known_abyssal_2': 'TACGTACGTACGTACGTACGTACGTACG'
    }
    
    stations = [
        ('station1_hydrothermal_vent', station1_patterns),
        ('station2_cold_seep', station2_patterns),
        ('station3_abyssal_plain', station3_patterns)
    ]
    
    # Generate sequences for each station
    for station_name, patterns in stations:
        for species_name, pattern in patterns.items():
            # Create 3-7 sequences per species
            num_seqs = np.random.randint(3, 8)
            
            for i in range(num_seqs):
                seq_name = f"{station_name}_{species_name}_seq_{i+1:02d}"
                
                # Create sequence with variations
                sequence = pattern * 6  # ~200bp sequences
                sequence_list = list(sequence)
                
                # Add mutations
                num_mutations = max(1, len(sequence) // 40)
                for _ in range(num_mutations):
                    pos = np.random.randint(0, len(sequence_list))
                    sequence_list[pos] = np.random.choice(['A', 'T', 'C', 'G'])
                
                expedition_samples[seq_name] = ''.join(sequence_list)
    
    # Define known taxa (only some species are in "database")
    known_taxa = {}
    for seq_name in expedition_samples.keys():
        if 'known_' in seq_name:
            if 'vent' in seq_name:
                known_taxa[seq_name] = 'Alvinella_pompejana'
            elif 'seep' in seq_name:
                known_taxa[seq_name] = 'Bathymodiolus_thermophilus'
            elif 'abyssal' in seq_name:
                species_num = '1' if 'abyssal_1' in seq_name else '2'
                known_taxa[seq_name] = f'Xenophyophore_sp_{species_num}'
    
    logger.info(f"Simulated expedition with {len(expedition_samples)} samples from {len(stations)} stations")
    logger.info(f"Known species: {len(known_taxa)} sequences")
    logger.info(f"Unknown species: {len(expedition_samples) - len(known_taxa)} sequences")
    
    # Run discovery pipeline
    discovery = NovelSpeciesDiscovery(
        k=6,
        fcgr_resolution=64,
        clustering_algorithm='dbscan',
        min_cluster_size=3,
        confidence_threshold=0.7
    )
    
    results = discovery.run_complete_pipeline(
        sequences=expedition_samples,
        known_taxa=known_taxa,
        save_results=True,
        output_dir="example_5_expedition_results"
    )
    
    # Analyze results by station
    print(f"\n{'='*60}")
    print(f"DEEP-SEA EXPEDITION ANALYSIS RESULTS")
    print(f"{'='*60}")
    
    # Count sequences by station
    station_counts = {}
    for seq_name in expedition_samples.keys():
        station = seq_name.split('_')[0]
        station_counts[station] = station_counts.get(station, 0) + 1
    
    print(f"Expedition Summary:")
    for station, count in station_counts.items():
        station_display = station.replace('_', ' ').title()
        print(f"  {station_display}: {count} sequences")
    
    print(f"\nDiscovery Results:")
    print(f"  Total clusters: {results.n_clusters}")
    print(f"  Novel species candidates: {results.n_novel_candidates}")
    print(f"  Processing time: {results.processing_time:.2f}s")
    
    if results.candidates:
        print(f"\nNovel Species by Confidence:")
        for i, candidate in enumerate(results.candidates, 1):
            # Analyze which stations the candidate sequences come from
            stations_represented = {}
            for seq in candidate.sequences:
                station = seq.split('_')[0]
                stations_represented[station] = stations_represented.get(station, 0) + 1
            
            print(f"  {i}. Cluster {candidate.cluster_id} (confidence: {candidate.confidence:.3f})")
            print(f"     Size: {candidate.size} sequences")
            print(f"     Stations: {dict(stations_represented)}")
            
            # Predict which station type this might be from
            most_common_station = max(stations_represented, key=stations_represented.get)
            print(f"     Likely habitat: {most_common_station.replace('_', ' ').title()}")
            print()
    
    return results

def run_all_examples():
    """Run all examples in sequence."""
    logger.info("Starting comprehensive novel species discovery examples...")
    
    examples = [
        ("Basic Discovery", example_1_basic_novel_species_discovery),
        ("Parameter Optimization", example_2_parameter_optimization),
        ("FCGR Visualization", example_3_fcgr_visualization),
        ("Integrated Pipeline", example_4_integrated_pipeline),
        ("Deep-Sea Expedition", example_5_real_world_simulation)
    ]
    
    results = {}
    
    for name, example_func in examples:
        try:
            logger.info(f"\n{'*'*80}")
            logger.info(f"Running {name} Example...")
            logger.info(f"{'*'*80}")
            
            result = example_func()
            results[name] = result
            
            logger.info(f"{name} example completed successfully!")
            
        except Exception as e:
            logger.error(f"Error in {name} example: {e}")
            results[name] = {'error': str(e)}
    
    # Print final summary
    print(f"\n{'='*80}")
    print(f"ALL EXAMPLES SUMMARY")
    print(f"{'='*80}")
    
    for name, result in results.items():
        if isinstance(result, dict) and 'error' in result:
            print(f"{name}: FAILED - {result['error']}")
        else:
            print(f"{name}: SUCCESS")
    
    return results

if __name__ == "__main__":
    # Set random seed for reproducible results
    np.random.seed(42)
    
    print("Deep-Sea eDNA Novel Species Discovery Examples")
    print("=" * 50)
    print("Choose an example to run:")
    print("1. Basic novel species discovery")
    print("2. Parameter optimization")
    print("3. FCGR visualization")
    print("4. Integrated pipeline")
    print("5. Deep-sea expedition simulation")
    print("6. Run all examples")
    
    try:
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            example_1_basic_novel_species_discovery()
        elif choice == '2':
            example_2_parameter_optimization()
        elif choice == '3':
            example_3_fcgr_visualization()
        elif choice == '4':
            example_4_integrated_pipeline()
        elif choice == '5':
            example_5_real_world_simulation()
        elif choice == '6':
            run_all_examples()
        else:
            print("Invalid choice. Running basic example...")
            example_1_basic_novel_species_discovery()
            
    except KeyboardInterrupt:
        print("\nExamples interrupted by user.")
    except Exception as e:
        logger.error(f"Error running examples: {e}")
        print("Please check the logs for more details.")