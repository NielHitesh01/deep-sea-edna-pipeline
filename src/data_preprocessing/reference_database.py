"""
Reference Database Integration Module for Deep-Sea eDNA Pipeline

This module provides functionality to:
1. Parse and manage reference databases (NCBI, PR2, Silva, etc.)
2. Assign taxonomic labels to sequences
3. Create training datasets with known taxonomic classifications
4. Handle sequence similarity matching for classification
"""

from typing import Dict, List, Optional, Tuple, Set, Any
import pandas as pd  # type: ignore
import numpy as np
import json
import requests  # type: ignore
import time
import os
from Bio import SeqIO, Entrez  # type: ignore
from Bio.Blast import NCBIWWW, NCBIXML  # type: ignore
from collections import Counter
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaxonomicDatabase:
    """
    Manages taxonomic reference databases for eDNA classification.
    """
    
    def __init__(self, name: str, db_path: Optional[str] = None):
        self.name = name
        self.db_path = db_path
        self.sequences: Dict[str, str] = {}  # seq_id -> sequence
        self.taxonomy: Dict[str, Dict[str, str]] = {}  # seq_id -> taxonomic info
        self.kmer_index: Dict[str, Set[str]] = {}  # k-mer -> set of seq_ids
        
    def load_fasta_with_taxonomy(self, fasta_file: str, taxonomy_file: str, k: int = 6):
        """
        Load sequences from FASTA and taxonomic information from CSV.
        
        Args:
            fasta_file: Path to FASTA file with reference sequences
            taxonomy_file: Path to CSV with taxonomic classifications
            k: K-mer length for indexing
        """
        logger.info(f"Loading reference database: {fasta_file}")
        
        # Load taxonomic information
        try:
            taxonomy_df = pd.read_csv(taxonomy_file)  # type: ignore
            taxonomy_dict = {}
            
            for _, row in taxonomy_df.iterrows():  # type: ignore
                seq_id = row['sequence_id']  # type: ignore
                taxonomy_dict[seq_id] = {
                    'kingdom': row.get('kingdom', 'Unknown'),  # type: ignore
                    'phylum': row.get('phylum', 'Unknown'),  # type: ignore
                    'class': row.get('class', 'Unknown'),  # type: ignore
                    'order': row.get('order', 'Unknown'),  # type: ignore
                    'family': row.get('family', 'Unknown'),  # type: ignore
                    'genus': row.get('genus', 'Unknown'),  # type: ignore
                    'species': row.get('species', 'Unknown')  # type: ignore
                }
                
        except Exception as e:
            logger.error(f"Error loading taxonomy file: {e}")
            return
        
        # Load sequences and build k-mer index
        try:
            sequence_count = 0
            for record in SeqIO.parse(fasta_file, "fasta"):  # type: ignore
                seq_id = record.id  # type: ignore
                sequence = str(record.seq).upper()  # type: ignore
                
                if seq_id in taxonomy_dict:
                    self.sequences[seq_id] = sequence
                    self.taxonomy[seq_id] = taxonomy_dict[seq_id]
                    
                    # Build k-mer index for fast similarity searching
                    self._add_sequence_to_kmer_index(seq_id, sequence, k)  # type: ignore
                    sequence_count += 1
                    
                    if sequence_count % 1000 == 0:
                        logger.info(f"Loaded {sequence_count} sequences...")
                        
        except Exception as e:
            logger.error(f"Error loading FASTA file: {e}")
            return
            
        logger.info(f"Successfully loaded {len(self.sequences)} reference sequences")
        logger.info(f"Built k-mer index with {len(self.kmer_index)} unique k-mers")
    
    def _add_sequence_to_kmer_index(self, seq_id: str, sequence: str, k: int):
        """Add sequence to k-mer index for fast similarity searching."""
        if len(sequence) < k:
            return
            
        for i in range(len(sequence) - k + 1):
            kmer = sequence[i:i+k]
            if kmer not in self.kmer_index:
                self.kmer_index[kmer] = set()
            self.kmer_index[kmer].add(seq_id)
    
    def find_similar_sequences(self, query_sequence: str, k: int = 6, 
                              min_shared_kmers: int = 10) -> List[Tuple[str, int, Dict[str, str]]]:
        """
        Find reference sequences similar to the query based on shared k-mers.
        
        Args:
            query_sequence: DNA sequence to query
            k: K-mer length
            min_shared_kmers: Minimum number of shared k-mers for a match
            
        Returns:
            List of tuples (seq_id, shared_kmer_count, taxonomy)
        """
        query_sequence = query_sequence.upper()
        query_kmers: Set[str] = set()
        
        # Extract k-mers from query
        for i in range(len(query_sequence) - k + 1):
            kmer = query_sequence[i:i+k]
            query_kmers.add(kmer)
        
        # Count shared k-mers with each reference sequence
        similarity_scores: Dict[str, int] = {}
        
        for kmer in query_kmers:
            if kmer in self.kmer_index:
                for seq_id in self.kmer_index[kmer]:
                    similarity_scores[seq_id] = similarity_scores.get(seq_id, 0) + 1
        
        # Filter by minimum threshold and sort by similarity
        results = [
            (seq_id, score, self.taxonomy[seq_id])
            for seq_id, score in similarity_scores.items()
            if score >= min_shared_kmers
        ]
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results
    
    def classify_sequence(self, query_sequence: str, 
                         classification_level: str = 'class') -> Optional[str]:
        """
        Classify a sequence at the specified taxonomic level.
        
        Args:
            query_sequence: DNA sequence to classify
            classification_level: Taxonomic level for classification
            
        Returns:
            Predicted taxonomic classification or None
        """
        similar_sequences = self.find_similar_sequences(query_sequence)
        
        if not similar_sequences:
            return None
        
        # Use the most similar sequence for classification
        best_match = similar_sequences[0]
        return best_match[2].get(classification_level, 'Unknown')
    
    def create_training_dataset(self, output_dir: str, samples_per_class: int = 100,
                               sequence_length: int = 150, k: int = 6) -> Tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], List[str]]:
        """
        Create a training dataset by sampling from reference sequences.
        
        Args:
            output_dir: Directory to save the dataset
            samples_per_class: Number of samples per taxonomic class
            sequence_length: Length of sequence fragments to extract
            k: K-mer length for feature extraction
            
        Returns:
            Tuple of (features, labels, class_names)
        """
        from ..data_preprocessing.enhanced_preprocess import create_kmer_feature_matrix  # type: ignore
        
        logger.info("Creating training dataset from reference sequences...")
        
        # Group sequences by classification
        class_sequences: Dict[str, List[str]] = {}
        
        for seq_id, taxonomy in self.taxonomy.items():
            class_name = taxonomy.get('class', 'Unknown')
            if class_name != 'Unknown':
                if class_name not in class_sequences:
                    class_sequences[class_name] = []
                class_sequences[class_name].append(self.sequences[seq_id])
        
        # Sample sequences for each class
        sampled_data: Dict[str, Counter[str]] = {}
        class_names: List[str] = []
        
        for class_name, sequences in class_sequences.items():
            if len(sequences) < 10:  # Skip classes with too few sequences
                continue
                
            class_names.append(class_name)
            sampled_fragments: List[str] = []
            
            # Sample random fragments from sequences
            for _ in range(min(samples_per_class, len(sequences) * 5)):
                seq = np.random.choice(sequences)  # type: ignore
                if len(seq) >= sequence_length:
                    start_pos = np.random.randint(0, len(seq) - sequence_length + 1)
                    fragment = seq[start_pos:start_pos + sequence_length]
                    sampled_fragments.append(fragment)
            
            # Convert to k-mer features
            kmer_data: Dict[str, Counter[str]] = {}
            for i, fragment in enumerate(sampled_fragments):
                sample_name = f"{class_name}_{i}"
                kmer_counts = Counter[str]()
                
                for j in range(len(fragment) - k + 1):
                    kmer = fragment[j:j+k]
                    kmer_counts[kmer] += 1
                
                kmer_data[sample_name] = kmer_counts
            
            sampled_data.update(kmer_data)
        
        # Create feature matrix
        features, sample_names, vocabulary = create_kmer_feature_matrix(sampled_data)  # type: ignore
        
        # Create labels
        labels: List[int] = []
        for sample_name in sample_names:
            class_name = sample_name.split('_')[0]
            labels.append(class_names.index(class_name))
        
        labels_array = np.array(labels)
        
        # Save dataset
        os.makedirs(output_dir, exist_ok=True)
        
        np.save(os.path.join(output_dir, 'features.npy'), features)
        np.save(os.path.join(output_dir, 'labels.npy'), labels_array)
        
        with open(os.path.join(output_dir, 'class_names.json'), 'w') as f:
            json.dump(class_names, f)
        
        with open(os.path.join(output_dir, 'vocabulary.json'), 'w') as f:
            json.dump(vocabulary, f)
        
        logger.info(f"Created training dataset: {features.shape} features, {len(class_names)} classes")
        return features, labels_array, class_names

class NCBIQueryTool:
    """
    Tool for querying NCBI databases to retrieve sequences and taxonomic information.
    """
    
    def __init__(self, email: str, api_key: Optional[str] = None):
        """
        Initialize NCBI query tool.
        
        Args:
            email: Email address (required by NCBI)
            api_key: NCBI API key (optional, but increases rate limits)
        """
        Entrez.email = email  # type: ignore
        if api_key:
            Entrez.api_key = api_key  # type: ignore
        self.rate_limit_delay = 0.5  # Seconds between requests
    
    def search_sequences(self, query: str, database: str = "nucleotide", 
                        max_results: int = 100) -> List[str]:
        """
        Search for sequences in NCBI database.
        
        Args:
            query: Search query (e.g., "deep sea marine microorganisms")
            database: NCBI database to search
            max_results: Maximum number of results
            
        Returns:
            List of sequence IDs
        """
        try:
            handle = Entrez.esearch(  # type: ignore
                db=database,
                term=query,
                retmax=max_results
            )
            search_results = Entrez.read(handle)  # type: ignore
            handle.close()
            
            return search_results["IdList"]  # type: ignore
            
        except Exception as e:
            logger.error(f"Error searching NCBI: {e}")
            return []
    
    def fetch_sequences_with_taxonomy(self, seq_ids: List[str]) -> Dict[str, Dict[str, str]]:
        """
        Fetch sequences and their taxonomic information from NCBI.
        
        Args:
            seq_ids: List of NCBI sequence IDs
            
        Returns:
            Dictionary mapping seq_id to sequence and taxonomy info
        """
        results: Dict[str, Dict[str, str]] = {}
        
        for i, seq_id in enumerate(seq_ids):
            try:
                # Fetch sequence
                handle = Entrez.efetch(  # type: ignore
                    db="nucleotide",
                    id=seq_id,
                    rettype="fasta",
                    retmode="text"
                )
                sequence_record = SeqIO.read(handle, "fasta")  # type: ignore
                handle.close()
                
                # Fetch taxonomic information
                handle = Entrez.efetch(  # type: ignore
                    db="nucleotide",
                    id=seq_id,
                    rettype="gb",
                    retmode="xml"
                )
                gb_record = Entrez.read(handle)  # type: ignore
                handle.close()
                
                # Extract taxonomic info from GenBank record
                taxonomy_info = self._extract_taxonomy_from_gb(gb_record[0])  # type: ignore
                
                results[seq_id] = {
                    'sequence': str(sequence_record.seq),  # type: ignore
                    **taxonomy_info
                }
                
                # Rate limiting
                time.sleep(self.rate_limit_delay)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Fetched {i + 1}/{len(seq_ids)} sequences")
                    
            except Exception as e:
                logger.error(f"Error fetching sequence {seq_id}: {e}")
                continue
        
        return results
    
    def _extract_taxonomy_from_gb(self, gb_record: Dict[str, Any]) -> Dict[str, str]:
        """Extract taxonomic information from GenBank record."""
        taxonomy = {
            'kingdom': 'Unknown',
            'phylum': 'Unknown', 
            'class': 'Unknown',
            'order': 'Unknown',
            'family': 'Unknown',
            'genus': 'Unknown',
            'species': 'Unknown'
        }
        
        try:
            # Extract from organism field
            organism = gb_record.get('GBSeq_organism', '')  # type: ignore
            if organism:
                taxonomy['species'] = organism
                
            # Extract from taxonomy field
            taxonomy_str = gb_record.get('GBSeq_taxonomy', '')  # type: ignore
            if taxonomy_str:
                tax_parts = [part.strip() for part in taxonomy_str.split(';')]  # type: ignore
                
                # Map common taxonomic levels
                for part in tax_parts:
                    part_lower = part.lower()
                    if 'bacteria' in part_lower or 'archaea' in part_lower:
                        taxonomy['kingdom'] = part
                    elif part_lower.endswith('phyta') or part_lower.endswith('mycota'):
                        taxonomy['phylum'] = part
                    elif part_lower.endswith('ales'):
                        taxonomy['order'] = part
                    elif part_lower.endswith('aceae') or part_lower.endswith('idae'):
                        taxonomy['family'] = part
                        
        except Exception as e:
            logger.error(f"Error extracting taxonomy: {e}")
        
        return taxonomy

# Example usage
if __name__ == "__main__":
    # Example: Create a simple reference database
    print("Testing reference database functionality...")
    
    # This would normally load from real database files
    # For demonstration, we'll create a minimal example
    db = TaxonomicDatabase("test_db")
    
    # In practice, you would load from actual reference files:
    # db.load_fasta_with_taxonomy("references.fasta", "taxonomy.csv")
    
    print("Reference database module ready for integration!")