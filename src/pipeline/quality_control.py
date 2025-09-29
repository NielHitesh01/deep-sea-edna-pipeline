"""
Quality Control Processing Module for Deep-Sea eDNA Pipeline
"""

import os
from pathlib import Path
import gzip
from Bio import SeqIO
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
import numpy as np
from collections import defaultdict
import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

class QualityControl:
    def __init__(self, min_quality=20, min_length=100, window_size=4):
        self.min_quality = min_quality
        self.min_length = min_length
        self.window_size = window_size
        self.quality_stats = defaultdict(list)
        self.sequence_stats = {
            "total_sequences": 0,
            "passed_sequences": 0,
            "failed_quality": 0,
            "failed_length": 0,
            "quality_scores": [],
            "length_distribution": [],
            "gc_content": [],
            "position_qualities": defaultdict(list)
        }
    
    def process_file(self, input_path, output_path, progress_callback=None):
        """
        Process FASTQ file with quality control
        Args:
            input_path: Path to input FASTQ file
            output_path: Path to output filtered FASTQ file
            progress_callback: Function to call with progress updates (0-100)
        """
        try:
            # Determine if input is gzipped
            input_is_gz = str(input_path).endswith('.gz')
            output_is_gz = str(output_path).endswith('.gz')
            
            # Count sequences for progress tracking
            total_sequences = self._count_sequences(input_path)
            processed_sequences = 0
            
            # Open input and output files
            in_handle = gzip.open(input_path, 'rt') if input_is_gz else open(input_path, 'r')
            out_handle = gzip.open(output_path, 'wt') if output_is_gz else open(output_path, 'w')
            
            # Process sequences
            for record in SeqIO.parse(in_handle, 'fastq'):
                processed_sequences += 1
                
                # Update progress every 1000 sequences
                if processed_sequences % 1000 == 0 and progress_callback:
                    progress = (processed_sequences / total_sequences) * 100
                    progress_callback(progress)
                
                # Perform quality checks
                if self._check_sequence(record):
                    SeqIO.write(record, out_handle, 'fastq')
                    self.sequence_stats["passed_sequences"] += 1
                
                # Update statistics
                self._update_stats(record)
                self.sequence_stats["total_sequences"] += 1
            
            # Close files
            in_handle.close()
            out_handle.close()
            
            # Calculate final statistics
            self._finalize_stats()
            
            # Final progress update
            if progress_callback:
                progress_callback(100)
            
            return True
        
        except Exception as e:
            logging.error(f"Error processing file: {str(e)}")
            raise
    
    def _count_sequences(self, file_path):
        """Count total sequences in FASTQ file"""
        count = 0
        opener = gzip.open if str(file_path).endswith('.gz') else open
        with opener(file_path, 'rt') as handle:
            for _ in SeqIO.parse(handle, 'fastq'):
                count += 1
        return count
    
    def _check_sequence(self, record):
        """Check if sequence passes quality filters"""
        # Check sequence length
        if len(record.seq) < self.min_length:
            self.sequence_stats["failed_length"] += 1
            return False
        
        # Check quality scores
        qualities = record.letter_annotations["phred_quality"]
        
        # Calculate average quality in sliding windows
        for i in range(0, len(qualities) - self.window_size + 1):
            window_qual = np.mean(qualities[i:i + self.window_size])
            if window_qual < self.min_quality:
                self.sequence_stats["failed_quality"] += 1
                return False
        
        return True
    
    def _update_stats(self, record):
        """Update quality statistics for a sequence"""
        # Sequence length
        self.sequence_stats["length_distribution"].append(len(record.seq))
        
        # GC content
        gc_count = record.seq.count('G') + record.seq.count('C')
        gc_percent = (gc_count / len(record.seq)) * 100
        self.sequence_stats["gc_content"].append(gc_percent)
        
        # Quality scores by position
        qualities = record.letter_annotations["phred_quality"]
        for pos, qual in enumerate(qualities):
            self.sequence_stats["position_qualities"][pos].append(qual)
        
        # Overall quality scores
        self.sequence_stats["quality_scores"].extend(qualities)
    
    def _finalize_stats(self):
        """Calculate final statistics"""
        # Convert position qualities to averages
        position_qualities = {}
        for pos, quals in self.sequence_stats["position_qualities"].items():
            position_qualities[pos] = {
                "mean": np.mean(quals),
                "std": np.std(quals),
                "median": np.median(quals)
            }
        self.sequence_stats["position_qualities"] = position_qualities
        
        # Calculate summary statistics
        self.sequence_stats.update({
            "mean_length": np.mean(self.sequence_stats["length_distribution"]),
            "median_length": np.median(self.sequence_stats["length_distribution"]),
            "mean_quality": np.mean(self.sequence_stats["quality_scores"]),
            "median_quality": np.median(self.sequence_stats["quality_scores"]),
            "mean_gc": np.mean(self.sequence_stats["gc_content"]),
            "pass_rate": (self.sequence_stats["passed_sequences"] / 
                         self.sequence_stats["total_sequences"] * 100)
        })
    
    def get_stats(self):
        """Get quality control statistics"""
        return self.sequence_stats
    
    def save_stats(self, output_path):
        """Save quality control statistics to JSON file"""
        with open(output_path, 'w') as f:
            json.dump(self.sequence_stats, f, indent=4)

class BatchProcessor:
    def __init__(self, input_dir, output_dir, qc_params=None):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.qc_params = qc_params or {}
    
    def process_batch(self, max_workers=4, progress_callback=None):
        """
        Process multiple FASTQ files in parallel
        """
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            
            # Submit jobs for each FASTQ file
            for input_file in self.input_dir.glob("*.fastq*"):
                output_file = self.output_dir / f"filtered_{input_file.name}"
                qc = QualityControl(**self.qc_params)
                
                future = executor.submit(
                    qc.process_file,
                    input_file,
                    output_file,
                    progress_callback
                )
                futures.append((future, input_file, output_file))
            
            # Process results as they complete
            for future, input_file, output_file in futures:
                try:
                    success = future.result()
                    results.append({
                        "input_file": str(input_file),
                        "output_file": str(output_file),
                        "success": success
                    })
                except Exception as e:
                    results.append({
                        "input_file": str(input_file),
                        "output_file": str(output_file),
                        "success": False,
                        "error": str(e)
                    })
        
        return results

# Example usage
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Process single file
    qc = QualityControl(min_quality=20, min_length=100)
    input_file = "test_data/sample.fastq"
    output_file = "test_data/filtered_sample.fastq"
    
    def progress_update(progress):
        logging.info(f"Processing progress: {progress:.1f}%")
    
    qc.process_file(input_file, output_file, progress_update)
    qc.save_stats("test_data/qc_stats.json")
    
    # Process batch of files
    batch_processor = BatchProcessor(
        "test_data/raw",
        "test_data/filtered",
        qc_params={"min_quality": 20, "min_length": 100}
    )
    results = batch_processor.process_batch(progress_callback=progress_update)
    
    for result in results:
        logging.info(f"Processed {result['input_file']}: {'Success' if result['success'] else 'Failed'}")