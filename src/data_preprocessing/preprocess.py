from typing import Optional, Counter
from Bio import SeqIO  # type: ignore

def process_fastq_file(filepath: str, k: int = 6, min_quality: int = 20) -> Optional[Counter[str]]:
    """
    Parses a single FASTQ file, filters sequences, and extracts k-mer features.
    
    Args:
        filepath (str): The path to the input FASTQ file.
        k (int): The length of the k-mers to extract.
        min_quality (int): The minimum PHRED quality score for a base to be considered valid.
                           Sequences with bases below this threshold will be filtered out.
                           
    Returns:
        dict: A dictionary where keys are k-mers and values are their counts.
    """
    all_kmers: Counter[str] = Counter()
    total_reads = 0
    passed_filter_reads = 0

    try:
        # Use SeqIO to efficiently parse the FASTQ file
        for record in SeqIO.parse(filepath, "fastq"):  # type: ignore
            total_reads += 1
            
            # Simple quality filtering: Check if all bases meet the minimum quality
            # Bio library types are not well-supported by static analysis
            is_high_quality = all(  # type: ignore
                score >= min_quality for score in record.letter_annotations["phred_quality"]  # type: ignore
            )
            
            if is_high_quality:
                passed_filter_reads += 1
                sequence = str(record.seq).upper()  # type: ignore
                
                # Extract k-mers from the sequence using a sliding window
                for i in range(len(sequence) - k + 1):
                    kmer = sequence[i:i+k]
                    all_kmers[kmer] += 1
                    
    except FileNotFoundError:
        print(f"Error: The file at {filepath} was not found.")
        return None

    print(f"Processed {total_reads} reads. {passed_filter_reads} passed quality filter.")
    return all_kmers

# --- Example Usage (for testing) ---
if __name__ == "__main__":
    # This is a placeholder for your actual data file path.
    # Replace 'path/to/your/sample.fastq' with the real path.
    # For a real project, you would process many files in a loop.
    
    # Let's simulate a fastq file for demonstration purposes.
    # In a real scenario, you'd have your actual data files here.
    
    # You can create a dummy file for testing.
    # Create a dummy file named 'sample.fastq' in the data folder.
    # Make a new folder named `data` in your main project folder:
    # `C:\Project List\deep_sea_edna_pipeline\data`
    # Paste some example FASTQ content into `data/sample.fastq`.
    
    # Example FASTQ content:
    # @SEQ_ID_1
    # GATCGATCGATC
    # +
    # ABCDEFGHIJKLMNOP
    # @SEQ_ID_2
    # GGGGGGGGGGGGGGGG
    # +
    # @@@@@@@@@@@@@@@@
    
    # For now, let's just use a simplified sequence directly in the script.
    # Later, you will replace this with a function that processes actual files.

    # Simulating a raw DNA sequence
    sample_dna_sequence = "GATCGATCGATCGATCGATC"
    k_size = 6
    
    print(f"Processing a sample sequence: {sample_dna_sequence}")
    print(f"Extracting {k_size}-mers...")

    kmer_counts: Counter[str] = Counter()
    for i in range(len(sample_dna_sequence) - k_size + 1):
        kmer = sample_dna_sequence[i:i+k_size]
        kmer_counts[kmer] += 1

    print("\nExtracted k-mer counts:")
    for kmer, count in kmer_counts.items():
        print(f"  {kmer}: {count}")
