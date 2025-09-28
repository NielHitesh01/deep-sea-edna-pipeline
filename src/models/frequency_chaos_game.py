"""
Frequency Chaos Game Representation (FCGR) for DNA Sequences
===========================================================

This module implements the Frequency Chaos Game Representation algorithm
for converting DNA sequences into 2D matrices/images based on k-mer frequencies.
FCGR is a powerful, alignment-free method that reveals unique patterns in sequences
and is ideal for unsupervised learning and novel species discovery.

Key Features:
- Converts DNA sequences to 2D frequency matrices
- Supports multiple k-mer lengths (k=3,4,5,6,7,8)
- Visualization capabilities for pattern analysis
- Efficient numpy-based implementation
- Memory-optimized for large sequences

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import numpy as np
from numpy.typing import NDArray
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from typing import List, Dict, Tuple, Optional, Union, Any
import logging
from pathlib import Path
from Bio import SeqIO
import warnings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FCGRGenerator:
    """
    Frequency Chaos Game Representation (FCGR) generator for DNA sequences.
    
    FCGR converts DNA sequences into 2D frequency matrices by mapping nucleotides
    to quadrants and tracking k-mer occurrence patterns. This creates unique
    "fingerprints" for sequences that can be used for clustering and classification.
    """
    
    def __init__(self, k: int = 6, resolution: int = 256):
        """
        Initialize FCGR generator.
        
        Args:
            k: K-mer length (default: 6)
            resolution: Resolution of output matrix (default: 256x256)
        """
        if k < 1 or k > 10:
            raise ValueError("K-mer length must be between 1 and 10")
        if resolution < 16 or resolution > 2048:
            raise ValueError("Resolution must be between 16 and 2048")
            
        self.k = k
        self.resolution = resolution
        self.kmer_coordinates: Dict[str, Tuple[int, int]] = {}
        
        # Nucleotide to coordinate mappings
        self.nuc_mapping = {
            'A': (0, 0), 'T': (0, 1), 'G': (1, 0), 'C': (1, 1)
        }
        
        # Pre-compute coordinate mappings for efficiency
        self._precompute_coordinates()
        
        logger.info(f"FCGR Generator initialized: k={k}, resolution={resolution}")
    
    def _precompute_coordinates(self) -> None:
        """Pre-compute coordinate mappings for all possible k-mers."""
        self.kmer_coordinates: Dict[str, Tuple[int, int]] = {}
        
        # Generate all possible k-mers
        nucleotides = ['A', 'T', 'G', 'C']
        
        def generate_kmers(length: int) -> List[str]:
            """Generate all possible k-mers of given length."""
            if length == 1:
                return nucleotides
            
            kmers: List[str] = []
            for nuc in nucleotides:
                for kmer in generate_kmers(length - 1):
                    kmers.append(nuc + kmer)
            return kmers
        
        all_kmers = generate_kmers(self.k)
        
        # Calculate coordinates for each k-mer
        for kmer in all_kmers:
            x, y = self._calculate_coordinates(kmer)
            self.kmer_coordinates[kmer] = (x, y)
        
        logger.info(f"Pre-computed coordinates for {len(all_kmers)} k-mers")
    
    def _calculate_coordinates(self, kmer: str) -> Tuple[int, int]:
        """
        Calculate FCGR coordinates for a k-mer.
        
        Args:
            kmer: K-mer string
            
        Returns:
            Tuple of (x, y) coordinates
        """
        x, y = 0, 0
        max_coord = self.resolution - 1
        
        for i, nuc in enumerate(kmer):
            if nuc not in self.nuc_mapping:
                continue
                
            # Get nucleotide mapping
            nuc_x, nuc_y = self.nuc_mapping[nuc]
            
            # Calculate position contribution
            coord_contribution = max_coord // (4 ** (i + 1))
            
            x += nuc_x * coord_contribution
            y += nuc_y * coord_contribution
        
        return int(x), int(y)
    
    def _clean_sequence(self, sequence: str) -> str:
        """
        Clean DNA sequence by removing invalid characters.
        
        Args:
            sequence: Raw DNA sequence string
            
        Returns:
            Cleaned sequence with only valid nucleotides
        """
        # Convert to uppercase and keep only valid nucleotides
        valid_nucs = set('ATGC')
        cleaned = ''.join(c.upper() for c in sequence if c.upper() in valid_nucs)
        
        if len(cleaned) < self.k:
            warnings.warn(f"Sequence too short ({len(cleaned)}) for k={self.k}")
            return ""
        
        return cleaned
    
    def generate_fcgr(self, sequence: str, normalize: bool = True) -> NDArray[np.floating[Any]]:
        """
        Generate FCGR matrix for a DNA sequence.
        
        Args:
            sequence: DNA sequence string
            normalize: Whether to normalize frequencies (default: True)
            
        Returns:
            2D numpy array representing the FCGR matrix
        """
        # Clean sequence
        cleaned_seq = self._clean_sequence(sequence)
        if not cleaned_seq:
            return np.zeros((self.resolution, self.resolution))
        
        # Initialize FCGR matrix
        fcgr_matrix = np.zeros((self.resolution, self.resolution))
        
        # Process k-mers
        kmer_count = 0
        for i in range(len(cleaned_seq) - self.k + 1):
            kmer = cleaned_seq[i:i + self.k]
            
            if kmer in self.kmer_coordinates:
                x, y = self.kmer_coordinates[kmer]
                fcgr_matrix[x, y] += 1
                kmer_count += 1
        
        # Normalize if requested
        if normalize and kmer_count > 0:
            fcgr_matrix = fcgr_matrix / kmer_count
        
        return fcgr_matrix
    
    def process_fasta_file(self, fasta_path: str, max_sequences: Optional[int] = None) -> Dict[str, NDArray[np.floating[Any]]]:
        """
        Process multiple sequences from a FASTA file.
        
        Args:
            fasta_path: Path to FASTA file
            max_sequences: Maximum number of sequences to process (None for all)
            
        Returns:
            Dictionary mapping sequence IDs to FCGR matrices
        """
        fcgr_data: Dict[str, NDArray[np.floating[Any]]] = {}
        
        try:
            sequence_count = 0
            for record in SeqIO.parse(fasta_path, "fasta"):
                if max_sequences and sequence_count >= max_sequences:
                    break
                
                sequence_id = record.id
                sequence = str(record.seq)
                
                fcgr_matrix = self.generate_fcgr(sequence)
                fcgr_data[sequence_id] = fcgr_matrix
                
                sequence_count += 1
                if sequence_count % 100 == 0:
                    logger.info(f"Processed {sequence_count} sequences...")
        
        except Exception as e:
            logger.error(f"Error processing FASTA file: {e}")
            raise
        
        logger.info(f"Generated FCGR matrices for {len(fcgr_data)} sequences")
        return fcgr_data
    
    def visualize_fcgr(self, fcgr_matrix: NDArray[np.floating[Any]], title: str = "FCGR Matrix",
                      save_path: Optional[str] = None, figsize: Tuple[int, int] = (10, 8)) -> Figure:
        """
        Visualize FCGR matrix as a heatmap.
        
        Args:
            fcgr_matrix: FCGR matrix to visualize
            title: Plot title
            save_path: Optional path to save the figure
            figsize: Figure size tuple
            
        Returns:
            Matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=figsize)
        
        # Create heatmap
        im = ax.imshow(fcgr_matrix, cmap='viridis', interpolation='nearest')
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('k-mer Frequency', rotation=270, labelpad=20)
        
        # Set labels and title
        ax.set_title(f'{title}\n(k={self.k}, resolution={self.resolution})')
        ax.set_xlabel('Y Coordinate')
        ax.set_ylabel('X Coordinate')
        
        # Add quadrant labels
        ax.text(self.resolution * 0.25, self.resolution * 0.25, 'A',
               ha='center', va='center', fontsize=16, color='white', weight='bold')
        ax.text(self.resolution * 0.75, self.resolution * 0.25, 'T',
               ha='center', va='center', fontsize=16, color='white', weight='bold')
        ax.text(self.resolution * 0.25, self.resolution * 0.75, 'G',
               ha='center', va='center', fontsize=16, color='white', weight='bold')
        ax.text(self.resolution * 0.75, self.resolution * 0.75, 'C',
               ha='center', va='center', fontsize=16, color='white', weight='bold')
        
        plt.tight_layout()
        
        # Save if requested
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"FCGR visualization saved to {save_path}")
        
        return fig
    
    def compare_fcgr_matrices(self, fcgr_data: Dict[str, NDArray[np.floating[Any]]],
                            max_plots: int = 12, save_path: Optional[str] = None) -> Figure:
        """
        Create a comparison plot of multiple FCGR matrices.
        
        Args:
            fcgr_data: Dictionary of sequence IDs to FCGR matrices
            max_plots: Maximum number of plots to show
            save_path: Optional path to save the figure
            
        Returns:
            Matplotlib Figure object
        """
        n_plots = min(len(fcgr_data), max_plots)
        if n_plots == 0:
            logger.warning("No FCGR data provided for comparison")
            return plt.figure()
        
        # Calculate grid dimensions
        cols = min(4, n_plots)
        rows = (n_plots + cols - 1) // cols
        
        fig, axes = plt.subplots(rows, cols, figsize=(5*cols, 4*rows))
        if n_plots == 1:
            axes = [axes]
        elif rows == 1:
            axes = axes.reshape(1, -1)
        axes = axes.flatten()
        
        # Plot each FCGR matrix
        for i, (seq_id, matrix) in enumerate(list(fcgr_data.items())[:n_plots]):
            ax = axes[i]
            im = ax.imshow(matrix, cmap='viridis', interpolation='nearest')
            ax.set_title(f'{seq_id}\n(k={self.k})', fontsize=10)
            ax.set_xticks([])
            ax.set_yticks([])
            
            # Add colorbar to each subplot
            plt.colorbar(im, ax=ax, shrink=0.8)
        
        # Hide unused subplots
        for i in range(n_plots, len(axes)):
            axes[i].set_visible(False)
        
        plt.tight_layout()
        
        # Save if requested
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"FCGR comparison saved to {save_path}")
        
        return fig
    
    def calculate_fcgr_statistics(self, fcgr_matrix: NDArray[np.floating[Any]]) -> Dict[str, float]:
        """
        Calculate statistical properties of FCGR matrix.
        
        Args:
            fcgr_matrix: FCGR matrix
            
        Returns:
            Dictionary of statistical measures
        """
        stats = {
            'mean_frequency': float(np.mean(fcgr_matrix)),
            'std_frequency': float(np.std(fcgr_matrix)),
            'max_frequency': float(np.max(fcgr_matrix)),
            'min_frequency': float(np.min(fcgr_matrix)),
            'sparsity': float(np.sum(fcgr_matrix == 0) / fcgr_matrix.size),
            'entropy': self._calculate_entropy(fcgr_matrix),
            'complexity': self._calculate_complexity(fcgr_matrix)
        }
        
        return stats
    
    def _calculate_entropy(self, fcgr_matrix: NDArray[np.floating[Any]]) -> float:
        """Calculate Shannon entropy of FCGR matrix."""
        # Flatten and normalize
        flat_matrix = fcgr_matrix.flatten()
        flat_matrix = flat_matrix[flat_matrix > 0]  # Remove zeros
        
        if len(flat_matrix) == 0:
            return 0.0
        
        # Calculate probabilities
        probabilities = flat_matrix / np.sum(flat_matrix)
        
        # Calculate entropy
        entropy = -np.sum(probabilities * np.log2(probabilities + 1e-12))
        return float(entropy)
    
    def _calculate_complexity(self, fcgr_matrix: NDArray[np.floating[Any]]) -> float:
        """Calculate complexity measure based on frequency distribution."""
        # Use coefficient of variation as complexity measure
        mean_val = np.mean(fcgr_matrix)
        std_val = np.std(fcgr_matrix)
        
        if mean_val == 0:
            return 0.0
        
        complexity = std_val / mean_val
        return float(complexity)
    
    def get_feature_vector(self, fcgr_matrix: NDArray[np.floating[Any]], 
                          method: str = 'flatten') -> NDArray[np.floating[Any]]:
        """
        Extract feature vector from FCGR matrix.
        
        Args:
            fcgr_matrix: FCGR matrix
            method: Feature extraction method ('flatten', 'moments', 'statistics')
            
        Returns:
            Feature vector as numpy array
        """
        if method == 'flatten':
            return fcgr_matrix.flatten()
        
        elif method == 'moments':
            # Calculate statistical moments
            flat_matrix = fcgr_matrix.flatten()
            moments: List[float] = []
            for i in range(1, 5):  # First 4 moments
                moments.append(float(np.mean(flat_matrix ** i)))
            return np.array(moments)
        
        elif method == 'statistics':
            # Use statistical measures as features
            stats = self.calculate_fcgr_statistics(fcgr_matrix)
            return np.array(list(stats.values()))
        
        else:
            raise ValueError(f"Unknown feature extraction method: {method}")


def demo_fcgr_analysis() -> None:
    """Demonstrate FCGR analysis capabilities."""
    print("🧬 FCGR Analysis Demo")
    print("=" * 50)
    
    # Sample sequences
    sequences = {
        'sequence_1': 'ATCGATCGATCGATCGATCGATCGATCGATCG',
        'sequence_2': 'GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA',
        'sequence_3': 'TTAAGGCCTTAAGGCCTTAAGGCCTTAAGGCC'
    }
    
    # Initialize FCGR generator
    fcgr_gen = FCGRGenerator(k=4, resolution=64)
    
    # Generate FCGR matrices
    fcgr_data: Dict[str, NDArray[np.floating[Any]]] = {}
    for seq_id, seq in sequences.items():
        matrix = fcgr_gen.generate_fcgr(seq)
        fcgr_data[seq_id] = matrix
        print(f"Generated FCGR for {seq_id}: {matrix.shape}")
    
    # Create comparison visualization
    _fig = fcgr_gen.compare_fcgr_matrices(fcgr_data)
    plt.show()


if __name__ == "__main__":
    demo_fcgr_analysis()