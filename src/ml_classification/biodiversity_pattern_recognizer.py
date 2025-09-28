"""
Biodiversity Pattern Recognition for Marine eDNA Analysis
Advanced analysis of biodiversity patterns, community structure, and ecosystem dynamics
Uses deep learning and graph neural networks for pattern detection
"""

import numpy as np
import pandas as pd
import networkx as nx
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torch_geometric.nn import GCNConv, GATConv, GraphSAGE
    from torch_geometric.data import Data, DataLoader
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch Geometric not available - GNN models disabled")
from sklearn.cluster import DBSCAN, KMeans, AgglomerativeClustering
from sklearn.manifold import TSNE, UMAP
from sklearn.decomposition import PCA, NMF
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.ensemble import IsolationForest
import scipy.stats as stats
from scipy.spatial.distance import pdist, squareform
from scipy.cluster.hierarchy import dendrogram, linkage
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@dataclass
class BiodiversityPattern:
    """Biodiversity pattern detection result"""
    pattern_type: str
    pattern_name: str
    confidence_score: float
    affected_species: List[str]
    spatial_extent: Optional[Dict[str, float]]
    temporal_trend: Optional[str]
    environmental_drivers: Dict[str, float]
    ecological_significance: str
    detection_timestamp: datetime

@dataclass
class CommunityStructure:
    """Marine community structure analysis"""
    community_id: str
    dominant_species: List[str]
    species_composition: Dict[str, float]
    diversity_metrics: Dict[str, float]
    functional_groups: Dict[str, List[str]]
    trophic_levels: Dict[str, int]
    community_stability: float
    keystone_species: List[str]

class BiodiversityPatternRecognizer:
    """
    Advanced biodiversity pattern recognition system
    """
    
    def __init__(self, use_gpu: bool = True):
        """
        Initialize biodiversity pattern recognizer
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        self.use_gpu = use_gpu and tf.config.list_physical_devices('GPU')
        
        # Pattern recognition models
        self.clustering_models = {}
        self.anomaly_detectors = {}
        self.time_series_models = {}
        self.graph_models = {}
        
        # Pattern templates
        self.pattern_templates = {
            'succession': {
                'description': 'Ecological succession patterns',
                'indicators': ['species_turnover', 'diversity_change', 'functional_shift'],
                'temporal_signature': 'gradual_change'
            },
            'disturbance': {
                'description': 'Environmental disturbance response',
                'indicators': ['species_loss', 'dominance_shift', 'recovery_trajectory'],
                'temporal_signature': 'sudden_change'
            },
            'seasonal_cycle': {
                'description': 'Seasonal biodiversity cycles',
                'indicators': ['periodic_variation', 'temperature_correlation', 'productivity_cycle'],
                'temporal_signature': 'periodic'
            },
            'depth_gradient': {
                'description': 'Depth-related species distribution',
                'indicators': ['depth_correlation', 'pressure_adaptation', 'light_gradient'],
                'temporal_signature': 'spatial_gradient'
            },
            'biogeographic_boundary': {
                'description': 'Biogeographic transition zones',
                'indicators': ['species_replacement', 'endemism_peak', 'mixing_zone'],
                'temporal_signature': 'spatial_boundary'
            },
            'invasion': {
                'description': 'Invasive species establishment',
                'indicators': ['novel_species', 'native_displacement', 'range_expansion'],
                'temporal_signature': 'expansion_pattern'
            },
            'climate_response': {
                'description': 'Climate change responses',
                'indicators': ['range_shift', 'phenology_change', 'adaptation_signal'],
                'temporal_signature': 'directional_trend'
            }
        }
        
        logger.info(f"Biodiversity pattern recognizer initialized")
        logger.info(f"Pattern templates: {list(self.pattern_templates.keys())}")
        if self.use_gpu:
            logger.info(f"GPU acceleration enabled")
    
    def create_species_network(
        self,
        abundance_data: pd.DataFrame,
        correlation_threshold: float = 0.7,
        network_type: str = 'correlation'
    ) -> nx.Graph:
        """
        Create species co-occurrence network
        
        Args:
            abundance_data: Species abundance matrix
            correlation_threshold: Minimum correlation for edge creation
            network_type: Type of network ('correlation', 'mutual_information', 'partial_correlation')
            
        Returns:
            nx.Graph: Species interaction network
        """
        logger.info(f"Creating {network_type} species network...")
        
        # Calculate pairwise relationships
        if network_type == 'correlation':
            # Pearson correlation
            corr_matrix = abundance_data.T.corr()
            
        elif network_type == 'mutual_information':
            # Mutual information
            from sklearn.feature_selection import mutual_info_regression
            n_species = abundance_data.shape[1]
            corr_matrix = pd.DataFrame(
                np.zeros((n_species, n_species)),
                index=abundance_data.columns,
                columns=abundance_data.columns
            )
            
            for i, species_i in enumerate(abundance_data.columns):
                for j, species_j in enumerate(abundance_data.columns):
                    if i != j:
                        mi = mutual_info_regression(
                            abundance_data[species_i].values.reshape(-1, 1),
                            abundance_data[species_j].values
                        )[0]
                        corr_matrix.loc[species_i, species_j] = mi
                    else:
                        corr_matrix.loc[species_i, species_j] = 1.0
        
        elif network_type == 'partial_correlation':
            # Partial correlation (controlling for other species)
            from sklearn.covariance import GraphicalLassoCV
            
            # Standardize data
            scaler = StandardScaler()
            scaled_data = scaler.fit_transform(abundance_data)
            
            # Estimate precision matrix
            model = GraphicalLassoCV()
            model.fit(scaled_data)
            precision_matrix = model.precision_
            
            # Convert to partial correlations
            corr_matrix = pd.DataFrame(
                -precision_matrix / np.sqrt(np.outer(np.diag(precision_matrix), np.diag(precision_matrix))),
                index=abundance_data.columns,
                columns=abundance_data.columns
            )
            np.fill_diagonal(corr_matrix.values, 1.0)
        
        # Create network
        G = nx.Graph()
        
        # Add nodes (species)
        for species in abundance_data.columns:
            # Calculate node attributes
            mean_abundance = abundance_data[species].mean()
            abundance_variance = abundance_data[species].var()
            occurrence_frequency = (abundance_data[species] > 0).mean()
            
            G.add_node(species, 
                      mean_abundance=mean_abundance,
                      abundance_variance=abundance_variance,
                      occurrence_frequency=occurrence_frequency)
        
        # Add edges (significant relationships)
        for i, species_i in enumerate(abundance_data.columns):
            for j, species_j in enumerate(abundance_data.columns):
                if i < j:  # Avoid duplicate edges
                    correlation = corr_matrix.loc[species_i, species_j]
                    
                    if abs(correlation) >= correlation_threshold:
                        G.add_edge(species_i, species_j,
                                 weight=abs(correlation),
                                 correlation=correlation,
                                 interaction_type='positive' if correlation > 0 else 'negative')
        
        logger.info(f"Species network created: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
        
        return G
    
    def detect_community_structure(
        self,
        species_network: nx.Graph,
        method: str = 'modularity'
    ) -> Dict[str, Any]:
        """
        Detect community structure in species network
        
        Args:
            species_network: Species interaction network
            method: Community detection method
            
        Returns:
            Dict[str, Any]: Community structure results
        """
        logger.info(f"Detecting community structure using {method}...")
        
        if method == 'modularity':
            # Louvain modularity optimization
            import community.community_louvain as community_louvain
            communities = community_louvain.best_partition(species_network)
            modularity = community_louvain.modularity(communities, species_network)
            
        elif method == 'spectral':
            # Spectral clustering
            from sklearn.cluster import SpectralClustering
            
            # Create adjacency matrix
            adj_matrix = nx.adjacency_matrix(species_network).todense()
            
            # Determine optimal number of clusters
            n_clusters = min(10, max(2, species_network.number_of_nodes() // 5))
            
            clustering = SpectralClustering(n_clusters=n_clusters, random_state=42)
            cluster_labels = clustering.fit_predict(adj_matrix)
            
            communities = {node: label for node, label in zip(species_network.nodes(), cluster_labels)}
            modularity = nx.algorithms.community.modularity(
                species_network,
                [set([node for node, label in communities.items() if label == i]) 
                 for i in range(n_clusters)]
            )
        
        elif method == 'hierarchical':
            # Hierarchical clustering
            # Calculate distance matrix
            nodes = list(species_network.nodes())
            n_nodes = len(nodes)
            distance_matrix = np.zeros((n_nodes, n_nodes))
            
            for i, node_i in enumerate(nodes):
                for j, node_j in enumerate(nodes):
                    if species_network.has_edge(node_i, node_j):
                        distance_matrix[i, j] = 1.0 / species_network[node_i][node_j]['weight']
                    else:
                        distance_matrix[i, j] = np.inf
            
            # Replace infinite distances with max finite distance + 1
            max_distance = np.max(distance_matrix[np.isfinite(distance_matrix)])
            distance_matrix[np.isinf(distance_matrix)] = max_distance + 1
            
            # Hierarchical clustering
            condensed_distances = squareform(distance_matrix)
            linkage_matrix = linkage(condensed_distances, method='ward')
            
            # Cut dendrogram to get communities
            from scipy.cluster.hierarchy import fcluster
            n_clusters = min(10, max(2, n_nodes // 5))
            cluster_labels = fcluster(linkage_matrix, n_clusters, criterion='maxclust')
            
            communities = {node: label-1 for node, label in zip(nodes, cluster_labels)}
            modularity = nx.algorithms.community.modularity(
                species_network,
                [set([node for node, label in communities.items() if label == i]) 
                 for i in range(n_clusters)]
            )
        
        # Analyze communities
        community_stats = {}
        unique_communities = set(communities.values())
        
        for comm_id in unique_communities:
            comm_members = [node for node, label in communities.items() if label == comm_id]
            subgraph = species_network.subgraph(comm_members)
            
            # Calculate community metrics
            community_stats[comm_id] = {
                'size': len(comm_members),
                'members': comm_members,
                'internal_edges': subgraph.number_of_edges(),
                'density': nx.density(subgraph) if len(comm_members) > 1 else 0,
                'average_clustering': nx.average_clustering(subgraph) if len(comm_members) > 2 else 0,
                'diameter': nx.diameter(subgraph) if nx.is_connected(subgraph) and len(comm_members) > 1 else 0
            }
        
        result = {
            'method': method,
            'communities': communities,
            'modularity': modularity,
            'n_communities': len(unique_communities),
            'community_stats': community_stats,
            'community_sizes': [stats['size'] for stats in community_stats.values()]
        }
        
        logger.info(f"Community detection completed: {len(unique_communities)} communities, modularity={modularity:.3f}")
        
        return result
    
    def create_gnn_model(
        self,
        input_dim: int,
        hidden_dim: int = 64,
        output_dim: int = 32,
        model_type: str = 'gcn'
    ) -> nn.Module:
        """
        Create Graph Neural Network model
        
        Args:
            input_dim: Input feature dimension
            hidden_dim: Hidden layer dimension
            output_dim: Output dimension
            model_type: GNN architecture type
            
        Returns:
            nn.Module: GNN model
        """
        if not TORCH_AVAILABLE:
            raise ImportError("PyTorch Geometric not available - cannot create GNN models")
        
        class GNNModel(nn.Module):
            def __init__(self, input_dim, hidden_dim, output_dim, model_type):
                super(GNNModel, self).__init__()
                
                if model_type == 'gcn':
                    self.conv1 = GCNConv(input_dim, hidden_dim)
                    self.conv2 = GCNConv(hidden_dim, hidden_dim)
                    self.conv3 = GCNConv(hidden_dim, output_dim)
                    
                elif model_type == 'gat':
                    self.conv1 = GATConv(input_dim, hidden_dim, heads=4, dropout=0.2)
                    self.conv2 = GATConv(hidden_dim * 4, hidden_dim, heads=4, dropout=0.2)
                    self.conv3 = GATConv(hidden_dim * 4, output_dim, heads=1, dropout=0.2)
                
                elif model_type == 'sage':
                    self.conv1 = GraphSAGE(input_dim, hidden_dim)
                    self.conv2 = GraphSAGE(hidden_dim, hidden_dim)
                    self.conv3 = GraphSAGE(hidden_dim, output_dim)
                
                self.dropout = nn.Dropout(0.2)
                self.model_type = model_type
            
            def forward(self, x, edge_index):
                # First layer
                x = self.conv1(x, edge_index)
                x = F.relu(x)
                x = self.dropout(x)
                
                # Second layer
                x = self.conv2(x, edge_index)
                x = F.relu(x)
                x = self.dropout(x)
                
                # Third layer
                x = self.conv3(x, edge_index)
                
                return x
        
        return GNNModel(input_dim, hidden_dim, output_dim, model_type)
    
    def detect_temporal_patterns(
        self,
        abundance_data: pd.DataFrame,
        environmental_data: Optional[pd.DataFrame] = None,
        temporal_column: str = 'timestamp'
    ) -> Dict[str, BiodiversityPattern]:
        """
        Detect temporal biodiversity patterns
        
        Args:
            abundance_data: Time series abundance data
            environmental_data: Environmental time series
            temporal_column: Name of temporal column
            
        Returns:
            Dict[str, BiodiversityPattern]: Detected temporal patterns
        """
        logger.info("Detecting temporal biodiversity patterns...")
        
        patterns = {}
        
        # Ensure temporal sorting
        if temporal_column in abundance_data.columns:
            abundance_data = abundance_data.sort_values(temporal_column)
        
        # Calculate temporal diversity metrics
        diversity_metrics = self._calculate_temporal_diversity(abundance_data)
        
        # Detect succession patterns
        succession_patterns = self._detect_succession_patterns(abundance_data, diversity_metrics)
        patterns.update(succession_patterns)
        
        # Detect disturbance events
        disturbance_patterns = self._detect_disturbance_events(abundance_data, diversity_metrics)
        patterns.update(disturbance_patterns)
        
        # Detect seasonal cycles
        if len(abundance_data) >= 12:  # Need sufficient temporal data
            seasonal_patterns = self._detect_seasonal_cycles(abundance_data, diversity_metrics)
            patterns.update(seasonal_patterns)
        
        # Detect climate response patterns
        if environmental_data is not None:
            climate_patterns = self._detect_climate_responses(abundance_data, environmental_data)
            patterns.update(climate_patterns)
        
        logger.info(f"Temporal pattern detection completed: {len(patterns)} patterns found")
        
        return patterns
    
    def _calculate_temporal_diversity(self, abundance_data: pd.DataFrame) -> pd.DataFrame:
        """Calculate diversity metrics over time"""
        diversity_metrics = pd.DataFrame()
        
        for idx in abundance_data.index:
            sample = abundance_data.loc[idx]
            species_data = sample.select_dtypes(include=[np.number])
            
            # Shannon diversity
            proportions = species_data / species_data.sum()
            proportions = proportions[proportions > 0]
            shannon = -(proportions * np.log(proportions)).sum()
            
            # Simpson diversity
            simpson = 1 - (proportions ** 2).sum()
            
            # Species richness
            richness = (species_data > 0).sum()
            
            # Evenness
            evenness = shannon / np.log(richness) if richness > 1 else 0
            
            # Dominance
            dominance = species_data.max() / species_data.sum()
            
            diversity_metrics.loc[idx, 'shannon'] = shannon
            diversity_metrics.loc[idx, 'simpson'] = simpson
            diversity_metrics.loc[idx, 'richness'] = richness
            diversity_metrics.loc[idx, 'evenness'] = evenness
            diversity_metrics.loc[idx, 'dominance'] = dominance
        
        return diversity_metrics
    
    def _detect_succession_patterns(
        self,
        abundance_data: pd.DataFrame,
        diversity_metrics: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect ecological succession patterns"""
        patterns = {}
        
        # Look for gradual changes in community composition
        species_cols = abundance_data.select_dtypes(include=[np.number]).columns
        
        # Calculate species turnover rate
        turnover_rates = []
        for i in range(1, len(abundance_data)):
            prev_community = abundance_data.iloc[i-1][species_cols] > 0
            curr_community = abundance_data.iloc[i][species_cols] > 0
            
            # Jaccard dissimilarity
            intersection = (prev_community & curr_community).sum()
            union = (prev_community | curr_community).sum()
            turnover = 1 - (intersection / union if union > 0 else 0)
            turnover_rates.append(turnover)
        
        # Detect succession if there's consistent turnover with diversity trend
        if len(turnover_rates) > 3:
            mean_turnover = np.mean(turnover_rates)
            diversity_trend = diversity_metrics['shannon'].iloc[-1] - diversity_metrics['shannon'].iloc[0]
            
            if mean_turnover > 0.3 and abs(diversity_trend) > 0.5:
                pattern = BiodiversityPattern(
                    pattern_type='succession',
                    pattern_name='ecological_succession',
                    confidence_score=min(mean_turnover, abs(diversity_trend)),
                    affected_species=species_cols.tolist(),
                    spatial_extent=None,
                    temporal_trend='increasing' if diversity_trend > 0 else 'decreasing',
                    environmental_drivers={},
                    ecological_significance='Community undergoing ecological succession',
                    detection_timestamp=datetime.now()
                )
                patterns['succession_1'] = pattern
        
        return patterns
    
    def _detect_disturbance_events(
        self,
        abundance_data: pd.DataFrame,
        diversity_metrics: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect environmental disturbance events"""
        patterns = {}
        
        # Look for sudden drops in diversity
        shannon_values = diversity_metrics['shannon'].values
        
        # Detect anomalies using isolation forest
        if len(shannon_values) > 5:
            detector = IsolationForest(contamination=0.1, random_state=42)
            anomalies = detector.fit_predict(shannon_values.reshape(-1, 1))
            
            # Find disturbance events (sudden drops)
            disturbance_indices = []
            for i in range(1, len(shannon_values)):
                if anomalies[i] == -1 and shannon_values[i] < shannon_values[i-1] * 0.7:
                    disturbance_indices.append(i)
            
            if disturbance_indices:
                # Get affected species (those that declined)
                affected_species = []
                for idx in disturbance_indices:
                    prev_sample = abundance_data.iloc[idx-1]
                    curr_sample = abundance_data.iloc[idx]
                    
                    species_cols = abundance_data.select_dtypes(include=[np.number]).columns
                    for species in species_cols:
                        if curr_sample[species] < prev_sample[species] * 0.5:
                            affected_species.append(species)
                
                affected_species = list(set(affected_species))
                
                pattern = BiodiversityPattern(
                    pattern_type='disturbance',
                    pattern_name='environmental_disturbance',
                    confidence_score=len(disturbance_indices) / len(shannon_values),
                    affected_species=affected_species,
                    spatial_extent=None,
                    temporal_trend='sudden_decline',
                    environmental_drivers={},
                    ecological_significance='Environmental disturbance causing biodiversity loss',
                    detection_timestamp=datetime.now()
                )
                patterns['disturbance_1'] = pattern
        
        return patterns
    
    def _detect_seasonal_cycles(
        self,
        abundance_data: pd.DataFrame,
        diversity_metrics: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect seasonal biodiversity cycles"""
        patterns = {}
        
        # Simple seasonal detection using autocorrelation
        shannon_values = diversity_metrics['shannon'].values
        
        if len(shannon_values) >= 24:  # Need at least 2 years
            # Test for 12-month periodicity
            from scipy.stats import pearsonr
            
            lag_12 = shannon_values[12:]
            original = shannon_values[:-12]
            correlation, p_value = pearsonr(original, lag_12)
            
            if correlation > 0.5 and p_value < 0.05:
                pattern = BiodiversityPattern(
                    pattern_type='seasonal_cycle',
                    pattern_name='annual_biodiversity_cycle',
                    confidence_score=correlation,
                    affected_species=abundance_data.select_dtypes(include=[np.number]).columns.tolist(),
                    spatial_extent=None,
                    temporal_trend='periodic',
                    environmental_drivers={'seasonality': correlation},
                    ecological_significance='Annual seasonal biodiversity cycle',
                    detection_timestamp=datetime.now()
                )
                patterns['seasonal_1'] = pattern
        
        return patterns
    
    def _detect_climate_responses(
        self,
        abundance_data: pd.DataFrame,
        environmental_data: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect climate change response patterns"""
        patterns = {}
        
        # Calculate correlations between diversity and environmental variables
        diversity_metrics = self._calculate_temporal_diversity(abundance_data)
        
        climate_drivers = {}
        for env_var in environmental_data.select_dtypes(include=[np.number]).columns:
            if len(environmental_data[env_var].dropna()) > 10:
                correlation, p_value = stats.pearsonr(
                    diversity_metrics['shannon'],
                    environmental_data[env_var][:len(diversity_metrics)]
                )
                
                if abs(correlation) > 0.4 and p_value < 0.05:
                    climate_drivers[env_var] = correlation
        
        if climate_drivers:
            # Find species most affected by climate variables
            affected_species = []
            species_cols = abundance_data.select_dtypes(include=[np.number]).columns
            
            for species in species_cols:
                for env_var in climate_drivers.keys():
                    correlation, p_value = stats.pearsonr(
                        abundance_data[species],
                        environmental_data[env_var][:len(abundance_data)]
                    )
                    
                    if abs(correlation) > 0.3 and p_value < 0.05:
                        affected_species.append(species)
                        break
            
            if affected_species:
                pattern = BiodiversityPattern(
                    pattern_type='climate_response',
                    pattern_name='climate_change_response',
                    confidence_score=max(abs(corr) for corr in climate_drivers.values()),
                    affected_species=list(set(affected_species)),
                    spatial_extent=None,
                    temporal_trend='climate_driven',
                    environmental_drivers=climate_drivers,
                    ecological_significance='Community responding to climate change',
                    detection_timestamp=datetime.now()
                )
                patterns['climate_1'] = pattern
        
        return patterns
    
    def detect_spatial_patterns(
        self,
        abundance_data: pd.DataFrame,
        spatial_coordinates: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """
        Detect spatial biodiversity patterns
        
        Args:
            abundance_data: Species abundance data
            spatial_coordinates: Spatial coordinates (lat, lon, depth)
            
        Returns:
            Dict[str, BiodiversityPattern]: Detected spatial patterns
        """
        logger.info("Detecting spatial biodiversity patterns...")
        
        patterns = {}
        
        # Detect depth gradients
        if 'depth' in spatial_coordinates.columns:
            depth_patterns = self._detect_depth_gradients(abundance_data, spatial_coordinates)
            patterns.update(depth_patterns)
        
        # Detect biogeographic boundaries
        if 'latitude' in spatial_coordinates.columns and 'longitude' in spatial_coordinates.columns:
            boundary_patterns = self._detect_biogeographic_boundaries(abundance_data, spatial_coordinates)
            patterns.update(boundary_patterns)
        
        # Detect spatial clusters
        cluster_patterns = self._detect_spatial_clusters(abundance_data, spatial_coordinates)
        patterns.update(cluster_patterns)
        
        logger.info(f"Spatial pattern detection completed: {len(patterns)} patterns found")
        
        return patterns
    
    def _detect_depth_gradients(
        self,
        abundance_data: pd.DataFrame,
        spatial_coordinates: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect depth-related biodiversity gradients"""
        patterns = {}
        
        depths = spatial_coordinates['depth'].values
        species_cols = abundance_data.select_dtypes(include=[np.number]).columns
        
        # Find species with strong depth correlations
        depth_correlated_species = []
        depth_correlations = {}
        
        for species in species_cols:
            correlation, p_value = stats.pearsonr(abundance_data[species], depths)
            
            if abs(correlation) > 0.5 and p_value < 0.05:
                depth_correlated_species.append(species)
                depth_correlations[species] = correlation
        
        if depth_correlated_species:
            pattern = BiodiversityPattern(
                pattern_type='depth_gradient',
                pattern_name='bathymetric_species_gradient',
                confidence_score=np.mean([abs(corr) for corr in depth_correlations.values()]),
                affected_species=depth_correlated_species,
                spatial_extent={
                    'min_depth': depths.min(),
                    'max_depth': depths.max(),
                    'depth_range': depths.max() - depths.min()
                },
                temporal_trend=None,
                environmental_drivers={'depth': np.mean(list(depth_correlations.values()))},
                ecological_significance='Species distribution following bathymetric gradient',
                detection_timestamp=datetime.now()
            )
            patterns['depth_gradient_1'] = pattern
        
        return patterns
    
    def _detect_biogeographic_boundaries(
        self,
        abundance_data: pd.DataFrame,
        spatial_coordinates: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect biogeographic transition zones"""
        patterns = {}
        
        # Use DBSCAN to find spatial clusters
        coords = spatial_coordinates[['latitude', 'longitude']].values
        
        # Standardize coordinates
        scaler = StandardScaler()
        coords_scaled = scaler.fit_transform(coords)
        
        # DBSCAN clustering
        dbscan = DBSCAN(eps=0.5, min_samples=3)
        spatial_clusters = dbscan.fit_predict(coords_scaled)
        
        # Analyze species composition differences between clusters
        unique_clusters = set(spatial_clusters)
        unique_clusters.discard(-1)  # Remove noise points
        
        if len(unique_clusters) >= 2:
            species_cols = abundance_data.select_dtypes(include=[np.number]).columns
            
            # Calculate species composition for each cluster
            cluster_compositions = {}
            for cluster_id in unique_clusters:
                cluster_mask = spatial_clusters == cluster_id
                cluster_composition = abundance_data[cluster_mask][species_cols].mean()
                cluster_compositions[cluster_id] = cluster_composition
            
            # Find species that differ significantly between clusters
            boundary_species = []
            for species in species_cols:
                cluster_values = [comp[species] for comp in cluster_compositions.values()]
                if max(cluster_values) > 2 * min(cluster_values):  # 2x difference threshold
                    boundary_species.append(species)
            
            if boundary_species:
                pattern = BiodiversityPattern(
                    pattern_type='biogeographic_boundary',
                    pattern_name='species_transition_zone',
                    confidence_score=len(boundary_species) / len(species_cols),
                    affected_species=boundary_species,
                    spatial_extent={
                        'lat_range': [coords[:, 0].min(), coords[:, 0].max()],
                        'lon_range': [coords[:, 1].min(), coords[:, 1].max()],
                        'n_clusters': len(unique_clusters)
                    },
                    temporal_trend=None,
                    environmental_drivers={},
                    ecological_significance='Biogeographic transition zone with distinct species assemblages',
                    detection_timestamp=datetime.now()
                )
                patterns['biogeographic_1'] = pattern
        
        return patterns
    
    def _detect_spatial_clusters(
        self,
        abundance_data: pd.DataFrame,
        spatial_coordinates: pd.DataFrame
    ) -> Dict[str, BiodiversityPattern]:
        """Detect spatial clustering patterns"""
        patterns = {}
        
        # Calculate diversity for each sample
        diversity_metrics = self._calculate_temporal_diversity(abundance_data)
        
        # Combine spatial coordinates with diversity
        spatial_diversity = pd.concat([spatial_coordinates, diversity_metrics], axis=1)
        
        # Find spatial autocorrelation in diversity
        if len(spatial_diversity) > 10:
            from scipy.spatial.distance import cdist
            
            # Calculate spatial distance matrix
            coords = spatial_coordinates.select_dtypes(include=[np.number]).values
            distance_matrix = cdist(coords, coords)
            
            # Calculate diversity similarity matrix
            diversity_values = diversity_metrics['shannon'].values.reshape(-1, 1)
            diversity_distances = cdist(diversity_values, diversity_values)
            
            # Test for spatial autocorrelation (Moran's I approximation)
            # This is a simplified version
            spatial_autocorr = np.corrcoef(distance_matrix.flatten(), diversity_distances.flatten())[0, 1]
            
            if abs(spatial_autocorr) > 0.3:
                pattern = BiodiversityPattern(
                    pattern_type='spatial_autocorrelation',
                    pattern_name='spatially_clustered_diversity',
                    confidence_score=abs(spatial_autocorr),
                    affected_species=abundance_data.select_dtypes(include=[np.number]).columns.tolist(),
                    spatial_extent={
                        'spatial_extent': f"{coords.shape[0]} sampling locations",
                        'autocorrelation': spatial_autocorr
                    },
                    temporal_trend=None,
                    environmental_drivers={},
                    ecological_significance='Biodiversity shows spatial clustering pattern',
                    detection_timestamp=datetime.now()
                )
                patterns['spatial_cluster_1'] = pattern
        
        return patterns
    
    def generate_pattern_report(
        self,
        detected_patterns: Dict[str, BiodiversityPattern]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive pattern analysis report
        
        Args:
            detected_patterns: Dictionary of detected patterns
            
        Returns:
            Dict[str, Any]: Pattern analysis report
        """
        logger.info("Generating biodiversity pattern report...")
        
        report = {
            'summary': {
                'total_patterns': len(detected_patterns),
                'pattern_types': {},
                'high_confidence_patterns': 0,
                'ecological_implications': []
            },
            'patterns': {},
            'recommendations': [],
            'data_quality': {},
            'timestamp': datetime.now()
        }
        
        # Analyze pattern types
        pattern_types = {}
        high_confidence_count = 0
        
        for pattern_id, pattern in detected_patterns.items():
            pattern_type = pattern.pattern_type
            
            if pattern_type not in pattern_types:
                pattern_types[pattern_type] = 0
            pattern_types[pattern_type] += 1
            
            if pattern.confidence_score > 0.7:
                high_confidence_count += 1
            
            # Store pattern details
            report['patterns'][pattern_id] = {
                'type': pattern.pattern_type,
                'name': pattern.pattern_name,
                'confidence': pattern.confidence_score,
                'affected_species_count': len(pattern.affected_species),
                'temporal_trend': pattern.temporal_trend,
                'environmental_drivers': pattern.environmental_drivers,
                'significance': pattern.ecological_significance
            }
        
        report['summary']['pattern_types'] = pattern_types
        report['summary']['high_confidence_patterns'] = high_confidence_count
        
        # Generate ecological implications
        implications = []
        
        if 'disturbance' in pattern_types:
            implications.append("Environmental disturbances detected - monitoring and conservation efforts recommended")
        
        if 'climate_response' in pattern_types:
            implications.append("Climate change impacts observed - adaptive management strategies needed")
        
        if 'succession' in pattern_types:
            implications.append("Ecological succession in progress - natural recovery processes active")
        
        if 'biogeographic_boundary' in pattern_types:
            implications.append("Biogeographic boundaries identified - important for conservation planning")
        
        report['summary']['ecological_implications'] = implications
        
        # Generate recommendations
        recommendations = []
        
        if high_confidence_count > 0:
            recommendations.append("Focus conservation efforts on areas with high-confidence patterns")
        
        if 'depth_gradient' in pattern_types:
            recommendations.append("Consider depth-stratified sampling for better biodiversity assessment")
        
        if 'seasonal_cycle' in pattern_types:
            recommendations.append("Implement seasonal monitoring protocols")
        
        if len(detected_patterns) > 5:
            recommendations.append("Complex biodiversity patterns detected - multidisciplinary approach recommended")
        
        report['recommendations'] = recommendations
        
        logger.info(f"Pattern report generated: {len(detected_patterns)} patterns analyzed")
        
        return report


# Demo function
def demo_biodiversity_pattern_recognition():
    """Demonstrate biodiversity pattern recognition"""
    print("=== Biodiversity Pattern Recognition Demo ===")
    
    try:
        # Create demo data
        np.random.seed(42)
        n_samples = 50
        n_species = 30
        
        # Simulate abundance data with patterns
        abundance_data = pd.DataFrame(
            np.random.lognormal(0, 1, (n_samples, n_species)),
            columns=[f'Species_{i}' for i in range(n_species)]
        )
        
        # Add depth gradient pattern
        depths = np.linspace(0, 1000, n_samples)
        for i in range(5):  # First 5 species follow depth gradient
            abundance_data.iloc[:, i] *= np.exp(-depths / 500)  # Shallow water species
        
        for i in range(5, 10):  # Next 5 species prefer deep water
            abundance_data.iloc[:, i] *= np.exp(-(1000 - depths) / 300)  # Deep water species
        
        print(f"✓ Created demo abundance data: {abundance_data.shape}")
        
        # Create spatial coordinates
        spatial_coords = pd.DataFrame({
            'latitude': np.random.uniform(30, 40, n_samples),
            'longitude': np.random.uniform(-130, -120, n_samples),
            'depth': depths
        })
        
        print(f"✓ Created spatial coordinates: {spatial_coords.shape}")
        
        # Initialize pattern recognizer
        recognizer = BiodiversityPatternRecognizer(use_gpu=False)
        print(f"✓ Biodiversity pattern recognizer initialized")
        print(f"  Pattern templates: {list(recognizer.pattern_templates.keys())}")
        
        # Create species network
        print("✓ Creating species co-occurrence network...")
        species_network = recognizer.create_species_network(
            abundance_data,
            correlation_threshold=0.5,
            network_type='correlation'
        )
        
        print(f"  Network: {species_network.number_of_nodes()} nodes, {species_network.number_of_edges()} edges")
        
        # Detect community structure
        print("✓ Detecting community structure...")
        community_results = recognizer.detect_community_structure(
            species_network,
            method='modularity'
        )
        
        print(f"  Communities: {community_results['n_communities']}, modularity={community_results['modularity']:.3f}")
        
        # Detect spatial patterns
        print("✓ Detecting spatial biodiversity patterns...")
        spatial_patterns = recognizer.detect_spatial_patterns(
            abundance_data,
            spatial_coords
        )
        
        print(f"  Spatial patterns detected: {len(spatial_patterns)}")
        for pattern_id, pattern in spatial_patterns.items():
            print(f"    {pattern.pattern_name}: confidence={pattern.confidence_score:.3f}")
        
        # Create temporal data for temporal pattern detection
        temporal_abundance = abundance_data.copy()
        temporal_abundance['timestamp'] = pd.date_range('2020-01-01', periods=n_samples, freq='M')
        
        # Add seasonal pattern to some species
        for i in range(10, 15):
            seasonal_factor = 1 + 0.5 * np.sin(2 * np.pi * np.arange(n_samples) / 12)
            temporal_abundance.iloc[:, i] *= seasonal_factor
        
        print("✓ Detecting temporal biodiversity patterns...")
        temporal_patterns = recognizer.detect_temporal_patterns(temporal_abundance)
        
        print(f"  Temporal patterns detected: {len(temporal_patterns)}")
        for pattern_id, pattern in temporal_patterns.items():
            print(f"    {pattern.pattern_name}: confidence={pattern.confidence_score:.3f}")
        
        # Combine all patterns
        all_patterns = {**spatial_patterns, **temporal_patterns}
        
        # Generate comprehensive report
        print("✓ Generating pattern analysis report...")
        report = recognizer.generate_pattern_report(all_patterns)
        
        print(f"  Total patterns: {report['summary']['total_patterns']}")
        print(f"  High confidence patterns: {report['summary']['high_confidence_patterns']}")
        print(f"  Pattern types: {report['summary']['pattern_types']}")
        
        print("\n=== Biodiversity Pattern Recognition Features ===")
        print("1. Species Co-occurrence Networks:")
        print("   - Correlation, mutual information, partial correlation")
        print("   - Community detection (modularity, spectral, hierarchical)")
        print("   - Network topology analysis")
        
        print("\n2. Temporal Pattern Detection:")
        print("   - Ecological succession patterns")
        print("   - Environmental disturbance events")
        print("   - Seasonal biodiversity cycles")
        print("   - Climate change response patterns")
        
        print("\n3. Spatial Pattern Analysis:")
        print("   - Bathymetric species gradients")
        print("   - Biogeographic boundaries")
        print("   - Spatial autocorrelation")
        print("   - Species clustering patterns")
        
        print("\n4. Advanced Analytics:")
        print("   - Graph Neural Networks (GCN, GAT, GraphSAGE)")
        print("   - Anomaly detection for disturbances")
        print("   - Diversity metrics calculation")
        print("   - Pattern confidence scoring")
        
        print("\n5. Comprehensive Reporting:")
        print("   - Pattern summary and classification")
        print("   - Ecological implications")
        print("   - Conservation recommendations")
        print("   - Data quality assessment")
        
        return True
        
    except Exception as e:
        print(f"✗ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    demo_biodiversity_pattern_recognition()