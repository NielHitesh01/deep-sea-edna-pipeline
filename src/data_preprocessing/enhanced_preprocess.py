from typing import Optional, Dict, List, Tuple, Any
import os
import pandas as pd  # type: ignore
import numpy as np
from Bio import SeqIO  # type: ignore
from collections import Counter
import json
from pathlib import Path

def process_multiple_fastq_files(
    file_paths: List[str], 
    k: int = 6, 
    min_quality: int = 20,
    output_dir: Optional[str] = None
) -> Dict[str, Counter[str]]:
    """
    Process multiple FASTQ files and extract k-mer features from each.
    
    Args:
        file_paths (List[str]): List of paths to FASTQ files
        k (int): Length of k-mers to extract
        min_quality (int): Minimum PHRED quality score threshold
        output_dir (Optional[str]): Directory to save intermediate results
        
    Returns:
        Dict[str, Counter[str]]: Dictionary mapping file names to k-mer counts
    """
    all_results = {}
    
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    for file_path in file_paths:
        print(f"Processing {file_path}...")
        
        # Extract filename without extension for labeling
        file_name = Path(file_path).stem
        
        # Process the FASTQ file
        kmer_counts = process_fastq_file(file_path, k, min_quality)
        
        if kmer_counts:
            all_results[file_name] = kmer_counts
            
            # Save individual results if output directory specified
            if output_dir:
                output_file = os.path.join(output_dir, f"{file_name}_kmers.json")
                with open(output_file, 'w') as f:
                    # Convert Counter to regular dict for JSON serialization
                    json.dump(dict(kmer_counts), f, indent=2)
                print(f"  Saved k-mer counts to {output_file}")
        else:
            print(f"  Warning: No valid sequences found in {file_path}")
    
    return all_results  # type: ignore

def process_fastq_file(filepath: str, k: int = 6, min_quality: int = 20) -> Optional[Counter[str]]:
    """
    Enhanced version of the original function with better error handling and logging.
    """
    all_kmers: Counter[str] = Counter()
    total_reads = 0
    passed_filter_reads = 0
    invalid_bases_count = 0

    try:
        # Use SeqIO to efficiently parse the FASTQ file
        for record in SeqIO.parse(filepath, "fastq"):  # type: ignore
            total_reads += 1
            
            # Simple quality filtering: Check if all bases meet the minimum quality
            # Bio library types are not well-supported by static analysis
            quality_scores = record.letter_annotations.get("phred_quality", [])  # type: ignore
            
            if not quality_scores:
                continue
                
            is_high_quality = all(  # type: ignore
                score >= min_quality for score in quality_scores  # type: ignore
            )
            
            if is_high_quality:
                passed_filter_reads += 1
                sequence = str(record.seq).upper()  # type: ignore
                
                # Filter out sequences with ambiguous bases (N, R, Y, etc.)
                if 'N' in sequence or any(base not in 'ACGT' for base in sequence):
                    invalid_bases_count += 1
                    continue
                
                # Extract k-mers from the sequence using a sliding window
                if len(sequence) >= k:
                    for i in range(len(sequence) - k + 1):
                        kmer = sequence[i:i+k]
                        all_kmers[kmer] += 1
                    
    except FileNotFoundError:
        print(f"Error: The file at {filepath} was not found.")
        return None
    except Exception as e:
        print(f"Error processing {filepath}: {str(e)}")
        return None

    print(f"  Processed {total_reads} reads. {passed_filter_reads} passed quality filter.")
    print(f"  Filtered out {invalid_bases_count} sequences with ambiguous bases.")
    print(f"  Extracted {len(all_kmers)} unique k-mers.")
    
    return all_kmers

def create_kmer_feature_matrix(
    kmer_data: Dict[str, Counter[str]], 
    min_kmer_frequency: int = 5
) -> Tuple[np.ndarray[Any, Any], List[str], List[str]]:
    """
    Convert k-mer count dictionaries to a feature matrix suitable for machine learning.
    
    Args:
        kmer_data: Dictionary mapping sample names to k-mer counts
        min_kmer_frequency: Minimum frequency for a k-mer to be included
        
    Returns:
        Tuple of (feature_matrix, sample_names, kmer_vocabulary)
    """
    # Collect all k-mers and their total frequencies across all samples
    all_kmer_counts = Counter[str]()
    for sample_kmers in kmer_data.values():
        all_kmer_counts.update(sample_kmers)
    
    # Filter k-mers by minimum frequency to reduce noise
    filtered_kmers: Dict[str, int] = {
        kmer: count for kmer, count in all_kmer_counts.items() 
        if count >= min_kmer_frequency
    }
    
    # Create vocabulary (sorted for consistency)
    kmer_vocabulary: List[str] = sorted(filtered_kmers.keys())
    sample_names = list(kmer_data.keys())
    
    # Create feature matrix
    feature_matrix = np.zeros((len(sample_names), len(kmer_vocabulary)), dtype=np.float32)
    
    for sample_idx, (_, sample_kmers) in enumerate(kmer_data.items()):
        for kmer_idx, kmer in enumerate(kmer_vocabulary):
            feature_matrix[sample_idx, kmer_idx] = sample_kmers.get(kmer, 0)
    
    # Normalize features (optional - can help with training stability)
    # Using relative frequencies instead of raw counts
    row_sums = feature_matrix.sum(axis=1, keepdims=True)
    feature_matrix = np.divide(feature_matrix, row_sums, 
                               out=np.zeros_like(feature_matrix), 
                               where=row_sums!=0)
    
    print(f"Created feature matrix: {feature_matrix.shape}")
    print(f"Vocabulary size: {len(kmer_vocabulary)} k-mers")
    print(f"Samples: {len(sample_names)}")
    
    return feature_matrix, sample_names, kmer_vocabulary

def load_taxonomic_labels(labels_file: str) -> Dict[str, str]:
    """
    Load taxonomic labels from a CSV file.
    Expected format: sample_name,taxonomic_class
    
    Args:
        labels_file: Path to CSV file with taxonomic labels
        
    Returns:
        Dictionary mapping sample names to taxonomic classes
    """
    try:
        df = pd.read_csv(labels_file)  # type: ignore
        return dict(zip(df['sample_name'], df['taxonomic_class']))  # type: ignore
    except Exception as e:
        print(f"Error loading taxonomic labels: {str(e)}")
        return {}

# Example usage and testing
if __name__ == "__main__":
    # Test with our sample file
    sample_file = "../../data/sample.fastq"
    
    if os.path.exists(sample_file):
        print("Testing enhanced preprocessing with sample file...")
        
        # Test single file processing
        result = process_fastq_file(sample_file, k=4, min_quality=10)
        if result:
            print(f"Sample k-mer extraction successful!")
            print(f"Top 5 k-mers: {dict(result.most_common(5))}")
            
        # Test batch processing
        batch_results = process_multiple_fastq_files(
            [sample_file], 
            k=4, 
            output_dir="../../data/processed"
        )
        
        # Test feature matrix creation
        if batch_results:
            feature_matrix, sample_names, vocabulary = create_kmer_feature_matrix(
                batch_results, 
                min_kmer_frequency=1
            )
            print(f"Feature matrix shape: {feature_matrix.shape}")
    else:
        print(f"Sample file not found at {sample_file}")
        print("Please ensure the sample.fastq file exists in the data directory.")