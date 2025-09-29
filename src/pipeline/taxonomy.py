"""
Taxonomy Classifier for Deep-Sea eDNA Pipeline
Performs sequence classification using various methods (BLAST, k-mer, etc.)
"""

import os
from pathlib import Path
import pandas as pd
import numpy as np
from Bio import SeqIO
from Bio.Blast.Applications import NcbiblastnCommandline
from Bio.Blast import NCBIXML
import subprocess
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from .reference_db import ReferenceDB

class TaxonomyClassifier:
    def __init__(self, method="blast", db_name=None, confidence_threshold=0.8):
        self.method = method.lower()
        self.db_name = db_name
        self.confidence_threshold = confidence_threshold
        self.logger = logging.getLogger("TaxonomyClassifier")
        
        # Initialize reference database
        self.ref_db = ReferenceDB()
        
        # Validate database
        if not self.ref_db.is_database_available(db_name):
            raise ValueError(f"Reference database '{db_name}' not available")
        
        # Set up paths
        self.db_path = self.ref_db.db_root / db_name / "processed"
        self.blast_db = self.db_path / "sequences"
        
        # Ensure BLAST database exists or create it
        self._setup_blast_db()
    
    def _setup_blast_db(self):
        """Set up BLAST database if not exists"""
        if not (self.blast_db.parent / "sequences.nin").exists():
            self.logger.info("Creating BLAST database...")
            cmd = [
                "makeblastdb",
                "-in", str(self.db_path / "sequences.fasta"),
                "-dbtype", "nucl",
                "-out", str(self.blast_db),
                "-parse_seqids"
            ]
            subprocess.run(cmd, check=True)
    
    def classify_sequences(self, input_file, output_dir, progress_callback=None):
        """
        Classify sequences from input file
        Args:
            input_file: Path to input FASTA/FASTQ file
            output_dir: Directory to store results
            progress_callback: Function to report progress (0-100)
        Returns:
            Path to results file
        """
        try:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if self.method == "blast":
                results = self._classify_blast(input_file, output_dir, progress_callback)
            else:
                raise ValueError(f"Unsupported classification method: {self.method}")
            
            # Process and save results
            results_file = self._process_results(results, output_dir)
            
            return results_file
        
        except Exception as e:
            self.logger.error(f"Error in sequence classification: {str(e)}")
            raise
    
    def _classify_blast(self, input_file, output_dir, progress_callback):
        """Classify sequences using BLAST"""
        blast_out = output_dir / "blast_results.xml"
        
        # Count sequences for progress tracking
        sequence_count = sum(1 for _ in SeqIO.parse(input_file, "fastq" if str(input_file).endswith(('.fastq', '.fq')) else "fasta"))
        
        # Run BLAST
        blastn_cline = NcbiblastnCommandline(
            query=input_file,
            db=str(self.blast_db),
            out=blast_out,
            outfmt=5,  # XML format
            num_threads=os.cpu_count(),
            evalue=1e-10,
            max_target_seqs=5
        )
        
        self.logger.info("Starting BLAST search...")
        blastn_cline()
        
        # Parse results
        results = []
        processed = 0
        
        with open(blast_out) as result_handle:
            blast_records = NCBIXML.parse(result_handle)
            
            for record in blast_records:
                processed += 1
                if progress_callback and processed % 100 == 0:
                    progress = (processed / sequence_count) * 100
                    progress_callback(min(progress, 100))
                
                hit_results = self._process_blast_record(record)
                results.append(hit_results)
        
        return results
    
    def _process_blast_record(self, record):
        """Process individual BLAST record"""
        result = {
            'query_id': record.query,
            'hits': []
        }
        
        for alignment in record.alignments:
            for hsp in alignment.hsps:
                identity = (hsp.identities / hsp.align_length) * 100
                if identity >= (self.confidence_threshold * 100):
                    result['hits'].append({
                        'subject_id': alignment.hit_id,
                        'identity': identity,
                        'alignment_length': hsp.align_length,
                        'e_value': hsp.expect,
                        'bit_score': hsp.bits
                    })
        
        return result
    
    def _process_results(self, blast_results, output_dir):
        """Process and save classification results"""
        # Load taxonomy reference
        taxonomy_df = pd.read_csv(self.db_path / "taxonomy.csv")
        taxonomy_dict = taxonomy_df.set_index('sequence_id').to_dict('index')
        
        # Process each result
        processed_results = []
        for result in blast_results:
            query_id = result['query_id']
            
            if result['hits']:
                # Get best hit
                best_hit = max(result['hits'], key=lambda x: x['bit_score'])
                subject_id = best_hit['subject_id']
                
                # Get taxonomy
                taxonomy = taxonomy_dict.get(subject_id, {})
                
                processed_results.append({
                    'sequence_id': query_id,
                    'confidence': best_hit['identity'] / 100,
                    'e_value': best_hit['e_value'],
                    'reference_id': subject_id,
                    **taxonomy
                })
            else:
                # No hits meeting threshold
                processed_results.append({
                    'sequence_id': query_id,
                    'confidence': 0,
                    'e_value': None,
                    'reference_id': None,
                    'kingdom': 'Unclassified',
                    'phylum': 'Unclassified',
                    'class': 'Unclassified',
                    'order': 'Unclassified',
                    'family': 'Unclassified',
                    'genus': 'Unclassified',
                    'species': 'Unclassified'
                })
        
        # Save results
        results_df = pd.DataFrame(processed_results)
        results_file = output_dir / "taxonomy_classifications.csv"
        results_df.to_csv(results_file, index=False)
        
        # Generate summary statistics
        self._generate_summary(results_df, output_dir)
        
        return results_file
    
    def _generate_summary(self, results_df, output_dir):
        """Generate summary statistics of classifications"""
        summary = {
            'total_sequences': len(results_df),
            'classified_sequences': len(results_df[results_df['confidence'] > 0]),
            'confidence_stats': {
                'mean': results_df['confidence'].mean(),
                'median': results_df['confidence'].median(),
                'std': results_df['confidence'].std()
            },
            'taxonomy_counts': {}
        }
        
        # Count taxonomic assignments at each level
        taxonomy_levels = ['kingdom', 'phylum', 'class', 'order', 'family', 'genus', 'species']
        for level in taxonomy_levels:
            counts = results_df[level].value_counts().to_dict()
            summary['taxonomy_counts'][level] = counts
        
        # Save summary
        with open(output_dir / "classification_summary.json", 'w') as f:
            json.dump(summary, f, indent=4)

# Example usage
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize classifier
    classifier = TaxonomyClassifier(
        method="blast",
        db_name="SILVA_138.1_SSURef",
        confidence_threshold=0.8
    )
    
    # Example progress callback
    def progress_update(progress):
        print(f"Classification progress: {progress:.1f}%")
    
    # Classify sequences
    results_file = classifier.classify_sequences(
        "test_data/filtered_sequences.fastq",
        "test_data/taxonomy_results",
        progress_update
    )
    
    print(f"Results saved to: {results_file}")