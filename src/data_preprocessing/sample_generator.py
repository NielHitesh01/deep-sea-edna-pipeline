"""
Sample FASTQ/FASTA Generator for Deep-Sea eDNA Pipeline Testing
Generates realistic deep-sea metagenomic sequences with quality scores
"""

import random
import gzip
from pathlib import Path
import numpy as np
from datetime import datetime

class DeepSeaSequenceGenerator:
    def __init__(self):
        # Common deep-sea organisms and their approximate frequencies
        self.taxa_weights = {
            'Bacteria': {
                'Proteobacteria': 0.35,
                'Bacteroidetes': 0.15,
                'Firmicutes': 0.10,
                'Actinobacteria': 0.05,
                'Cyanobacteria': 0.05
            },
            'Archaea': {
                'Thaumarchaeota': 0.08,
                'Euryarchaeota': 0.07
            },
            'Eukaryota': {
                'Stramenopiles': 0.05,
                'Alveolata': 0.05,
                'Opisthokonta': 0.05
            }
        }
        
        # Common sequence motifs found in marine organisms
        self.common_motifs = [
            "GCGATCGC",  # Common bacterial motif
            "TGGCCA",    # Common in marine bacteria
            "AATTGC",    # Common in archaea
            "CCTGAG",    # Common in eukaryotes
        ]
        
        # Quality score parameters
        self.quality_range = (33, 73)  # Phred+33 encoding (! to I)
        self.read_length = 250  # Standard Illumina read length
        
    def _generate_sequence(self, length):
        """Generate a random DNA sequence with realistic motifs"""
        bases = ['A', 'T', 'G', 'C']
        sequence = ''
        
        while len(sequence) < length:
            if random.random() < 0.3 and len(sequence) + 8 <= length:
                # Insert a common motif
                sequence += random.choice(self.common_motifs)
            else:
                # Add random base with GC bias common in marine organisms
                weights = [0.25, 0.25, 0.275, 0.275]  # Slight GC bias
                sequence += random.choices(bases, weights=weights)[0]
                
        return sequence[:length]
    
    def _generate_quality_scores(self, length):
        """Generate realistic quality scores that degrade towards the end"""
        # Quality typically starts high and degrades
        base_quality = np.linspace(37, 33, length)  # Start at high quality
        noise = np.random.normal(0, 2, length)  # Add some noise
        qualities = base_quality + noise
        
        # Ensure qualities stay within bounds
        qualities = np.clip(qualities, self.quality_range[0], self.quality_range[1])
        return ''.join([chr(int(q)) for q in qualities])
    
    def _get_random_taxon(self):
        """Get a random taxon based on weights"""
        domain = random.choices(list(self.taxa_weights.keys()))[0]
        taxa = self.taxa_weights[domain]
        species = random.choices(list(taxa.keys()), weights=list(taxa.values()))[0]
        return f"{domain};{species}"
    
    def generate_fastq(self, output_path, num_reads=10000, compressed=True):
        """Generate a FASTQ file with the specified number of reads"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if compressed:
            output_path = str(output_path) if output_path.endswith('.gz') else f"{output_path}.gz"
            opener = gzip.open
            mode = 'wt'
        else:
            output_path = str(output_path) if output_path.endswith('.fastq') else f"{output_path}.fastq"
            opener = open
            mode = 'w'
            
        with opener(output_path, mode) as f:
            for i in range(num_reads):
                taxon = self._get_random_taxon()
                seq = self._generate_sequence(self.read_length)
                qual = self._generate_quality_scores(self.read_length)
                
                # Write FASTQ format
                f.write(f"@SEQ_{i}_DEEP_{timestamp}_{taxon}\n")
                f.write(f"{seq}\n")
                f.write("+\n")
                f.write(f"{qual}\n")
                
        return output_path
    
    def generate_fasta(self, output_path, num_sequences=1000, compressed=True):
        """Generate a FASTA file with the specified number of sequences"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if compressed:
            output_path = str(output_path) if output_path.endswith('.gz') else f"{output_path}.gz"
            opener = gzip.open
            mode = 'wt'
        else:
            output_path = str(output_path) if output_path.endswith('.fasta') else f"{output_path}.fasta"
            opener = open
            mode = 'w'
            
        with opener(output_path, mode) as f:
            for i in range(num_sequences):
                taxon = self._get_random_taxon()
                seq = self._generate_sequence(self.read_length)
                
                # Write FASTA format
                f.write(f">SEQ_{i}_DEEP_{timestamp}_{taxon}\n")
                f.write(f"{seq}\n")
                
        return output_path

def generate_test_files(output_dir, num_fastq=10000, num_fasta=1000):
    """Generate test files for pipeline testing"""
    generator = DeepSeaSequenceGenerator()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate test files
    fastq_path = output_dir / "test_sample.fastq.gz"
    fasta_path = output_dir / "test_reference.fasta.gz"
    
    print(f"Generating FASTQ file with {num_fastq} reads...")
    generator.generate_fastq(fastq_path, num_reads=num_fastq)
    print(f"FASTQ file generated: {fastq_path}")
    
    print(f"Generating FASTA file with {num_fasta} sequences...")
    generator.generate_fasta(fasta_path, num_sequences=num_fasta)
    print(f"FASTA file generated: {fasta_path}")
    
    return fastq_path, fasta_path

if __name__ == "__main__":
    # Generate test files in the test_data directory
    output_dir = Path(__file__).parent.parent.parent / "test_data"
    fastq_path, fasta_path = generate_test_files(output_dir)
    print("\nTest files generated successfully!")
    print(f"FASTQ file: {fastq_path}")
    print(f"FASTA file: {fasta_path}")