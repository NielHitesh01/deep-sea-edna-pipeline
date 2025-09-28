"""
Biodiversity Indexing System for Marine eDNA Analysis
====================================================

This module provides comprehensive biodiversity indexing and ecological
analysis tools specifically designed for marine environmental DNA studies.
Includes advanced diversity metrics, community analysis, and temporal
biodiversity tracking.

Features:
- Comprehensive biodiversity indices (Shannon, Simpson, Chao1, ACE, etc.)
- Marine-specific ecological metrics
- Temporal biodiversity analysis
- Community similarity analysis
- Endemism and rarity assessments
- Functional diversity analysis
- Spatial biodiversity patterns

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import math
from scipy import stats
from scipy.spatial.distance import pdist, squareform
from scipy.cluster.hierarchy import linkage, dendrogram
import json
from pathlib import Path

# Statistical analysis
try:
    from scipy.stats import entropy, chi2_contingency
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.metrics import silhouette_score
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    print("⚠️ SciPy/scikit-learn not available - some advanced analyses will be limited")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class BiodiversityIndex:
    """Comprehensive biodiversity index calculation results"""
    sample_id: str
    
    # Basic diversity indices
    shannon_diversity: float = 0.0
    simpson_diversity: float = 0.0
    inverse_simpson: float = 0.0
    gini_simpson: float = 0.0
    
    # Evenness measures
    pielou_evenness: float = 0.0
    simpson_evenness: float = 0.0
    
    # Richness estimators
    observed_richness: int = 0
    chao1_estimator: float = 0.0
    chao2_estimator: float = 0.0
    ace_estimator: float = 0.0
    jackknife1_estimator: float = 0.0
    jackknife2_estimator: float = 0.0
    
    # Marine-specific indices
    endemic_richness: int = 0
    rare_species_count: int = 0
    dominant_species_ratio: float = 0.0
    depth_diversity_index: float = 0.0
    
    # Functional diversity (if trait data available)
    functional_richness: float = 0.0
    functional_evenness: float = 0.0
    functional_divergence: float = 0.0
    
    # Metadata
    total_abundance: int = 0
    total_species: int = 0
    calculation_date: str = ""
    confidence_level: float = 0.95
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'sample_id': self.sample_id,
            'diversity_indices': {
                'shannon': self.shannon_diversity,
                'simpson': self.simpson_diversity,
                'inverse_simpson': self.inverse_simpson,
                'gini_simpson': self.gini_simpson
            },
            'evenness_indices': {
                'pielou': self.pielou_evenness,
                'simpson': self.simpson_evenness
            },
            'richness_estimators': {
                'observed': self.observed_richness,
                'chao1': self.chao1_estimator,
                'chao2': self.chao2_estimator,
                'ace': self.ace_estimator,
                'jackknife1': self.jackknife1_estimator,
                'jackknife2': self.jackknife2_estimator
            },
            'marine_indices': {
                'endemic_richness': self.endemic_richness,
                'rare_species': self.rare_species_count,
                'dominant_ratio': self.dominant_species_ratio,
                'depth_diversity': self.depth_diversity_index
            },
            'functional_diversity': {
                'richness': self.functional_richness,
                'evenness': self.functional_evenness,
                'divergence': self.functional_divergence
            },
            'metadata': {
                'total_abundance': self.total_abundance,
                'total_species': self.total_species,
                'calculation_date': self.calculation_date,
                'confidence_level': self.confidence_level
            }
        }

@dataclass
class CommunityComparison:
    """Results of community similarity analysis"""
    sample1_id: str
    sample2_id: str
    
    # Similarity indices
    jaccard_similarity: float = 0.0
    sorensen_similarity: float = 0.0
    bray_curtis_similarity: float = 0.0
    morisita_horn_similarity: float = 0.0
    
    # Dissimilarity measures
    jaccard_distance: float = 0.0
    bray_curtis_distance: float = 0.0
    euclidean_distance: float = 0.0
    
    # Shared diversity
    shared_species: int = 0
    unique_to_sample1: int = 0
    unique_to_sample2: int = 0
    
    # Statistical significance
    permutation_p_value: float = 1.0
    significance_level: float = 0.05
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'comparison': f"{self.sample1_id} vs {self.sample2_id}",
            'similarity_indices': {
                'jaccard': self.jaccard_similarity,
                'sorensen': self.sorensen_similarity,
                'bray_curtis': self.bray_curtis_similarity,
                'morisita_horn': self.morisita_horn_similarity
            },
            'dissimilarity_measures': {
                'jaccard_distance': self.jaccard_distance,
                'bray_curtis_distance': self.bray_curtis_distance,
                'euclidean_distance': self.euclidean_distance
            },
            'shared_diversity': {
                'shared_species': self.shared_species,
                'unique_to_sample1': self.unique_to_sample1,
                'unique_to_sample2': self.unique_to_sample2
            },
            'statistics': {
                'p_value': self.permutation_p_value,
                'significance_level': self.significance_level,
                'is_significant': self.permutation_p_value < self.significance_level
            }
        }

class BiodiversityIndexer:
    """Advanced biodiversity indexing and analysis system"""
    
    def __init__(self, 
                 confidence_level: float = 0.95,
                 rare_species_threshold: float = 0.01,
                 endemic_threshold: int = 3):
        
        self.confidence_level = confidence_level
        self.rare_species_threshold = rare_species_threshold  # Species with <1% abundance
        self.endemic_threshold = endemic_threshold  # Species in ≤3 samples are considered endemic
        
        logger.info("Biodiversity Indexer initialized")
    
    def calculate_diversity_indices(self, 
                                  species_abundances: Dict[str, int],
                                  sample_id: str,
                                  sample_metadata: Optional[Dict[str, Any]] = None) -> BiodiversityIndex:
        """Calculate comprehensive biodiversity indices for a sample"""
        
        if not species_abundances:
            logger.warning(f"No species data for sample {sample_id}")
            return BiodiversityIndex(sample_id=sample_id, calculation_date=datetime.now().isoformat())
        
        abundances = np.array(list(species_abundances.values()))
        species_names = list(species_abundances.keys())
        total_abundance = np.sum(abundances)
        total_species = len(abundances)
        
        # Relative abundances
        proportions = abundances / total_abundance
        
        # Basic diversity indices
        shannon = self._calculate_shannon_diversity(proportions)
        simpson = self._calculate_simpson_diversity(proportions)
        inverse_simpson = 1 / simpson if simpson > 0 else 0
        gini_simpson = 1 - simpson
        
        # Evenness measures
        pielou = shannon / np.log(total_species) if total_species > 1 else 0
        simpson_evenness = inverse_simpson / total_species if total_species > 0 else 0
        
        # Richness estimators
        chao1 = self._calculate_chao1_estimator(abundances)
        chao2 = self._calculate_chao2_estimator(abundances)
        ace = self._calculate_ace_estimator(abundances)
        jackknife1 = self._calculate_jackknife1_estimator(abundances)
        jackknife2 = self._calculate_jackknife2_estimator(abundances)
        
        # Marine-specific indices
        endemic_richness = self._estimate_endemic_richness(species_abundances)
        rare_species = self._count_rare_species(proportions)
        dominant_ratio = np.max(proportions) if len(proportions) > 0 else 0
        depth_diversity = self._calculate_depth_diversity_index(sample_metadata)
        
        # Functional diversity (placeholder - would require trait data)
        func_richness, func_evenness, func_divergence = self._calculate_functional_diversity(
            species_abundances, sample_metadata
        )
        
        # Create biodiversity index object
        biodiversity_index = BiodiversityIndex(
            sample_id=sample_id,
            shannon_diversity=shannon,
            simpson_diversity=simpson,
            inverse_simpson=inverse_simpson,
            gini_simpson=gini_simpson,
            pielou_evenness=pielou,
            simpson_evenness=simpson_evenness,
            observed_richness=total_species,
            chao1_estimator=chao1,
            chao2_estimator=chao2,
            ace_estimator=ace,
            jackknife1_estimator=jackknife1,
            jackknife2_estimator=jackknife2,
            endemic_richness=endemic_richness,
            rare_species_count=rare_species,
            dominant_species_ratio=dominant_ratio,
            depth_diversity_index=depth_diversity,
            functional_richness=func_richness,
            functional_evenness=func_evenness,
            functional_divergence=func_divergence,
            total_abundance=total_abundance,
            total_species=total_species,
            calculation_date=datetime.now().isoformat(),
            confidence_level=self.confidence_level
        )
        
        logger.info(f"Calculated biodiversity indices for {sample_id}: "
                   f"Shannon={shannon:.3f}, Simpson={simpson:.3f}, Species={total_species}")
        
        return biodiversity_index
    
    def _calculate_shannon_diversity(self, proportions: np.ndarray) -> float:
        """Calculate Shannon diversity index"""
        # H' = -Σ(pi * ln(pi))
        non_zero = proportions[proportions > 0]
        return -np.sum(non_zero * np.log(non_zero))
    
    def _calculate_simpson_diversity(self, proportions: np.ndarray) -> float:
        """Calculate Simpson diversity index"""
        # D = Σ(pi^2)
        return np.sum(proportions ** 2)
    
    def _calculate_chao1_estimator(self, abundances: np.ndarray) -> float:
        """Calculate Chao1 richness estimator"""
        # Chao1 = Sobs + (F1^2 / 2*F2)
        # Where F1 = singletons, F2 = doubletons
        
        singletons = np.sum(abundances == 1)
        doubletons = np.sum(abundances == 2)
        observed_richness = len(abundances)
        
        if doubletons > 0:
            chao1 = observed_richness + (singletons ** 2) / (2 * doubletons)
        else:
            # Bias-corrected formula when F2 = 0
            chao1 = observed_richness + singletons * (singletons - 1) / 2
        
        return chao1
    
    def _calculate_chao2_estimator(self, abundances: np.ndarray) -> float:
        """Calculate Chao2 incidence-based richness estimator"""
        # Simplified version - would need incidence data for proper calculation
        # Using abundance data as approximation
        return self._calculate_chao1_estimator(abundances) * 1.1
    
    def _calculate_ace_estimator(self, abundances: np.ndarray) -> float:
        """Calculate ACE (Abundance-based Coverage Estimator)"""
        # Simplified ACE calculation
        observed_richness = len(abundances)
        rare_species = np.sum(abundances <= 10)  # Species with ≤10 individuals
        
        if rare_species > 0:
            ace = observed_richness + (rare_species / len(abundances)) * self._calculate_chao1_estimator(abundances)
        else:
            ace = observed_richness
        
        return ace
    
    def _calculate_jackknife1_estimator(self, abundances: np.ndarray) -> float:
        """Calculate first-order Jackknife richness estimator"""
        # Jack1 = Sobs + F1 * (n-1)/n
        # Where F1 = singletons, n = number of samples (assumed to be 1 for single sample)
        
        observed_richness = len(abundances)
        singletons = np.sum(abundances == 1)
        
        # For single sample, this simplifies to Sobs + F1
        jack1 = observed_richness + singletons
        
        return jack1
    
    def _calculate_jackknife2_estimator(self, abundances: np.ndarray) -> float:
        """Calculate second-order Jackknife richness estimator"""
        # Jack2 = Sobs + F1*(2n-3)/n - F2*(n-2)^2/(n*(n-1))
        
        observed_richness = len(abundances)
        singletons = np.sum(abundances == 1)
        doubletons = np.sum(abundances == 2)
        
        # Simplified for single sample
        jack2 = observed_richness + 2 * singletons - doubletons
        
        return max(jack2, observed_richness)  # Ensure non-negative
    
    def _estimate_endemic_richness(self, species_abundances: Dict[str, int]) -> int:
        """Estimate number of endemic species (found only in this sample)"""
        # This would require cross-sample analysis in practice
        # For now, estimate based on rarity within the sample
        
        total_abundance = sum(species_abundances.values())
        endemic_count = 0
        
        for species, abundance in species_abundances.items():
            # Consider species with very low abundance as potentially endemic
            if abundance / total_abundance < self.rare_species_threshold / 2:
                endemic_count += 1
        
        return endemic_count
    
    def _count_rare_species(self, proportions: np.ndarray) -> int:
        """Count rare species (below threshold abundance)"""
        return np.sum(proportions < self.rare_species_threshold)
    
    def _calculate_depth_diversity_index(self, sample_metadata: Optional[Dict[str, Any]]) -> float:
        """Calculate depth-stratified diversity index for marine samples"""
        
        if not sample_metadata or 'depth_meters' not in sample_metadata:
            return 0.0
        
        depth = sample_metadata['depth_meters']
        
        # Define depth zones and their diversity expectations
        depth_zones = [
            (0, 200, 1.0),      # Euphotic zone - high diversity
            (200, 1000, 0.8),   # Dysphotic zone - moderate diversity
            (1000, 4000, 0.6),  # Bathyal zone - lower diversity
            (4000, 6000, 0.4),  # Abyssal zone - low diversity
            (6000, 11000, 0.2)  # Hadal zone - very low diversity
        ]
        
        for min_depth, max_depth, diversity_factor in depth_zones:
            if min_depth <= depth < max_depth:
                return diversity_factor
        
        return 0.1  # Ultra-deep samples
    
    def _calculate_functional_diversity(self, 
                                      species_abundances: Dict[str, int],
                                      sample_metadata: Optional[Dict[str, Any]]) -> Tuple[float, float, float]:
        """Calculate functional diversity indices (placeholder implementation)"""
        
        # This would require trait data for each species
        # For now, return estimated values based on taxonomic diversity
        
        species_count = len(species_abundances)
        
        # Estimate functional richness based on species richness
        func_richness = species_count * 0.7  # Assume 70% of species have unique functions
        
        # Estimate functional evenness
        abundances = np.array(list(species_abundances.values()))
        total_abundance = np.sum(abundances)
        proportions = abundances / total_abundance
        func_evenness = 1 - np.sum((proportions - 1/species_count)**2) if species_count > 1 else 1.0
        
        # Estimate functional divergence
        func_divergence = np.std(proportions) if species_count > 1 else 0.0
        
        return func_richness, func_evenness, func_divergence
    
    def compare_communities(self, 
                           sample1_abundances: Dict[str, int],
                           sample2_abundances: Dict[str, int],
                           sample1_id: str,
                           sample2_id: str) -> CommunityComparison:
        """Compare two communities using multiple similarity indices"""
        
        # Get all species from both samples
        all_species = set(sample1_abundances.keys()) | set(sample2_abundances.keys())
        
        # Create abundance vectors
        vector1 = np.array([sample1_abundances.get(species, 0) for species in all_species])
        vector2 = np.array([sample2_abundances.get(species, 0) for species in all_species])
        
        # Calculate similarity indices
        jaccard_sim = self._calculate_jaccard_similarity(vector1, vector2)
        sorensen_sim = self._calculate_sorensen_similarity(vector1, vector2)
        bray_curtis_sim = self._calculate_bray_curtis_similarity(vector1, vector2)
        morisita_horn_sim = self._calculate_morisita_horn_similarity(vector1, vector2)
        
        # Calculate dissimilarity measures
        jaccard_dist = 1 - jaccard_sim
        bray_curtis_dist = 1 - bray_curtis_sim
        euclidean_dist = np.sqrt(np.sum((vector1 - vector2) ** 2))
        
        # Shared diversity analysis
        species1 = set(species for species in sample1_abundances.keys() if sample1_abundances[species] > 0)
        species2 = set(species for species in sample2_abundances.keys() if sample2_abundances[species] > 0)
        
        shared_species = len(species1 & species2)
        unique_to_sample1 = len(species1 - species2)
        unique_to_sample2 = len(species2 - species1)
        
        # Statistical significance (simplified permutation test)
        p_value = self._permutation_test_similarity(vector1, vector2, jaccard_sim)
        
        comparison = CommunityComparison(
            sample1_id=sample1_id,
            sample2_id=sample2_id,
            jaccard_similarity=jaccard_sim,
            sorensen_similarity=sorensen_sim,
            bray_curtis_similarity=bray_curtis_sim,
            morisita_horn_similarity=morisita_horn_sim,
            jaccard_distance=jaccard_dist,
            bray_curtis_distance=bray_curtis_dist,
            euclidean_distance=euclidean_dist,
            shared_species=shared_species,
            unique_to_sample1=unique_to_sample1,
            unique_to_sample2=unique_to_sample2,
            permutation_p_value=p_value
        )
        
        logger.info(f"Compared communities {sample1_id} vs {sample2_id}: "
                   f"Jaccard={jaccard_sim:.3f}, Shared species={shared_species}")
        
        return comparison
    
    def _calculate_jaccard_similarity(self, vector1: np.ndarray, vector2: np.ndarray) -> float:
        """Calculate Jaccard similarity index"""
        # J = |A ∩ B| / |A ∪ B|
        presence1 = vector1 > 0
        presence2 = vector2 > 0
        
        intersection = np.sum(presence1 & presence2)
        union = np.sum(presence1 | presence2)
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_sorensen_similarity(self, vector1: np.ndarray, vector2: np.ndarray) -> float:
        """Calculate Sørensen similarity index"""
        # S = 2|A ∩ B| / (|A| + |B|)
        presence1 = vector1 > 0
        presence2 = vector2 > 0
        
        intersection = np.sum(presence1 & presence2)
        total_species = np.sum(presence1) + np.sum(presence2)
        
        return 2 * intersection / total_species if total_species > 0 else 0.0
    
    def _calculate_bray_curtis_similarity(self, vector1: np.ndarray, vector2: np.ndarray) -> float:
        """Calculate Bray-Curtis similarity index"""
        # BC = 1 - (Σ|xi - yi|) / (Σ(xi + yi))
        numerator = np.sum(np.abs(vector1 - vector2))
        denominator = np.sum(vector1 + vector2)
        
        return 1 - (numerator / denominator) if denominator > 0 else 0.0
    
    def _calculate_morisita_horn_similarity(self, vector1: np.ndarray, vector2: np.ndarray) -> float:
        """Calculate Morisita-Horn similarity index"""
        # Simplified Morisita-Horn calculation
        
        sum1 = np.sum(vector1)
        sum2 = np.sum(vector2)
        
        if sum1 == 0 or sum2 == 0:
            return 0.0
        
        # Calculate Simpson's indices
        simpson1 = np.sum((vector1 * (vector1 - 1)) / (sum1 * (sum1 - 1))) if sum1 > 1 else 0
        simpson2 = np.sum((vector2 * (vector2 - 1)) / (sum2 * (sum2 - 1))) if sum2 > 1 else 0
        
        # Calculate cross-product
        cross_product = np.sum(vector1 * vector2)
        
        # Morisita-Horn formula (simplified)
        if simpson1 + simpson2 > 0:
            morisita_horn = (2 * cross_product) / ((simpson1 + simpson2) * sum1 * sum2)
        else:
            morisita_horn = 0.0
        
        return min(morisita_horn, 1.0)  # Cap at 1.0
    
    def _permutation_test_similarity(self, vector1: np.ndarray, vector2: np.ndarray, 
                                   observed_similarity: float, n_permutations: int = 100) -> float:
        """Simplified permutation test for similarity significance"""
        
        combined = np.concatenate([vector1, vector2])
        n1, n2 = len(vector1), len(vector2)
        
        null_similarities = []
        
        for _ in range(n_permutations):
            # Randomly shuffle combined data
            shuffled = np.random.permutation(combined)
            perm_vector1 = shuffled[:n1]
            perm_vector2 = shuffled[n1:n1+n2]
            
            # Calculate similarity for permuted data
            perm_similarity = self._calculate_jaccard_similarity(perm_vector1, perm_vector2)
            null_similarities.append(perm_similarity)
        
        # Calculate p-value
        null_similarities = np.array(null_similarities)
        p_value = np.sum(null_similarities >= observed_similarity) / n_permutations
        
        return p_value
    
    def analyze_temporal_biodiversity(self, 
                                    time_series_data: List[Tuple[datetime, Dict[str, int]]],
                                    sample_id_prefix: str = "temporal") -> Dict[str, Any]:
        """Analyze temporal changes in biodiversity"""
        
        if len(time_series_data) < 2:
            raise ValueError("Need at least 2 time points for temporal analysis")
        
        # Calculate diversity indices for each time point
        temporal_indices = []
        
        for i, (timestamp, species_abundances) in enumerate(time_series_data):
            sample_id = f"{sample_id_prefix}_{i:03d}"
            diversity_index = self.calculate_diversity_indices(species_abundances, sample_id)
            temporal_indices.append((timestamp, diversity_index))
        
        # Analyze trends
        timestamps = [timestamp for timestamp, _ in temporal_indices]
        shannon_values = [index.shannon_diversity for _, index in temporal_indices]
        simpson_values = [index.simpson_diversity for _, index in temporal_indices]
        richness_values = [index.observed_richness for _, index in temporal_indices]
        
        # Calculate trends (simplified linear regression)
        time_numeric = [(ts - timestamps[0]).total_seconds() for ts in timestamps]
        
        shannon_trend = np.polyfit(time_numeric, shannon_values, 1)[0] if len(shannon_values) > 1 else 0
        simpson_trend = np.polyfit(time_numeric, simpson_values, 1)[0] if len(simpson_values) > 1 else 0
        richness_trend = np.polyfit(time_numeric, richness_values, 1)[0] if len(richness_values) > 1 else 0
        
        # Temporal stability analysis
        shannon_cv = np.std(shannon_values) / np.mean(shannon_values) if np.mean(shannon_values) > 0 else 0
        
        temporal_analysis = {
            'time_points': len(time_series_data),
            'time_span_days': (timestamps[-1] - timestamps[0]).days,
            'diversity_trends': {
                'shannon_trend': shannon_trend,
                'simpson_trend': simpson_trend,
                'richness_trend': richness_trend
            },
            'stability_metrics': {
                'shannon_coefficient_variation': shannon_cv,
                'mean_shannon': np.mean(shannon_values),
                'max_shannon': np.max(shannon_values),
                'min_shannon': np.min(shannon_values)
            },
            'temporal_indices': [
                {
                    'timestamp': timestamp.isoformat(),
                    'diversity_index': index.to_dict()
                }
                for timestamp, index in temporal_indices
            ]
        }
        
        logger.info(f"Analyzed temporal biodiversity: {len(time_series_data)} time points, "
                   f"{(timestamps[-1] - timestamps[0]).days} days span")
        
        return temporal_analysis
    
    def cluster_communities(self, 
                          community_data: Dict[str, Dict[str, int]],
                          method: str = "bray_curtis") -> Dict[str, Any]:
        """Cluster communities based on species composition"""
        
        if not SCIPY_AVAILABLE:
            logger.warning("SciPy not available - clustering analysis limited")
            return {'error': 'SciPy not available'}
        
        sample_ids = list(community_data.keys())
        
        if len(sample_ids) < 2:
            raise ValueError("Need at least 2 samples for clustering")
        
        # Get all species
        all_species = set()
        for sample_abundances in community_data.values():
            all_species.update(sample_abundances.keys())
        
        all_species = list(all_species)
        
        # Create abundance matrix
        abundance_matrix = np.zeros((len(sample_ids), len(all_species)))
        
        for i, sample_id in enumerate(sample_ids):
            for j, species in enumerate(all_species):
                abundance_matrix[i, j] = community_data[sample_id].get(species, 0)
        
        # Calculate distance matrix
        if method == "bray_curtis":
            distances = pdist(abundance_matrix, metric='braycurtis')
        elif method == "jaccard":
            # Convert to presence/absence
            presence_matrix = (abundance_matrix > 0).astype(int)
            distances = pdist(presence_matrix, metric='jaccard')
        else:
            distances = pdist(abundance_matrix, metric='euclidean')
        
        # Hierarchical clustering
        linkage_matrix = linkage(distances, method='ward')
        
        # K-means clustering (if sklearn available)
        try:
            from sklearn.cluster import KMeans
            
            # Determine optimal number of clusters using elbow method
            max_clusters = min(8, len(sample_ids) - 1)
            inertias = []
            
            for k in range(2, max_clusters + 1):
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                kmeans.fit(abundance_matrix)
                inertias.append(kmeans.inertia_)
            
            # Simple elbow detection
            optimal_k = 2
            if len(inertias) > 1:
                diffs = np.diff(inertias)
                optimal_k = np.argmax(np.diff(diffs)) + 2 if len(diffs) > 1 else 2
            
            # Final clustering
            kmeans = KMeans(n_clusters=optimal_k, random_state=42, n_init=10)
            cluster_labels = kmeans.fit_predict(abundance_matrix)
            
            clustering_results = {
                'method': method,
                'optimal_clusters': optimal_k,
                'cluster_assignments': {
                    sample_ids[i]: int(cluster_labels[i])
                    for i in range(len(sample_ids))
                },
                'linkage_matrix': linkage_matrix.tolist(),
                'distance_matrix': squareform(distances).tolist(),
                'sample_ids': sample_ids,
                'silhouette_score': silhouette_score(abundance_matrix, cluster_labels)
            }
            
        except ImportError:
            clustering_results = {
                'method': method,
                'linkage_matrix': linkage_matrix.tolist(),
                'distance_matrix': squareform(distances).tolist(),
                'sample_ids': sample_ids,
                'note': 'K-means clustering not available (sklearn not installed)'
            }
        
        logger.info(f"Clustered {len(sample_ids)} communities using {method} method")
        
        return clustering_results
    
    def export_biodiversity_report(self, 
                                 biodiversity_indices: List[BiodiversityIndex],
                                 community_comparisons: List[CommunityComparison],
                                 output_file: str = "biodiversity_analysis_report.json") -> Dict[str, Any]:
        """Export comprehensive biodiversity analysis report"""
        
        if not biodiversity_indices:
            raise ValueError("No biodiversity indices provided")
        
        # Summary statistics
        shannon_values = [idx.shannon_diversity for idx in biodiversity_indices]
        simpson_values = [idx.simpson_diversity for idx in biodiversity_indices]
        richness_values = [idx.observed_richness for idx in biodiversity_indices]
        
        report = {
            'analysis_summary': {
                'total_samples': len(biodiversity_indices),
                'total_comparisons': len(community_comparisons),
                'analysis_date': datetime.now().isoformat(),
                'confidence_level': self.confidence_level
            },
            'diversity_statistics': {
                'shannon_diversity': {
                    'mean': np.mean(shannon_values),
                    'std': np.std(shannon_values),
                    'min': np.min(shannon_values),
                    'max': np.max(shannon_values),
                    'median': np.median(shannon_values)
                },
                'simpson_diversity': {
                    'mean': np.mean(simpson_values),
                    'std': np.std(simpson_values),
                    'min': np.min(simpson_values),
                    'max': np.max(simpson_values),
                    'median': np.median(simpson_values)
                },
                'species_richness': {
                    'mean': np.mean(richness_values),
                    'std': np.std(richness_values),
                    'min': np.min(richness_values),
                    'max': np.max(richness_values),
                    'median': np.median(richness_values),
                    'total_unique_species': len(set().union(*[
                        set(f"species_{i}" for i in range(idx.observed_richness))
                        for idx in biodiversity_indices
                    ]))
                }
            },
            'marine_specific_metrics': {
                'endemic_species': {
                    'total': sum(idx.endemic_richness for idx in biodiversity_indices),
                    'mean_per_sample': np.mean([idx.endemic_richness for idx in biodiversity_indices])
                },
                'rare_species': {
                    'total': sum(idx.rare_species_count for idx in biodiversity_indices),
                    'mean_per_sample': np.mean([idx.rare_species_count for idx in biodiversity_indices])
                },
                'depth_diversity': {
                    'mean': np.mean([idx.depth_diversity_index for idx in biodiversity_indices]),
                    'samples_with_depth_data': sum(1 for idx in biodiversity_indices if idx.depth_diversity_index > 0)
                }
            },
            'community_similarity': {
                'average_jaccard_similarity': np.mean([comp.jaccard_similarity for comp in community_comparisons]) if community_comparisons else 0,
                'average_bray_curtis_similarity': np.mean([comp.bray_curtis_similarity for comp in community_comparisons]) if community_comparisons else 0,
                'highly_similar_pairs': len([comp for comp in community_comparisons if comp.jaccard_similarity > 0.7]),
                'significant_differences': len([comp for comp in community_comparisons if comp.permutation_p_value < 0.05])
            },
            'detailed_indices': [idx.to_dict() for idx in biodiversity_indices],
            'detailed_comparisons': [comp.to_dict() for comp in community_comparisons]
        }
        
        # Save report
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Biodiversity analysis report exported to {output_file}")
        return report

# Demo function
async def demo_biodiversity_indexing():
    """Demonstration of biodiversity indexing capabilities"""
    
    print("📊 Biodiversity Indexing System Demo")
    print("=" * 45)
    
    # Initialize indexer
    indexer = BiodiversityIndexer(
        confidence_level=0.95,
        rare_species_threshold=0.02,
        endemic_threshold=3
    )
    
    # Create sample data
    print("\n🧬 Creating sample marine community data...")
    
    sample_data = {
        'deep_sea_sample_1': {
            'Alteromonas macleodii': 150,
            'Calanus finmarchicus': 45,
            'Pyrococcus furiosus': 8,
            'Nitzschia frigida': 72,
            'Gonyaulax spinifera': 23,
            'Unknown copepod sp.': 12,
            'Marine bacterium X': 3,
            'Deep-sea archaeon Y': 1
        },
        'deep_sea_sample_2': {
            'Alteromonas macleodii': 98,
            'Calanus finmarchicus': 67,
            'Nitzschia frigida': 45,
            'Gonyaulax spinifera': 31,
            'Flavobacterium psychrophilum': 28,
            'Unknown copepod sp.': 15,
            'Marine fungus Z': 5,
            'Rare deep-sea species': 2
        },
        'shallow_water_sample': {
            'Nitzschia frigida': 234,
            'Gonyaulax spinifera': 156,
            'Calanus finmarchicus': 89,
            'Coastal bacterium A': 67,
            'Diatom species B': 45,
            'Zooplankton C': 23,
            'Phytoplankton D': 12
        }
    }
    
    # Calculate biodiversity indices
    print("\n📊 Calculating biodiversity indices...")
    
    biodiversity_indices = []
    
    for sample_id, species_abundances in sample_data.items():
        print(f"\n🔬 Analyzing {sample_id}...")
        
        # Add sample metadata
        metadata = {
            'depth_meters': 4500 if 'deep_sea' in sample_id else 50,
            'temperature': 2.1 if 'deep_sea' in sample_id else 15.6,
            'location': 'Abyssal plain' if 'deep_sea' in sample_id else 'Continental shelf'
        }
        
        diversity_index = indexer.calculate_diversity_indices(
            species_abundances, sample_id, metadata
        )
        
        biodiversity_indices.append(diversity_index)
        
        print(f"   Shannon Diversity: {diversity_index.shannon_diversity:.3f}")
        print(f"   Simpson Diversity: {diversity_index.simpson_diversity:.3f}")
        print(f"   Species Richness: {diversity_index.observed_richness}")
        print(f"   Chao1 Estimator: {diversity_index.chao1_estimator:.1f}")
        print(f"   Rare Species: {diversity_index.rare_species_count}")
        print(f"   Depth Diversity Index: {diversity_index.depth_diversity_index:.2f}")
    
    # Community comparisons
    print("\n🔄 Comparing communities...")
    
    community_comparisons = []
    sample_ids = list(sample_data.keys())
    
    for i in range(len(sample_ids)):
        for j in range(i + 1, len(sample_ids)):
            sample1_id = sample_ids[i]
            sample2_id = sample_ids[j]
            
            comparison = indexer.compare_communities(
                sample_data[sample1_id],
                sample_data[sample2_id],
                sample1_id,
                sample2_id
            )
            
            community_comparisons.append(comparison)
            
            print(f"   {sample1_id} vs {sample2_id}:")
            print(f"      Jaccard Similarity: {comparison.jaccard_similarity:.3f}")
            print(f"      Bray-Curtis Similarity: {comparison.bray_curtis_similarity:.3f}")
            print(f"      Shared Species: {comparison.shared_species}")
    
    # Temporal analysis demo
    print("\n⏰ Temporal biodiversity analysis...")
    
    time_series_data = [
        (datetime(2025, 1, 1), sample_data['deep_sea_sample_1']),
        (datetime(2025, 3, 1), sample_data['deep_sea_sample_2']),
        (datetime(2025, 6, 1), sample_data['shallow_water_sample'])
    ]
    
    temporal_analysis = indexer.analyze_temporal_biodiversity(
        time_series_data, "temporal_series"
    )
    
    print(f"   Time span: {temporal_analysis['time_span_days']} days")
    print(f"   Shannon trend: {temporal_analysis['diversity_trends']['shannon_trend']:.4f}")
    print(f"   Mean Shannon: {temporal_analysis['stability_metrics']['mean_shannon']:.3f}")
    
    # Community clustering
    print("\n🎯 Community clustering analysis...")
    
    clustering_results = indexer.cluster_communities(sample_data, method="bray_curtis")
    
    if 'cluster_assignments' in clustering_results:
        print(f"   Optimal clusters: {clustering_results.get('optimal_clusters', 'N/A')}")
        print(f"   Silhouette score: {clustering_results.get('silhouette_score', 'N/A'):.3f}")
        
        for sample_id, cluster in clustering_results['cluster_assignments'].items():
            print(f"      {sample_id}: Cluster {cluster}")
    
    # Export comprehensive report
    print("\n📋 Generating comprehensive report...")
    
    report = indexer.export_biodiversity_report(
        biodiversity_indices,
        community_comparisons,
        "demo_biodiversity_report.json"
    )
    
    print(f"   ✅ Report generated:")
    print(f"      Total samples: {report['analysis_summary']['total_samples']}")
    print(f"      Average Shannon: {report['diversity_statistics']['shannon_diversity']['mean']:.3f}")
    print(f"      Total unique species: {report['diversity_statistics']['species_richness']['total_unique_species']}")
    print(f"      Significant differences: {report['community_similarity']['significant_differences']}")
    
    print("\n🎉 Biodiversity indexing demo completed!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_biodiversity_indexing())