"""
Unsupervised Clustering for Novel Species Discovery
==================================================

This module implements clustering algorithms for analyzing FCGR matrices
and discovering novel species in deep-sea eDNA samples. It includes
DBSCAN, hierarchical clustering, and validation metrics.

Key Features:
- DBSCAN clustering for density-based grouping
- Hierarchical clustering with multiple linkage methods
- Cluster validation metrics (silhouette, Davies-Bouldin, etc.)
- Parameter optimization using grid search
- Visualization tools for cluster analysis
- Novel species identification and confidence scoring

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import numpy as np
from numpy.typing import NDArray
import matplotlib.pyplot as plt
from typing import List, Dict, Tuple, Optional, Union, Any, Literal
import logging
from pathlib import Path
from dataclasses import dataclass

# Clustering algorithms
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
# UMAP would need to be imported from umap-learn if available:
# from umap import UMAP

# Metrics and validation
from sklearn.metrics import (
    silhouette_score, davies_bouldin_score, calinski_harabasz_score
)

# Scipy for hierarchical clustering

import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ClusteringResult:
    """Data class to store clustering results."""
    labels: NDArray[np.integer[Any]]
    cluster_centers: Optional[NDArray[np.floating[Any]]]
    n_clusters: int
    n_noise: int
    silhouette_score: float
    davies_bouldin_score: float
    calinski_harabasz_score: float
    algorithm: str
    parameters: Dict[str, Any]

class UnsupervisedClustering:
    """
    Unsupervised clustering framework for novel species discovery.
    
    This class provides various clustering algorithms optimized for
    FCGR matrices and genomic data analysis.
    """
    
    def __init__(self, random_state: int = 42):
        """
        Initialize clustering framework.
        
        Args:
            random_state: Random seed for reproducible results
        """
        self.random_state = random_state
        self.scaler = None
        self.dimensionality_reducer = None
        self.clustering_history: List[ClusteringResult] = []
        
        logger.info("Unsupervised clustering framework initialized")
    
    def preprocess_data(self, data: NDArray[np.floating[Any]], 
                       method: str = 'standard',
                       reduce_dimensions: bool = False,
                       n_components: Optional[int] = None) -> NDArray[np.floating[Any]]:
        """
        Preprocess FCGR data for clustering.
        
        Args:
            data: Input data matrix (samples x features)
            method: Scaling method ('standard', 'minmax', 'none')
            reduce_dimensions: Whether to apply dimensionality reduction
            n_components: Number of components for dimensionality reduction
            
        Returns:
            Preprocessed data matrix
        """
        logger.info(f"Preprocessing data: {data.shape}")
        
        # Handle empty or invalid data
        if data.size == 0:
            logger.warning("Empty data provided")
            return data
        
        # Remove NaN and infinite values
        data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
        
        # Apply scaling
        if method == 'standard':
            self.scaler = StandardScaler()
            data = self.scaler.fit_transform(data)
        elif method == 'minmax':
            self.scaler = MinMaxScaler()
            data = self.scaler.fit_transform(data)
        elif method == 'none':
            logger.info("No scaling applied")
        else:
            raise ValueError(f"Unknown scaling method: {method}")
        
        # Apply dimensionality reduction if requested
        if reduce_dimensions:
            if n_components is None:
                # Limit components to min(samples, features) - 1 for small datasets
                max_components = min(data.shape[0] - 1, data.shape[1] // 2, 50)
                n_components = max(2, max_components)  # Ensure at least 2 components
            
            logger.info(f"Applying PCA with {n_components} components")
            self.dimensionality_reducer = PCA(n_components=n_components, 
                                            random_state=self.random_state)
            data = self.dimensionality_reducer.fit_transform(data)
            
            logger.info(f"Dimensionality reduced from {data.shape[1]} to {n_components}")
        
        logger.info(f"Data preprocessing complete: {data.shape}")
        return data
    
    def dbscan_clustering(self, data: NDArray[np.floating[Any]],
                         eps: float = 0.5,
                         min_samples: int = 5,
                         metric: str = 'euclidean') -> ClusteringResult:
        """
        Perform DBSCAN clustering.
        
        Args:
            data: Preprocessed data matrix
            eps: Maximum distance between samples in the same cluster
            min_samples: Minimum number of samples in a cluster
            metric: Distance metric
            
        Returns:
            ClusteringResult object
        """
        logger.info(f"Running DBSCAN: eps={eps}, min_samples={min_samples}")
        
        # Initialize DBSCAN
        dbscan = DBSCAN(eps=eps, min_samples=min_samples, metric=metric)
        
        # Fit and predict
        labels = dbscan.fit_predict(data)
        
        # Calculate metrics
        n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        n_noise = list(labels).count(-1)
        
        # Calculate validation metrics (exclude noise points)
        if n_clusters > 1 and n_noise < len(labels):
            valid_indices = labels != -1
            valid_data = data[valid_indices]
            valid_labels = labels[valid_indices]
            
            silhouette = silhouette_score(valid_data, valid_labels)
            davies_bouldin = davies_bouldin_score(valid_data, valid_labels)
            calinski_harabasz = calinski_harabasz_score(valid_data, valid_labels)
        else:
            silhouette = -1.0
            davies_bouldin = float('inf')
            calinski_harabasz = 0.0
        
        result = ClusteringResult(
            labels=labels,
            cluster_centers=None,  # DBSCAN doesn't have explicit centers
            n_clusters=n_clusters,
            n_noise=n_noise,
            silhouette_score=float(silhouette),
            davies_bouldin_score=float(davies_bouldin),
            calinski_harabasz_score=float(calinski_harabasz),
            algorithm='DBSCAN',
            parameters={'eps': eps, 'min_samples': min_samples, 'metric': metric}
        )
        
        self.clustering_history.append(result)
        
        logger.info(f"DBSCAN complete: {n_clusters} clusters, {n_noise} noise points")
        return result
    
    def hierarchical_clustering(self, data: NDArray[np.floating[Any]],
                              n_clusters: int = 3,
                              linkage_method: Literal['ward', 'complete', 'average', 'single'] = 'ward',
                              distance_threshold: Optional[float] = None) -> ClusteringResult:
        """
        Perform hierarchical clustering.
        
        Args:
            data: Preprocessed data matrix
            n_clusters: Number of clusters (ignored if distance_threshold is set)
            linkage_method: Linkage criteria ('ward', 'complete', 'average', 'single')
            distance_threshold: Distance threshold for automatic cluster number
            
        Returns:
            ClusteringResult object
        """
        logger.info(f"Running hierarchical clustering: n_clusters={n_clusters}, "
                   f"linkage={linkage_method}")
        
        # Initialize hierarchical clustering
        if distance_threshold is not None:
            clustering = AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=distance_threshold,
                linkage=linkage_method
            )
        else:
            clustering = AgglomerativeClustering(
                n_clusters=n_clusters,
                linkage=linkage_method
            )
        
        # Fit and predict
        labels = clustering.fit_predict(data)
        
        # Calculate metrics
        n_clusters_found = len(set(labels))
        n_noise = 0  # Hierarchical clustering doesn't have noise points
        
        if n_clusters_found > 1:
            silhouette = silhouette_score(data, labels)
            davies_bouldin = davies_bouldin_score(data, labels)
            calinski_harabasz = calinski_harabasz_score(data, labels)
        else:
            silhouette = -1.0
            davies_bouldin = float('inf')
            calinski_harabasz = 0.0
        
        result = ClusteringResult(
            labels=labels,
            cluster_centers=None,
            n_clusters=n_clusters_found,
            n_noise=n_noise,
            silhouette_score=float(silhouette),
            davies_bouldin_score=float(davies_bouldin),
            calinski_harabasz_score=float(calinski_harabasz),
            algorithm='Hierarchical',
            parameters={
                'n_clusters': n_clusters,
                'linkage': linkage_method,
                'distance_threshold': distance_threshold
            }
        )
        
        self.clustering_history.append(result)
        
        logger.info(f"Hierarchical clustering complete: {n_clusters_found} clusters")
        return result
    
    def kmeans_clustering(self, data: NDArray[np.floating[Any]],
                         n_clusters: int = 3,
                         n_init: int = 10,
                         max_iter: int = 300) -> ClusteringResult:
        """
        Perform K-means clustering (for comparison).
        
        Args:
            data: Preprocessed data matrix
            n_clusters: Number of clusters
            n_init: Number of random initializations
            max_iter: Maximum number of iterations
            
        Returns:
            ClusteringResult object
        """
        logger.info(f"Running K-means clustering: n_clusters={n_clusters}")
        
        # Initialize K-means
        kmeans = KMeans(
            n_clusters=n_clusters,
            n_init=n_init,
            max_iter=max_iter,
            random_state=self.random_state
        )
        
        # Fit and predict
        labels = kmeans.fit_predict(data)
        
        # Calculate metrics
        silhouette = silhouette_score(data, labels)
        davies_bouldin = davies_bouldin_score(data, labels)
        calinski_harabasz = calinski_harabasz_score(data, labels)
        
        result = ClusteringResult(
            labels=labels,
            cluster_centers=kmeans.cluster_centers_,
            n_clusters=n_clusters,
            n_noise=0,
            silhouette_score=float(silhouette),
            davies_bouldin_score=float(davies_bouldin),
            calinski_harabasz_score=float(calinski_harabasz),
            algorithm='K-means',
            parameters={
                'n_clusters': n_clusters,
                'n_init': n_init,
                'max_iter': max_iter
            }
        )
        
        self.clustering_history.append(result)
        
        logger.info(f"K-means clustering complete: {n_clusters} clusters")
        return result
    
    def optimize_dbscan_parameters(self, data: NDArray[np.floating[Any]],
                                  eps_range: Tuple[float, float] = (0.1, 2.0),
                                  eps_steps: int = 20,
                                  min_samples_range: Tuple[int, int] = (3, 20),
                                  min_samples_steps: int = 6) -> Dict[str, Any]:
        """
        Optimize DBSCAN parameters using grid search.
        
        Args:
            data: Preprocessed data matrix
            eps_range: Range of eps values to test
            eps_steps: Number of eps values to test
            min_samples_range: Range of min_samples values to test
            min_samples_steps: Number of min_samples values to test
            
        Returns:
            Dictionary with best parameters and results
        """
        logger.info("Optimizing DBSCAN parameters...")
        
        # Generate parameter grid
        eps_values = np.linspace(eps_range[0], eps_range[1], eps_steps)
        min_samples_values = np.linspace(min_samples_range[0], min_samples_range[1], 
                                       min_samples_steps, dtype=int)
        
        best_score = -1
        best_params = {}
        best_result = None
        results = []
        
        for eps in eps_values:
            for min_samples in min_samples_values:
                try:
                    result = self.dbscan_clustering(data, eps=eps, min_samples=min_samples)
                    
                    # Skip if no clusters found or all noise
                    if result.n_clusters == 0:
                        continue
                    
                    # Use silhouette score as optimization metric
                    score = result.silhouette_score
                    
                    results.append({
                        'eps': eps,
                        'min_samples': min_samples,
                        'n_clusters': result.n_clusters,
                        'n_noise': result.n_noise,
                        'silhouette_score': score,
                        'davies_bouldin_score': result.davies_bouldin_score
                    })
                    
                    if score > best_score:
                        best_score = score
                        best_params = {'eps': eps, 'min_samples': min_samples}
                        best_result = result
                
                except Exception as e:
                    logger.warning(f"Error with eps={eps}, min_samples={min_samples}: {e}")
                    continue
        
        logger.info(f"Parameter optimization complete. Best parameters: {best_params}")
        logger.info(f"Best silhouette score: {best_score:.3f}")
        
        # Fallback: if no good clustering found, use hierarchical clustering
        if best_result is None:
            logger.warning("No suitable DBSCAN parameters found. Using hierarchical clustering as fallback.")
            # Determine number of clusters from data size (rough heuristic)
            n_clusters = max(2, min(5, data.shape[0] // 5))
            best_result = self.hierarchical_clustering(data, n_clusters=n_clusters)
            best_params = {'fallback': 'hierarchical', 'n_clusters': n_clusters}
            best_score = best_result.silhouette_score
        
        return {
            'best_parameters': best_params,
            'best_result': best_result,
            'best_score': best_score,
            'all_results': results
        }
    
    def find_optimal_clusters(self, data: NDArray[np.floating[Any]],
                            max_k: int = 10,
                            methods: List[str] = ['silhouette', 'elbow', 'gap']) -> Dict[str, int]:
        """
        Find optimal number of clusters using multiple methods.
        
        Args:
            data: Preprocessed data matrix
            max_k: Maximum number of clusters to test
            methods: Methods to use for optimization
            
        Returns:
            Dictionary mapping methods to optimal cluster numbers
        """
        logger.info(f"Finding optimal number of clusters (max_k={max_k})")
        
        results = {}
        
        if 'silhouette' in methods:
            results['silhouette'] = self._silhouette_analysis(data, max_k)
        
        if 'elbow' in methods:
            results['elbow'] = self._elbow_method(data, max_k)
        
        if 'gap' in methods:
            results['gap'] = self._gap_statistic(data, max_k)
        
        return results
    
    def _silhouette_analysis(self, data: NDArray[np.floating[Any]], max_k: int) -> int:
        """Find optimal clusters using silhouette analysis."""
        silhouette_scores = []
        
        for k in range(2, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=self.random_state)
            labels = kmeans.fit_predict(data)
            score = silhouette_score(data, labels)
            silhouette_scores.append(score)
        
        optimal_k = int(np.argmax(silhouette_scores)) + 2
        logger.info(f"Silhouette analysis: optimal k={optimal_k}")
        return optimal_k
    
    def _elbow_method(self, data: NDArray[np.floating[Any]], max_k: int) -> int:
        """Find optimal clusters using elbow method."""
        inertias = []
        
        for k in range(1, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=self.random_state)
            kmeans.fit(data)
            inertias.append(kmeans.inertia_)
        
        # Find elbow point (simplified)
        diffs = np.diff(inertias)
        diffs2 = np.diff(diffs)
        optimal_k = int(np.argmax(diffs2)) + 2
        
        logger.info(f"Elbow method: optimal k={optimal_k}")
        return optimal_k
    
    def _gap_statistic(self, data: NDArray[np.floating[Any]], max_k: int) -> int:
        """Find optimal clusters using gap statistic (simplified implementation)."""
        # Simplified gap statistic implementation
        n_refs = 10
        gaps = []
        
        for k in range(1, max_k + 1):
            # Original data clustering
            kmeans = KMeans(n_clusters=k, random_state=self.random_state)
            kmeans.fit(data)
            original_inertia = kmeans.inertia_
            
            # Reference datasets
            ref_inertias = []
            for _ in range(n_refs):
                # Generate random reference data
                ref_data = np.random.uniform(
                    data.min(axis=0), data.max(axis=0), data.shape
                )
                ref_kmeans = KMeans(n_clusters=k, random_state=self.random_state)
                ref_kmeans.fit(ref_data)
                ref_inertias.append(ref_kmeans.inertia_)
            
            # Calculate gap
            gap = np.log(np.mean(ref_inertias)) - np.log(original_inertia)
            gaps.append(gap)
        
        # Find optimal k (first k where gap stops increasing significantly)
        optimal_k = 1
        for i in range(len(gaps) - 1):
            if gaps[i+1] <= gaps[i]:
                optimal_k = i + 1
                break
        else:
            optimal_k = len(gaps)
        
        logger.info(f"Gap statistic: optimal k={optimal_k}")
        return optimal_k
    
    def visualize_clusters(self, data: NDArray[np.floating[Any]], 
                          labels: NDArray[np.integer[Any]],
                          sequence_names: Optional[List[str]] = None,
                          method: str = 'pca',
                          title: str = "Cluster Visualization",
                          save_path: Optional[Union[str, Path]] = None,
                          figsize: Tuple[int, int] = (12, 8)) -> plt.Figure:
        """
        Visualize clusters in 2D space.
        
        Args:
            data: Data matrix
            labels: Cluster labels
            sequence_names: Optional sequence names
            method: Dimensionality reduction method ('pca', 'tsne', 'umap')
            title: Plot title
            save_path: Optional save path
            figsize: Figure size
            
        Returns:
            Matplotlib figure
        """
        # Apply dimensionality reduction
        if method == 'pca':
            reducer = PCA(n_components=2, random_state=self.random_state)
            data_2d = reducer.fit_transform(data)
            xlabel = f'PC1 ({reducer.explained_variance_ratio_[0]:.2%} variance)'
            ylabel = f'PC2 ({reducer.explained_variance_ratio_[1]:.2%} variance)'
        elif method == 'tsne':
            reducer = TSNE(n_components=2, random_state=self.random_state, 
                          perplexity=min(30, len(data)-1))
            data_2d = reducer.fit_transform(data)
            xlabel = 't-SNE Dimension 1'
            ylabel = 't-SNE Dimension 2'
        elif method == 'umap':
            try:
                from umap import UMAP  # type: ignore
                reducer = UMAP(n_components=2, random_state=self.random_state)  # type: ignore
                data_2d = reducer.fit_transform(data)
                xlabel = 'UMAP Dimension 1'
                ylabel = 'UMAP Dimension 2'
            except ImportError:
                logger.warning("UMAP not available, falling back to t-SNE")
                reducer = TSNE(n_components=2, random_state=self.random_state, 
                              perplexity=min(30, len(data)-1))
                data_2d = reducer.fit_transform(data)
                xlabel = 't-SNE Dimension 1'
                ylabel = 't-SNE Dimension 2'
        else:
            raise ValueError(f"Unknown method: {method}")
        
        # Create plot
        fig, ax = plt.subplots(figsize=figsize)
        
        # Get unique labels and colors
        unique_labels = np.unique(labels)
        colors = plt.cm.Set3(np.linspace(0, 1, len(unique_labels)))
        
        for label, color in zip(unique_labels, colors):
            if label == -1:
                # Noise points (for DBSCAN)
                mask = labels == label
                ax.scatter(data_2d[mask, 0], data_2d[mask, 1], 
                          c='black', marker='x', s=50, alpha=0.6, 
                          label='Noise')
            else:
                mask = labels == label
                ax.scatter(data_2d[mask, 0], data_2d[mask, 1], 
                          c=[color], s=60, alpha=0.7, 
                          label=f'Cluster {label}')
        
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.set_title(f'{title}\n({method.upper()} visualization)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Cluster visualization saved to {save_path}")
        
        return fig
    
    def analyze_cluster_composition(self, labels: NDArray[np.integer[Any]],
                                   sequence_names: List[str],
                                   known_taxa: Optional[Dict[str, str]] = None) -> pd.DataFrame:
        """
        Analyze the composition of each cluster.
        
        Args:
            labels: Cluster labels
            sequence_names: Sequence names
            known_taxa: Optional mapping of sequence names to known taxa
            
        Returns:
            DataFrame with cluster composition analysis
        """
        if len(labels) != len(sequence_names):
            raise ValueError("Number of labels and sequence names must match")
        
        # Create analysis dataframe
        df = pd.DataFrame({
            'sequence': sequence_names,
            'cluster': labels
        })
        
        if known_taxa:
            df['known_taxon'] = df['sequence'].map(known_taxa)
        
        # Calculate cluster statistics
        cluster_stats = []
        
        for cluster_id in np.unique(labels):
            cluster_data = df[df['cluster'] == cluster_id]
            
            stats = {
                'cluster_id': cluster_id,
                'size': len(cluster_data),
                'sequences': list(cluster_data['sequence'])
            }
            
            if known_taxa:
                known_counts = cluster_data['known_taxon'].value_counts()
                stats['known_taxa'] = dict(known_counts)
                stats['purity'] = known_counts.iloc[0] / len(cluster_data) if len(known_counts) > 0 else 0
                stats['novel_candidates'] = cluster_data[cluster_data['known_taxon'].isna()]['sequence'].tolist()
            
            cluster_stats.append(stats)
        
        return pd.DataFrame(cluster_stats)
    
    def identify_novel_species_candidates(self, labels: NDArray[np.integer[Any]],
                                        sequence_names: List[str],
                                        known_taxa: Dict[str, str],
                                        min_cluster_size: int = 3,
                                        max_known_contamination: float = 0.1) -> List[Dict[str, Any]]:
        """
        Identify potential novel species based on clustering results.
        
        Args:
            labels: Cluster labels
            sequence_names: Sequence names
            known_taxa: Mapping of sequence names to known taxa
            min_cluster_size: Minimum size for novel species cluster
            max_known_contamination: Maximum fraction of known species allowed
            
        Returns:
            List of novel species candidates
        """
        logger.info("Identifying novel species candidates...")
        
        novel_candidates = []
        
        # Analyze each cluster
        for cluster_id in np.unique(labels):
            if cluster_id == -1:  # Skip noise cluster
                continue
            
            cluster_mask = labels == cluster_id
            cluster_sequences = [sequence_names[i] for i in np.where(cluster_mask)[0]]
            
            # Check cluster size
            if len(cluster_sequences) < min_cluster_size:
                continue
            
            # Check contamination with known taxa
            known_in_cluster = [seq for seq in cluster_sequences if seq in known_taxa]
            contamination_ratio = len(known_in_cluster) / len(cluster_sequences)
            
            if contamination_ratio <= max_known_contamination:
                # This cluster is a novel species candidate
                candidate = {
                    'cluster_id': cluster_id,
                    'sequences': cluster_sequences,
                    'size': len(cluster_sequences),
                    'known_contamination': contamination_ratio,
                    'confidence': 1 - contamination_ratio,  # Simple confidence metric
                    'known_taxa_present': [known_taxa[seq] for seq in known_in_cluster] if known_in_cluster else []
                }
                
                novel_candidates.append(candidate)
        
        logger.info(f"Found {len(novel_candidates)} novel species candidates")
        return novel_candidates
    
    def generate_clustering_report(self, result: ClusteringResult,
                                 sequence_names: List[str],
                                 save_path: Optional[Union[str, Path]] = None) -> str:
        """
        Generate a comprehensive clustering report.
        
        Args:
            result: Clustering result
            sequence_names: Sequence names
            save_path: Optional path to save report
            
        Returns:
            Report as string
        """
        report_lines = [
            f"Clustering Analysis Report",
            f"=" * 50,
            f"",
            f"Algorithm: {result.algorithm}",
            f"Parameters: {result.parameters}",
            f"",
            f"Clustering Results:",
            f"  Total sequences: {len(result.labels)}",
            f"  Number of clusters: {result.n_clusters}",
            f"  Noise points: {result.n_noise}",
            f"",
            f"Validation Metrics:",
            f"  Silhouette score: {result.silhouette_score:.3f}",
            f"  Davies-Bouldin score: {result.davies_bouldin_score:.3f}",
            f"  Calinski-Harabasz score: {result.calinski_harabasz_score:.3f}",
            f"",
            f"Cluster Sizes:"
        ]
        
        # Add cluster size information
        unique_labels, counts = np.unique(result.labels, return_counts=True)
        for label, count in zip(unique_labels, counts):
            if label == -1:
                report_lines.append(f"  Noise: {count} sequences")
            else:
                report_lines.append(f"  Cluster {label}: {count} sequences")
        
        report = "\n".join(report_lines)
        
        if save_path:
            with open(save_path, 'w') as f:
                f.write(report)
            logger.info(f"Clustering report saved to {save_path}")
        
        return report


def main():
    """Example usage of unsupervised clustering."""
    # Generate sample FCGR data (normally from frequency_chaos_game.py)
    np.random.seed(42)
    
    # Simulate FCGR matrices flattened to feature vectors
    n_sequences = 50
    n_features = 64 * 64  # 64x64 FCGR matrices
    
    # Create clusters with different patterns
    data1 = np.random.normal(0.1, 0.02, (20, n_features))  # Known species cluster
    data2 = np.random.normal(0.3, 0.03, (15, n_features))  # Another known species
    data3 = np.random.normal(0.2, 0.01, (10, n_features))  # Novel species candidate
    data4 = np.random.normal(0.5, 0.04, (5, n_features))   # Small novel cluster
    
    data = np.vstack([data1, data2, data3, data4])
    
    # Create sequence names and known taxa
    sequence_names = [f"seq_{i:03d}" for i in range(n_sequences)]
    known_taxa = {
        f"seq_{i:03d}": "Species_A" for i in range(20)
    }
    known_taxa.update({
        f"seq_{i:03d}": "Species_B" for i in range(20, 35)
    })
    # Sequences 35-49 are unknown (potential novel species)
    
    # Initialize clustering framework
    clustering = UnsupervisedClustering()
    
    # Preprocess data
    processed_data = clustering.preprocess_data(data, method='standard', 
                                              reduce_dimensions=True, n_components=10)
    
    # Optimize DBSCAN parameters
    optimization_result = clustering.optimize_dbscan_parameters(processed_data)
    print(f"Best DBSCAN parameters: {optimization_result['best_parameters']}")
    
    # Run clustering with optimal parameters
    best_params = optimization_result['best_parameters']
    result = clustering.dbscan_clustering(processed_data, **best_params)
    
    # Visualize clusters
    fig = clustering.visualize_clusters(processed_data, result.labels, 
                                      sequence_names, method='pca')
    plt.show()
    
    # Identify novel species candidates
    novel_candidates = clustering.identify_novel_species_candidates(
        result.labels, sequence_names, known_taxa
    )
    
    print("\nNovel Species Candidates:")
    for i, candidate in enumerate(novel_candidates):
        print(f"Candidate {i+1}:")
        print(f"  Cluster ID: {candidate['cluster_id']}")
        print(f"  Size: {candidate['size']}")
        print(f"  Confidence: {candidate['confidence']:.3f}")
        print(f"  Sequences: {candidate['sequences'][:5]}...")  # Show first 5
    
    # Generate report
    report = clustering.generate_clustering_report(result, sequence_names)
    print("\n" + report)


if __name__ == "__main__":
    main()