"""
Novel Species Discovery Pipeline
===============================

This module integrates FCGR generation with clustering analysis to create
a complete pipeline for discovering novel species in deep-sea eDNA samples.
It combines the power of Frequency Chaos Game Representation with advanced
clustering algorithms to identify potential new taxa.

Key Features:
- End-to-end pipeline from FASTQ to novel species candidates
- Integration of FCGR and clustering algorithms
- Confidence scoring and statistical validation
- Comprehensive visualization and reporting
- Real-world ready for marine biodiversity research

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import numpy as np
from numpy.typing import NDArray
import matplotlib.pyplot as plt
from typing import List, Dict, Tuple, Optional, Union, Any, Protocol, runtime_checkable, Iterable, TypedDict
from typing import Set
import logging
from pathlib import Path
from dataclasses import dataclass, asdict
import json
import pandas as pd
from datetime import datetime
# Removed unused 'warnings' import

# BioPython imports with type hints
try:
    from Bio import SeqIO
    from Bio.SeqRecord import SeqRecord
    from Bio.Seq import Seq
except ImportError:
    print("⚠️ BioPython not installed. Install with: pip install biopython")
    SeqRecord = Any  # Fallback type
    Seq = Any

FCGRMatrix = NDArray[Any]

@runtime_checkable
class FCGRGeneratorProto(Protocol):
    """Protocol capturing the minimal interface we rely on for FCGR generation."""
    k: int
    resolution: int
    def generate_fcgr(self, sequence: str, normalize: bool = True) -> FCGRMatrix: ...  # type: ignore[override]
    def calculate_fcgr_statistics(self, matrix: FCGRMatrix) -> Dict[str, Any]: ...
    def compare_fcgr_matrices(self, matrices: Dict[str, FCGRMatrix]) -> Any: ...

@runtime_checkable
class ClusteringFrameworkProto(Protocol):
    """Protocol for the clustering framework methods used here."""
    def preprocess_data(self, data: FCGRMatrix, method: str = 'standard', reduce_dimensions: bool = True, n_components: Optional[int] = None) -> FCGRMatrix: ...
    def optimize_dbscan_parameters(self, data: FCGRMatrix) -> Dict[str, Any]: ...
    def dbscan_clustering(self, data: FCGRMatrix, **params: Any) -> Any: ...
    def hierarchical_clustering(self, data: FCGRMatrix, **params: Any) -> Any: ...
    def kmeans_clustering(self, data: FCGRMatrix, **params: Any) -> Any: ...
    def identify_novel_species_candidates(self, labels: Iterable[int], sequence_names: List[str], known_taxa: Dict[str, str], min_cluster_size: int) -> List[Dict[str, Any]]: ...
    def generate_clustering_report(self, result: Any, sequence_names: List[str]) -> str: ...
    def visualize_clusters(self, data: FCGRMatrix, labels: Iterable[int], sequence_names: List[str], method: str = 'pca', title: str = '') -> Any: ...

# Attempt to import concrete implementations; fall back gracefully while retaining Protocol types for Pylance
try:  # Local relative imports
    from .frequency_chaos_game import FCGRGenerator as FCGRGeneratorImpl
    from .unsupervised_clustering import UnsupervisedClustering as UnsupervisedClusteringImpl, ClusteringResult  # type: ignore
    imports_available = True
except Exception:
    try:  # Alternate package-style imports
        from src.models.frequency_chaos_game import FCGRGenerator as FCGRGeneratorImpl
        from src.models.unsupervised_clustering import UnsupervisedClustering as UnsupervisedClusteringImpl, ClusteringResult  # type: ignore
        imports_available = True
    except Exception:
        print("⚠️ FCGR or clustering modules not available; using Protocol fallbacks")
        imports_available = False
        FCGRGeneratorImpl = None  # type: ignore
        UnsupervisedClusteringImpl = None  # type: ignore
        ClusteringResult = Any  # type: ignore


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle numpy types."""
    def default(self, o: Any) -> Any:
        if isinstance(o, np.integer):
            return int(o)
        elif isinstance(o, np.floating):
            return float(o)
        elif isinstance(o, np.ndarray):
            return o.tolist()
        elif isinstance(o, np.bool_):
            return bool(o)
        elif hasattr(o, 'item'):
            try:
                return o.item()
            except (ValueError, AttributeError):
                return str(o)
        return super().default(o)


# Remove duplicate direct imports that caused redeclaration; use previously attempted imports

# (Removed unused 'os' and PathlibPath alias imports)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class NovelSpeciesCandidate:
    """Data class for novel species candidate information."""
    cluster_id: int
    sequences: List[str]
    size: int
    confidence: float
    fcgr_patterns: Dict[str, Any]
    statistical_evidence: Dict[str, float]
    phylogenetic_distance: Optional[float] = None
    validation_score: Optional[float] = None

@dataclass
class DiscoveryResults:
    """Data class for complete discovery pipeline results."""
    total_sequences: int
    n_clusters: int
    n_novel_candidates: int
    candidates: List[NovelSpeciesCandidate]
    clustering_result: Any  # ClusteringResult type may not be available
    fcgr_statistics: Dict[str, Any]
    pipeline_parameters: Dict[str, Any]
    processing_time: float
    timestamp: str

class NovelSpeciesDiscovery:
    """
    Complete pipeline for novel species discovery using FCGR and clustering.
    
    This class orchestrates the entire workflow from DNA sequences to
    validated novel species candidates with confidence scores.
    """
    
    def __init__(self, 
                 k: int = 6,
                 fcgr_resolution: int = 128,
                 clustering_algorithm: str = 'dbscan',
                 min_cluster_size: int = 3,
                 confidence_threshold: float = 0.7):
        """
        Initialize novel species discovery pipeline.
        
        Args:
            k: k-mer length for FCGR
            fcgr_resolution: Resolution of FCGR matrices
            clustering_algorithm: Clustering algorithm ('dbscan', 'hierarchical', 'kmeans')
            min_cluster_size: Minimum size for novel species cluster
            confidence_threshold: Minimum confidence for novel species candidates
        """
        self.k = k
        self.fcgr_resolution = fcgr_resolution
        self.clustering_algorithm = clustering_algorithm
        self.min_cluster_size = min_cluster_size
        self.confidence_threshold = confidence_threshold
        
        # Initialize components
        if imports_available:
            try:
                self.fcgr_generator: Optional[FCGRGeneratorProto] = FCGRGeneratorImpl(k=k, resolution=fcgr_resolution)  # type: ignore[assignment]
            except Exception as e:  # Defensive: keep pipeline usable
                logger.warning(f"Failed to initialize FCGRGenerator implementation: {e}")
                self.fcgr_generator = None
            try:
                self.clustering_framework: Optional[ClusteringFrameworkProto] = UnsupervisedClusteringImpl()  # type: ignore[assignment]
            except Exception as e:
                logger.warning(f"Failed to initialize UnsupervisedClustering implementation: {e}")
                self.clustering_framework = None
        else:
            # Fallback initialization with explicit Optional typing
            self.fcgr_generator = None
            self.clustering_framework = None
        
        # Storage for results and analysis
        self.discovery_history: List[DiscoveryResults] = []
        self.fcgr_data: Dict[str, FCGRMatrix] = {}
        self.processed_sequences: Dict[str, str] = {}
        
        logger.info(f"Novel Species Discovery pipeline initialized: "
                   f"k={k}, resolution={fcgr_resolution}, algorithm={clustering_algorithm}")
    
    def load_sequences(self, 
                      fastq_files: Optional[List[Union[str, Path]]] = None,
                      fasta_file: Optional[Union[str, Path]] = None,
                      sequences: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Load DNA sequences from various sources."""
        processed_sequences: Dict[str, str] = {}
        
        # Load from FASTQ files
        if fastq_files:
            logger.info(f"Loading sequences from {len(fastq_files)} FASTQ files")
            for fastq_file in fastq_files:
                try:
                    # Simple FASTQ loading implementation
                    file_sequences = self._load_fastq_sequences(fastq_file)
                    
                    # Clean and filter sequences
                    for seq_id, sequence in file_sequences.items():
                        cleaned_seq = self._clean_sequence(sequence)
                        if self._is_valid_sequence(cleaned_seq):
                            processed_sequences[seq_id] = cleaned_seq
                        
                except Exception as e:
                    logger.error(f"Error loading FASTQ file {fastq_file}: {e}")
                    continue
        
        # Load from FASTA file
        if fasta_file:
            logger.info(f"Loading sequences from FASTA file: {fasta_file}")
            try:
                for record in SeqIO.parse(fasta_file, "fasta"):  # type: ignore
                    cleaned_seq = self._clean_sequence(str(record.seq))  # type: ignore
                    if self._is_valid_sequence(cleaned_seq):
                        processed_sequences[record.id] = cleaned_seq  # type: ignore
            except Exception as e:
                logger.error(f"Error loading FASTA file {fasta_file}: {e}")
        
        # Load from direct sequences
        if sequences:
            logger.info(f"Processing {len(sequences)} provided sequences")
            for seq_name, sequence in sequences.items():
                cleaned_seq = self._clean_sequence(sequence)
                if self._is_valid_sequence(cleaned_seq):
                    processed_sequences[seq_name] = cleaned_seq
        
        self.processed_sequences = processed_sequences
        logger.info(f"Successfully loaded {len(processed_sequences)} valid sequences")
        return processed_sequences
    
    def _load_fastq_sequences(self, fastq_file: Union[str, Path]) -> Dict[str, str]:
        """Load sequences from FASTQ file."""
        sequences: Dict[str, str] = {}
        try:
            with open(fastq_file, 'r') as f:
                seq_id = None
                sequence = None
                line_count = 0
                
                for line in f:
                    line = line.strip()
                    line_count += 1
                    
                    if line_count % 4 == 1:  # Sequence ID line
                        seq_id = line[1:] if line.startswith('@') else line
                    elif line_count % 4 == 2:  # Sequence line
                        sequence = line
                        if seq_id and sequence:
                            sequences[seq_id] = sequence
                            
        except Exception as e:
            logger.error(f"Error reading FASTQ file {fastq_file}: {e}")
            
        return sequences
    
    def _clean_sequence(self, sequence: str) -> str:
        """Clean and standardize DNA sequence."""
        # Convert to uppercase and remove non-DNA characters
        cleaned = ''.join(c for c in sequence.upper() if c in 'ATCG')
        return cleaned
    
    def _is_valid_sequence(self, sequence: str, min_length: int = 100) -> bool:
        """Check if sequence is valid for analysis."""
        return len(sequence) >= min_length and len(sequence) >= self.k
    
    def generate_fcgr_matrices(self, sequences: Optional[Dict[str, str]] = None) -> Dict[str, FCGRMatrix]:
        """
        Generate FCGR matrices for all sequences.
        
        Args:
            sequences: Optional sequences dict (uses loaded sequences if None)
            
        Returns:
            Dictionary mapping sequence names to FCGR matrices
        """
        if self.fcgr_generator is None:
            raise RuntimeError("FCGR generator not initialized; cannot generate matrices")
        if sequences is None:
            sequences = self.processed_sequences
        
        if not sequences:
            raise ValueError("No sequences available. Load sequences first.")
        
        logger.info(f"Generating FCGR matrices for {len(sequences)} sequences")
        
        # Generate FCGR matrices one by one since batch method doesn't exist
        fcgr_data: Dict[str, FCGRMatrix] = {}
        for seq_id, sequence in sequences.items():
            try:
                fcgr_matrix = self.fcgr_generator.generate_fcgr(sequence, normalize=True)  # type: ignore[union-attr]
                fcgr_data[seq_id] = fcgr_matrix
            except Exception as e:
                logger.warning(f"Failed to generate FCGR for sequence {seq_id}: {e}")
                continue
        
        self.fcgr_data = fcgr_data
        
        # Calculate global FCGR statistics
        fcgr_stats = self._calculate_fcgr_ensemble_statistics()
        
        logger.info(f"FCGR generation complete. Statistics: {fcgr_stats}")
        return self.fcgr_data
    
    def _calculate_fcgr_ensemble_statistics(self) -> Dict[str, Any]:
        """Calculate statistics across all FCGR matrices."""
        if not self.fcgr_data:
            return {}
        
        all_matrices: List[FCGRMatrix] = list(self.fcgr_data.values())
        
        # Calculate per-sequence statistics
        per_seq_stats: List[Dict[str, Any]] = []
        for name, matrix in self.fcgr_data.items():
            if self.fcgr_generator is None:
                raise RuntimeError("FCGR generator not initialized; cannot calculate statistics")
            stats = self.fcgr_generator.calculate_fcgr_statistics(matrix)  # type: ignore[union-attr]
            stats['sequence_name'] = name  # type: ignore
            per_seq_stats.append(stats)  # type: ignore
        
        # Calculate ensemble statistics
        ensemble_stats: Dict[str, Any] = {
            'n_sequences': len(all_matrices),
            'mean_entropy': float(np.mean([s['entropy'] for s in per_seq_stats])),
            'mean_complexity': float(np.mean([s['complexity'] for s in per_seq_stats])),
            'mean_sparsity': float(np.mean([s['sparsity'] for s in per_seq_stats])),
            'entropy_std': float(np.std([s['entropy'] for s in per_seq_stats])),
            'complexity_std': float(np.std([s['complexity'] for s in per_seq_stats])),
            'per_sequence_stats': per_seq_stats
        }
        
        # (Removed stray FCGRMatrix reassignment)
        return ensemble_stats
    
    def perform_clustering(self, 
                          optimization_mode: str = 'auto',
                          custom_parameters: Optional[Dict[str, Any]] = None) -> Any:  # ClusteringResult
        """
        Perform clustering analysis on FCGR data.
        
        Args:
            optimization_mode: 'auto' for parameter optimization, 'manual' for custom params
            custom_parameters: Custom clustering parameters
            
        Returns:
            ClusteringResult object
        """
        if self.clustering_framework is None:
            raise RuntimeError("Clustering framework not initialized; cannot perform clustering")
        if not self.fcgr_data:
            raise ValueError("No FCGR data available. Generate FCGR matrices first.")
        
        # Prepare data matrix
        sequence_names = list(self.fcgr_data.keys())
        feature_matrices = [self.fcgr_data[name].flatten() for name in sequence_names]
        data_matrix = np.array(feature_matrices)
        
        logger.info(f"Clustering data shape: {data_matrix.shape}")
        
        # Preprocess data
        processed_data = self.clustering_framework.preprocess_data(  # type: ignore[union-attr]
            data_matrix, 
            method='standard',
            reduce_dimensions=True,
            n_components=None  # Let preprocessing method handle adaptive sizing
        )
        
        # Perform clustering
        if self.clustering_algorithm == 'dbscan':
            if optimization_mode == 'auto':
                logger.info("Optimizing DBSCAN parameters...")
                optimization_result = self.clustering_framework.optimize_dbscan_parameters(processed_data)  # type: ignore[union-attr]
                clustering_result = optimization_result['best_result']
            else:
                params = custom_parameters or {'eps': 0.5, 'min_samples': 5}
                clustering_result = self.clustering_framework.dbscan_clustering(processed_data, **params)  # type: ignore[union-attr]
        
        elif self.clustering_algorithm == 'hierarchical':
            params = custom_parameters or {'n_clusters': 5, 'linkage_method': 'ward'}
            clustering_result = self.clustering_framework.hierarchical_clustering(processed_data, **params)  # type: ignore[union-attr]
        
        elif self.clustering_algorithm == 'kmeans':
            params = custom_parameters or {'n_clusters': 5}
            clustering_result = self.clustering_framework.kmeans_clustering(processed_data, **params)  # type: ignore[union-attr]
        
        else:
            raise ValueError(f"Unknown clustering algorithm: {self.clustering_algorithm}")
        
        logger.info(f"Clustering complete: {clustering_result.n_clusters} clusters found")
        return clustering_result
    
    class BasicCandidate(TypedDict, total=False):
        cluster_id: int
        sequences: List[str]
        size: int
        confidence: float
        # Additional keys possibly returned by identify_novel_species_candidates
        stats: Dict[str, Any]

    def identify_novel_candidates(self, 
                                clustering_result: Any,  # ClusteringResult type may not be available
                                known_taxa: Optional[Dict[str, str]] = None,
                                reference_sequences: Optional[Dict[str, str]] = None) -> List[NovelSpeciesCandidate]:
        """
        Identify novel species candidates from clustering results.
        
        Args:
            clustering_result: Results from clustering analysis
            known_taxa: Mapping of sequence names to known taxonomic labels
            reference_sequences: Reference sequences for distance calculation
            
        Returns:
            List of novel species candidates
        """
        if known_taxa is None:
            known_taxa = {}
        
        sequence_names = list(self.fcgr_data.keys())
        
        # Get basic novel candidates from clustering framework
        if self.clustering_framework is None:
            raise RuntimeError("Clustering framework not initialized; cannot identify candidates")
        basic_candidates = self.clustering_framework.identify_novel_species_candidates(  # type: ignore[union-attr]
            clustering_result.labels,
            sequence_names,
            known_taxa,
            min_cluster_size=self.min_cluster_size
        )

        # Enhance candidates with additional analysis
        enhanced_candidates: List[NovelSpeciesCandidate] = []

        for candidate in basic_candidates:
            if candidate['confidence'] < self.confidence_threshold:
                continue
            
            # Calculate FCGR pattern characteristics
            cluster_fcgr_matrices = [self.fcgr_data[seq] for seq in candidate['sequences']]
            fcgr_patterns = self._analyze_cluster_fcgr_patterns(cluster_fcgr_matrices)
            
            # Calculate statistical evidence
            statistical_evidence = self._calculate_statistical_evidence(
                candidate, clustering_result, known_taxa
            )
            
            # Calculate phylogenetic distance (if reference sequences available)
            phylogenetic_distance = None
            if reference_sequences:
                phylogenetic_distance = self._estimate_phylogenetic_distance(
                    candidate['sequences'], reference_sequences
                )
            
            # Create enhanced candidate
            enhanced_candidate = NovelSpeciesCandidate(
                cluster_id=candidate['cluster_id'],
                sequences=candidate['sequences'],
                size=candidate['size'],
                confidence=candidate['confidence'],
                fcgr_patterns=fcgr_patterns,
                statistical_evidence=statistical_evidence,
                phylogenetic_distance=phylogenetic_distance,
                validation_score=statistical_evidence.get('validation_score', 0.0)
            )
            
            enhanced_candidates.append(enhanced_candidate)
        
        # Sort by confidence score
        enhanced_candidates.sort(key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Identified {len(enhanced_candidates)} high-confidence novel species candidates")
        return enhanced_candidates
    
    def _analyze_cluster_fcgr_patterns(self, fcgr_matrices: List[FCGRMatrix]) -> Dict[str, Any]:
        """Analyze FCGR patterns within a cluster."""
        if not fcgr_matrices:
            return {}
        
        # Stack matrices for analysis
        stacked_matrices = np.stack(fcgr_matrices)
        
        # Calculate pattern statistics
        pattern_stats: Dict[str, Any] = {
            'mean_matrix': np.mean(stacked_matrices, axis=0),
            'std_matrix': np.std(stacked_matrices, axis=0),
            'pattern_consistency': 1.0 - np.mean(np.std(stacked_matrices, axis=0)),
            'dominant_regions': self._identify_dominant_regions(np.mean(stacked_matrices, axis=0)),
            'pattern_diversity': np.mean([
                self.fcgr_generator.calculate_fcgr_statistics(matrix)['entropy']  # type: ignore[union-attr]
                for matrix in fcgr_matrices
            ])
        }
        
        return pattern_stats
    
    def _identify_dominant_regions(self, mean_matrix: FCGRMatrix, top_k: int = 5) -> List[Tuple[int, int]]:
        """Identify dominant regions in FCGR pattern."""
        # Find coordinates of highest frequency regions
        flat_indices = np.argsort(mean_matrix.flatten())[-top_k:]
        coords: List[Tuple[int, int]] = []
        for raw_idx in flat_indices:
            r, c = np.unravel_index(int(raw_idx), mean_matrix.shape)
            coords.append((int(r), int(c)))
        return coords
    
    def _calculate_statistical_evidence(self, 
                                      candidate: Dict[str, Any],
                                      clustering_result: Any,  # ClusteringResult type may not be available
                                      known_taxa: Dict[str, str]) -> Dict[str, float]:
        """Calculate statistical evidence for novel species candidacy."""
        
        # Cluster separation score (based on silhouette analysis)
        cluster_labels = clustering_result.labels
        candidate_mask = cluster_labels == candidate['cluster_id']
        
        # Calculate intra-cluster vs inter-cluster distances
        candidate_sequences = candidate['sequences']
        candidate_fcgr = [self.fcgr_data[seq].flatten() for seq in candidate_sequences]
        
        if len(candidate_fcgr) > 1:
            intra_cluster_distances: List[float] = []
            for i in range(len(candidate_fcgr)):
                for j in range(i+1, len(candidate_fcgr)):
                    dist = float(np.linalg.norm(candidate_fcgr[i] - candidate_fcgr[j]))
                    intra_cluster_distances.append(dist)
            
            mean_intra_distance = np.mean(intra_cluster_distances) if intra_cluster_distances else 0
        else:
            mean_intra_distance = 0
        
        # Consistency score
        consistency_score = 1.0 / (1.0 + mean_intra_distance)
        
        # Novelty score (based on distance to known taxa clusters)
        novelty_score = self._calculate_novelty_score(candidate, known_taxa, cluster_labels)
        
        # Validation score (composite)
        validation_score = (consistency_score * 0.4 + novelty_score * 0.4 + candidate['confidence'] * 0.2)
        
        return {
            'consistency_score': float(consistency_score),
            'novelty_score': float(novelty_score),
            'validation_score': float(validation_score),
            'mean_intra_distance': float(mean_intra_distance),
            'cluster_separation': float(getattr(clustering_result, 'silhouette_score', 0.0))
        }
    
    def _calculate_novelty_score(self, candidate: Dict[str, Any], 
                               known_taxa: Dict[str, str], 
                               cluster_labels: NDArray[Any]) -> float:
        """Calculate how novel this candidate is compared to known taxa."""
        
        if not known_taxa:
            return 1.0  # Maximum novelty if no known taxa available
        
        candidate_fcgr = [self.fcgr_data[seq].flatten() for seq in candidate['sequences']]
        candidate_center = np.mean(candidate_fcgr, axis=0)
        
        # Find clusters containing known taxa
        known_distances: List[float] = []
        for cluster_id in np.unique(cluster_labels):
            if cluster_id == candidate['cluster_id'] or cluster_id == -1:
                continue
            
            cluster_mask = cluster_labels == cluster_id
            sequence_names = list(self.fcgr_data.keys())
            cluster_sequences: List[str] = [sequence_names[int(i)] for i in np.where(cluster_mask)[0]]
            
            # Check if this cluster contains known taxa
            known_in_cluster: List[str] = [seq for seq in cluster_sequences if seq in known_taxa]
            
            if known_in_cluster:
                # Calculate distance to this known cluster
                cluster_fcgr: List[FCGRMatrix] = [self.fcgr_data[seq].flatten() for seq in cluster_sequences]
                cluster_center = np.mean(cluster_fcgr, axis=0)
                distance = float(np.linalg.norm(candidate_center - cluster_center))
                known_distances.append(distance)
        
        if not known_distances:
            return 1.0
        
        # Novelty score is based on minimum distance to known taxa clusters
        min_distance = min(known_distances)
        # Normalize to [0, 1] range (higher = more novel)
        novelty_score = min(1.0, min_distance / float(np.mean(known_distances)))
        return float(novelty_score)
    
    def _estimate_phylogenetic_distance(self, candidate_sequences: List[str], 
                                      reference_sequences: Dict[str, str]) -> float:
        """Estimate phylogenetic distance using k-mer similarity."""
        # This is a simplified phylogenetic distance estimation
        # In practice, you might use more sophisticated methods
        candidate_kmers: Set[str] = set()
        for seq_name in candidate_sequences:
            if seq_name in self.processed_sequences:
                sequence = self.processed_sequences[seq_name]
                for i in range(len(sequence) - self.k + 1):
                    candidate_kmers.add(sequence[i:i+self.k])
        
        # Calculate similarity to reference sequences
        max_similarity = 0.0
        for ref_name, ref_seq in reference_sequences.items():
            ref_kmers: Set[str] = set()
            for i in range(len(ref_seq) - self.k + 1):
                ref_kmers.add(ref_seq[i:i+self.k])
            
            if len(ref_kmers) > 0:
                similarity = len(candidate_kmers.intersection(ref_kmers)) / len(ref_kmers.union(candidate_kmers))
                max_similarity = max(max_similarity, similarity)
        
        # Convert similarity to distance
        phylogenetic_distance = 1.0 - max_similarity
        return phylogenetic_distance
    
    def run_complete_pipeline(self,
                            fastq_files: Optional[List[Union[str, Path]]] = None,
                            fasta_file: Optional[Union[str, Path]] = None,
                            sequences: Optional[Dict[str, str]] = None,
                            known_taxa: Optional[Dict[str, str]] = None,
                            reference_sequences: Optional[Dict[str, str]] = None,
                            save_results: bool = True,
                            output_dir: Optional[Union[str, Path]] = None) -> DiscoveryResults:
        """
        Run the complete novel species discovery pipeline.
        
        Args:
            fastq_files: List of FASTQ files to analyze
            fasta_file: Single FASTA file to analyze  
            sequences: Direct sequences dictionary
            known_taxa: Known taxonomic assignments
            reference_sequences: Reference sequences for phylogenetic analysis
            save_results: Whether to save results to files
            output_dir: Output directory for results
            
        Returns:
            Complete discovery results
        """
        import time
        start_time = time.time()
        
        logger.info("Starting complete novel species discovery pipeline...")
        
        # Step 1: Load sequences
        processed_sequences = self.load_sequences(fastq_files, fasta_file, sequences)
        
        if not processed_sequences:
            raise ValueError("No valid sequences loaded")
        
        # Step 2: Generate FCGR matrices
        fcgr_data = self.generate_fcgr_matrices(processed_sequences)
        
        # Step 3: Perform clustering
        clustering_result = self.perform_clustering()
        
        # Step 4: Identify novel candidates
        novel_candidates = self.identify_novel_candidates(
            clustering_result, known_taxa, reference_sequences
        )
        
        # Step 5: Compile results
        processing_time = time.time() - start_time
        
        fcgr_statistics = self._calculate_fcgr_ensemble_statistics()
        
        results = DiscoveryResults(
            total_sequences=len(processed_sequences),
            n_clusters=clustering_result.n_clusters,
            n_novel_candidates=len(novel_candidates),
            candidates=novel_candidates,
            clustering_result=clustering_result,
            fcgr_statistics=fcgr_statistics,
            pipeline_parameters={
                'k': self.k,
                'fcgr_resolution': self.fcgr_resolution,
                'clustering_algorithm': self.clustering_algorithm,
                'min_cluster_size': self.min_cluster_size,
                'confidence_threshold': self.confidence_threshold
            },
            processing_time=processing_time,
            timestamp=datetime.now().isoformat()
        )
        
        # Step 6: Save results if requested
        if save_results:
            if output_dir is None:
                output_dir = Path("novel_species_results")
            else:
                output_dir = Path(output_dir)
            
            self.save_results(results, output_dir)
            self.generate_visualizations(results, output_dir)
        
        # Store in history
        self.discovery_history.append(results)
        
        logger.info(f"Pipeline complete! Found {len(novel_candidates)} novel species candidates "
                   f"in {processing_time:.2f} seconds")
        
        return results
    
    def save_results(self, results: DiscoveryResults, output_dir: Path) -> None:
        """Save discovery results to files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save main results as JSON
        results_dict = asdict(results)
        
        with open(output_dir / "discovery_results.json", 'w') as f:
            json.dump(results_dict, f, indent=2, cls=NumpyEncoder)
        
        # Save candidates as CSV
        if results.candidates:
            candidates_df = pd.DataFrame([
                {
                    'cluster_id': c.cluster_id,
                    'size': c.size,
                    'confidence': c.confidence,
                    'validation_score': c.validation_score,
                    'sequences': ','.join(c.sequences[:10])  # First 10 sequences
                }
                for c in results.candidates
            ])
            candidates_df.to_csv(output_dir / "novel_candidates.csv", index=False)
        
        # Save clustering report
        sequence_names = list(self.fcgr_data.keys())
        report = self.clustering_framework.generate_clustering_report(
            results.clustering_result, sequence_names
        )
        with open(output_dir / "clustering_report.txt", 'w') as f:
            f.write(report)
        
        logger.info(f"Results saved to {output_dir}")
    
    def _convert_numpy_for_json(self, obj: Any) -> None:
        """Convert numpy arrays and types to JSON-serializable types recursively."""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(value, np.ndarray):
                    obj[key] = value.tolist()
                elif hasattr(value, 'dtype') and hasattr(value, 'item'):
                    # Handle all numpy scalar types using .item()
                    obj[key] = value.item()
                elif str(type(value)).startswith("<class 'numpy."):
                    # Fallback for other numpy types
                    try:
                        obj[key] = value.item()
                    except (AttributeError, ValueError):
                        if 'int' in str(type(value)):
                            obj[key] = int(value)
                        elif 'float' in str(type(value)):
                            obj[key] = float(value)
                        elif 'bool' in str(type(value)):
                            obj[key] = bool(value)
                        else:
                            obj[key] = str(value)
                elif isinstance(value, (dict, list)):
                    self._convert_numpy_for_json(value)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                if isinstance(item, np.ndarray):
                    obj[i] = item.tolist()
                elif hasattr(item, 'dtype') and hasattr(item, 'item'):
                    # Handle all numpy scalar types using .item()
                    obj[i] = item.item()
                elif str(type(item)).startswith("<class 'numpy."):
                    # Fallback for other numpy types
                    try:
                        obj[i] = item.item()
                    except (AttributeError, ValueError):
                        if 'int' in str(type(item)):
                            obj[i] = int(item)
                        elif 'float' in str(type(item)):
                            obj[i] = float(item)
                        elif 'bool' in str(type(item)):
                            obj[i] = bool(item)
                        else:
                            obj[i] = str(item)
                elif isinstance(item, (dict, list)):
                    self._convert_numpy_for_json(item)
    
    def generate_visualizations(self, results: DiscoveryResults, output_dir: Path) -> None:
        """Generate visualization plots for discovery results."""
        
        # Cluster visualization
        sequence_names = list(self.fcgr_data.keys())
        data_matrix = np.array([self.fcgr_data[name].flatten() for name in sequence_names])
        processed_data = self.clustering_framework.preprocess_data(
            data_matrix, method='standard', reduce_dimensions=True, n_components=10
        )
        
        fig = self.clustering_framework.visualize_clusters(
            processed_data, results.clustering_result.labels, sequence_names,
            method='pca', title="Novel Species Discovery - Cluster Analysis"
        )
        fig.savefig(output_dir / "cluster_visualization.png", dpi=300, bbox_inches='tight')
        plt.close(fig)
        
        # FCGR comparison for top candidates
        if results.candidates:
            top_candidates = results.candidates[:min(6, len(results.candidates))]
            fcgr_examples = {}
            
            for candidate in top_candidates:
                # Take first sequence from each candidate cluster
                seq_name = candidate.sequences[0]
                fcgr_examples[f"Candidate_{candidate.cluster_id}"] = self.fcgr_data[seq_name]
            
            fig = self.fcgr_generator.compare_fcgr_matrices(fcgr_examples)
            fig.suptitle("FCGR Patterns of Novel Species Candidates", fontsize=16)
            fig.savefig(output_dir / "novel_species_fcgr_patterns.png", dpi=300, bbox_inches='tight')
            plt.close(fig)
        
        logger.info(f"Visualizations saved to {output_dir}")


def main():
    """Example usage of novel species discovery pipeline."""
    
    # Initialize discovery pipeline
    discovery = NovelSpeciesDiscovery(
        k=6,
        fcgr_resolution=64,
        clustering_algorithm='dbscan',
        min_cluster_size=3,
        confidence_threshold=0.7
    )
    
    # Example sequences (simulate deep-sea eDNA samples)
    example_sequences = {
        'known_species_A_1': 'ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG',
        'known_species_A_2': 'ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG',
        'known_species_B_1': 'GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA',
        'known_species_B_2': 'GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA',
        'novel_candidate_1': 'ATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGC',
        'novel_candidate_2': 'ATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGC',
        'novel_candidate_3': 'ATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGC',
        'mysterious_species_1': 'TGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCA',
        'mysterious_species_2': 'TGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCA',
        'mysterious_species_3': 'TGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCATGCA',
    }
    
    # Define some known taxa
    known_taxa = {
        'known_species_A_1': 'Bathymodiolus_thermophilus',
        'known_species_A_2': 'Bathymodiolus_thermophilus',
        'known_species_B_1': 'Alvinella_pompejana',
        'known_species_B_2': 'Alvinella_pompejana'
    }
    
    # Run complete pipeline
    try:
        results = discovery.run_complete_pipeline(
            sequences=example_sequences,
            known_taxa=known_taxa,
            save_results=True,
            output_dir="example_novel_species_discovery"
        )
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"NOVEL SPECIES DISCOVERY RESULTS")
        print(f"{'='*60}")
        print(f"Total sequences analyzed: {results.total_sequences}")
        print(f"Clusters found: {results.n_clusters}")
        print(f"Novel species candidates: {results.n_novel_candidates}")
        print(f"Processing time: {results.processing_time:.2f} seconds")
        
        if results.candidates:
            print(f"\nTop Novel Species Candidates:")
            print(f"{'-'*40}")
            for i, candidate in enumerate(results.candidates[:3], 1):
                print(f"{i}. Cluster {candidate.cluster_id}")
                print(f"   Size: {candidate.size} sequences")
                print(f"   Confidence: {candidate.confidence:.3f}")
                print(f"   Validation Score: {candidate.validation_score:.3f}")
                print(f"   Example sequences: {candidate.sequences[:3]}")
                print()
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        raise


if __name__ == "__main__":
    main()