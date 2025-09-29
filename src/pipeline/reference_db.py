"""
Reference Database Manager for Taxonomy Analysis
Handles downloading, updating, and managing reference databases
"""

import os
from pathlib import Path
import requests
import gzip
import shutil
import hashlib
import json
import logging
from datetime import datetime
import pandas as pd
from Bio import SeqIO
from concurrent.futures import ThreadPoolExecutor

class ReferenceDB:
    def __init__(self, db_root="data/reference_db"):
        self.db_root = Path(db_root)
        self.db_root.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.db_root / "metadata.json"
        self.logger = logging.getLogger("ReferenceDB")
        self._load_metadata()

    def _load_metadata(self):
        """Load or initialize database metadata"""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                self.metadata = json.load(f)
        else:
            self.metadata = {
                "databases": {},
                "last_update": None
            }
            self._save_metadata()

    def _save_metadata(self):
        """Save database metadata"""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=4)

    def download_database(self, db_name, url, expected_md5=None, progress_callback=None):
        """
        Download and process a reference database
        Args:
            db_name: Name of the database
            url: URL to download from
            expected_md5: Expected MD5 hash for verification
            progress_callback: Function to call with progress updates
        """
        try:
            self.logger.info(f"Starting download of {db_name}")
            
            # Create database directory
            db_dir = self.db_root / db_name
            db_dir.mkdir(exist_ok=True)
            
            # Download file
            download_path = db_dir / f"{db_name}_raw.gz"
            
            response = requests.get(url, stream=True)
            total_size = int(response.headers.get('content-length', 0))
            block_size = 8192
            downloaded = 0
            
            with open(download_path, 'wb') as f:
                for data in response.iter_content(block_size):
                    downloaded += len(data)
                    f.write(data)
                    if progress_callback and total_size:
                        progress = (downloaded / total_size) * 50  # 50% for download
                        progress_callback(progress)
            
            # Verify checksum if provided
            if expected_md5:
                calculated_md5 = self._calculate_md5(download_path)
                if calculated_md5 != expected_md5:
                    raise ValueError(f"MD5 checksum mismatch for {db_name}")
            
            # Process and index database
            self._process_database(db_name, download_path, progress_callback)
            
            # Update metadata
            self.metadata["databases"][db_name] = {
                "download_date": datetime.now().isoformat(),
                "url": url,
                "md5": expected_md5,
                "size": os.path.getsize(download_path),
                "processed_files": self._get_processed_files(db_dir)
            }
            self._save_metadata()
            
            self.logger.info(f"Successfully downloaded and processed {db_name}")
            return True
        
        except Exception as e:
            self.logger.error(f"Error downloading database {db_name}: {str(e)}")
            raise

    def _calculate_md5(self, file_path):
        """Calculate MD5 hash of a file"""
        md5_hash = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                md5_hash.update(chunk)
        return md5_hash.hexdigest()

    def _process_database(self, db_name, raw_file, progress_callback=None):
        """Process and index the downloaded database"""
        db_dir = self.db_root / db_name
        processed_dir = db_dir / "processed"
        processed_dir.mkdir(exist_ok=True)
        
        # Extract sequences and taxonomy
        sequences_file = processed_dir / "sequences.fasta"
        taxonomy_file = processed_dir / "taxonomy.csv"
        
        taxonomy_data = []
        sequence_count = 0
        
        with gzip.open(raw_file, 'rt') as f:
            for record in SeqIO.parse(f, 'fasta'):
                sequence_count += 1
                
                # Parse taxonomy from description
                taxonomy = self._parse_taxonomy(record.description)
                taxonomy_data.append({
                    'sequence_id': record.id,
                    **taxonomy
                })
                
                # Write sequence
                with open(sequences_file, 'a') as sf:
                    SeqIO.write(record, sf, 'fasta')
                
                if progress_callback and sequence_count % 1000 == 0:
                    progress = 50 + (sequence_count / 100000) * 50  # Second 50%
                    progress_callback(min(progress, 100))
        
        # Save taxonomy data
        pd.DataFrame(taxonomy_data).to_csv(taxonomy_file, index=False)
        
        # Create sequence index
        self._create_sequence_index(sequences_file)

    def _parse_taxonomy(self, description):
        """Parse taxonomy information from sequence description"""
        # This is a simplified example - adjust based on actual format
        try:
            parts = description.split(';')
            return {
                'kingdom': parts[0] if len(parts) > 0 else 'Unknown',
                'phylum': parts[1] if len(parts) > 1 else 'Unknown',
                'class': parts[2] if len(parts) > 2 else 'Unknown',
                'order': parts[3] if len(parts) > 3 else 'Unknown',
                'family': parts[4] if len(parts) > 4 else 'Unknown',
                'genus': parts[5] if len(parts) > 5 else 'Unknown',
                'species': parts[6] if len(parts) > 6 else 'Unknown'
            }
        except:
            return {
                'kingdom': 'Unknown',
                'phylum': 'Unknown',
                'class': 'Unknown',
                'order': 'Unknown',
                'family': 'Unknown',
                'genus': 'Unknown',
                'species': 'Unknown'
            }

    def _create_sequence_index(self, sequences_file):
        """Create an index for rapid sequence lookup"""
        index_file = sequences_file.parent / "sequence_index.json"
        index = {}
        
        with open(sequences_file) as f:
            position = 0
            for line in f:
                if line.startswith('>'):
                    seq_id = line[1:].split()[0]
                    index[seq_id] = position
                position = f.tell()
        
        with open(index_file, 'w') as f:
            json.dump(index, f)

    def _get_processed_files(self, db_dir):
        """Get list of processed database files"""
        return [
            str(f.relative_to(db_dir))
            for f in db_dir.rglob("*")
            if f.is_file()
        ]

    def get_database_info(self, db_name=None):
        """Get information about downloaded databases"""
        if db_name:
            return self.metadata["databases"].get(db_name)
        return self.metadata["databases"]

    def is_database_available(self, db_name):
        """Check if a database is downloaded and processed"""
        return db_name in self.metadata["databases"]

    def get_sequence_count(self, db_name):
        """Get the number of sequences in a database"""
        if not self.is_database_available(db_name):
            return 0
        
        taxonomy_file = self.db_root / db_name / "processed" / "taxonomy.csv"
        if not taxonomy_file.exists():
            return 0
        
        return len(pd.read_csv(taxonomy_file))

    def get_taxonomy_levels(self, db_name):
        """Get available taxonomy levels in a database"""
        if not self.is_database_available(db_name):
            return []
        
        taxonomy_file = self.db_root / db_name / "processed" / "taxonomy.csv"
        if not taxonomy_file.exists():
            return []
        
        df = pd.read_csv(taxonomy_file)
        return [col for col in df.columns if col != 'sequence_id']

# Example usage
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize database manager
    db_manager = ReferenceDB()
    
    # Example progress callback
    def progress_update(progress):
        print(f"Download progress: {progress:.1f}%")
    
    # Download example database
    db_manager.download_database(
        "SILVA_138.1_SSURef",
        "https://example.com/silva.fasta.gz",
        progress_callback=progress_update
    )
    
    # Print database info
    print(json.dumps(db_manager.get_database_info(), indent=2))