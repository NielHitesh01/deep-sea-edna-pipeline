#!/usr/bin/env python3
"""
NCBI BLAST Database Downloader for Deep-Sea eDNA Pipeline

This module downloads and processes real NCBI BLAST databases to replace
dummy data with authentic marine genomic sequences for training.

Key Databases:
- 16S ribosomal RNA: Bacterial/archaeal marker gene (65MB)  
- env_nt: Environmental nucleotide sequences (291MB)
- LSU/SSU rRNA: Eukaryotic and prokaryotic ribosomal RNA (57MB each)

Author: Deep-Sea eDNA Pipeline Team
Date: September 2025
"""

import os
import sys
import hashlib
import tarfile
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import logging
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

@dataclass
class NCBIDatabase:
    """Configuration for an NCBI BLAST database."""
    name: str
    filename: str
    expected_md5: str
    description: str
    priority: int  # 1=highest priority for marine eDNA
    size_mb: int

# Marine-focused NCBI databases prioritized for deep-sea eDNA analysis
MARINE_DATABASES: Dict[str, NCBIDatabase] = {
    "16s_rrna": NCBIDatabase(
        name="16S Ribosomal RNA",
        filename="16S_ribosomal_RNA.tar.gz",
        expected_md5="",  # Will be fetched dynamically
        description="Bacterial and archaeal 16S rRNA sequences - key marine marker gene",
        priority=1,
        size_mb=65
    ),
    "env_nt": NCBIDatabase(
        name="Environmental Nucleotides",
        filename="env_nt.tar.gz", 
        expected_md5="",
        description="Environmental nucleotide sequences including marine samples",
        priority=2,
        size_mb=291
    ),
    "ssu_euk": NCBIDatabase(
        name="SSU Eukaryote rRNA",
        filename="SSU_eukaryote_rRNA.tar.gz",
        expected_md5="",
        description="Small subunit ribosomal RNA from eukaryotes",
        priority=3,
        size_mb=57
    ),
    "lsu_euk": NCBIDatabase(
        name="LSU Eukaryote rRNA",
        filename="LSU_eukaryote_rRNA.tar.gz",
        expected_md5="",
        description="Large subunit ribosomal RNA from eukaryotes", 
        priority=4,
        size_mb=57
    ),
    "lsu_prok": NCBIDatabase(
        name="LSU Prokaryote rRNA",
        filename="LSU_prokaryote_rRNA.tar.gz",
        expected_md5="",
        description="Large subunit ribosomal RNA from prokaryotes",
        priority=5,
        size_mb=57
    ),
    "mito": NCBIDatabase(
        name="Mitochondrial Sequences", 
        filename="mito.tar.gz",
        expected_md5="",
        description="Mitochondrial sequences - excellent for marine metabarcoding",
        priority=6,
        size_mb=190
    )
}

class NCBIDataDownloader:
    """Download and process NCBI BLAST databases for marine eDNA analysis."""
    
    def __init__(self, download_dir: str = "data/ncbi_databases"):
        self.base_url = "https://ftp.ncbi.nlm.nih.gov/blast/db/"
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        log_file = self.download_dir / "ncbi_download.log"
        handler = logging.FileHandler(log_file)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        ))
        logger.addHandler(handler)
        
    def get_md5_hash(self, filename: str) -> Optional[str]:
        """Fetch MD5 hash from NCBI for verification."""
        md5_url = f"{self.base_url}{filename}.md5"
        try:
            with urllib.request.urlopen(md5_url) as response:
                md5_content = response.read().decode('utf-8').strip()
                # Format: "hash  filename"
                return md5_content.split()[0]
        except Exception as e:
            logger.warning(f"Could not fetch MD5 for {filename}: {e}")
            return None
    
    def verify_file_integrity(self, filepath: Path, expected_md5: Optional[str]) -> bool:
        """Verify downloaded file integrity using MD5 hash."""
        if not expected_md5:
            logger.warning(f"No MD5 hash available for {filepath.name}")
            return True
            
        logger.info(f"Verifying integrity of {filepath.name}...")
        
        hasher = hashlib.md5()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
                
        calculated_md5 = hasher.hexdigest()
        
        if calculated_md5 == expected_md5:
            logger.info(f"✅ {filepath.name} integrity verified")
            return True
        else:
            logger.error(f"❌ {filepath.name} integrity check failed!")
            logger.error(f"Expected: {expected_md5}")
            logger.error(f"Got: {calculated_md5}")
            return False
    
    def download_with_progress(self, url: str, filepath: Path, expected_size: int) -> bool:
        """Download file with progress reporting."""
        try:
            logger.info(f"🚀 Downloading {filepath.name} ({expected_size}MB)...")
            
            # Check if file already exists and is complete
            if filepath.exists():
                if filepath.stat().st_size > expected_size * 1024 * 1024 * 0.9:  # 90% of expected size
                    logger.info(f"✅ {filepath.name} already exists and appears complete")
                    return True
                else:
                    logger.info(f"🔄 Resuming download of {filepath.name}")
            
            # Download with progress
            def progress_hook(block_num, block_size, total_size):
                if total_size > 0:
                    percent = (block_num * block_size) / total_size * 100
                    if block_num % 100 == 0:  # Report every 100 blocks
                        logger.info(f"📥 {filepath.name}: {percent:.1f}% complete")
            
            urllib.request.urlretrieve(url, filepath, reporthook=progress_hook)
            
            actual_size_mb = filepath.stat().st_size / (1024 * 1024)
            logger.info(f"✅ Downloaded {filepath.name} ({actual_size_mb:.1f}MB)")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to download {filepath.name}: {e}")
            if filepath.exists():
                filepath.unlink()  # Remove partial download
            return False
    
    def extract_database(self, tar_path: Path) -> bool:
        """Extract BLAST database from tar.gz file."""
        extract_dir = tar_path.parent / tar_path.stem.replace('.tar', '')
        extract_dir.mkdir(exist_ok=True)
        
        try:
            logger.info(f"📦 Extracting {tar_path.name}...")
            
            with tarfile.open(tar_path, 'r:gz') as tar:
                # Extract all files
                tar.extractall(path=extract_dir)
                
                # List extracted files
                extracted_files = list(extract_dir.iterdir())
                logger.info(f"✅ Extracted {len(extracted_files)} files to {extract_dir.name}")
                
                for file in extracted_files[:5]:  # Show first 5 files
                    file_size = file.stat().st_size / (1024 * 1024)
                    logger.info(f"   - {file.name} ({file_size:.2f}MB)")
                
                if len(extracted_files) > 5:
                    logger.info(f"   ... and {len(extracted_files) - 5} more files")
                    
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to extract {tar_path.name}: {e}")
            return False
    
    def download_database(self, db_key: str, skip_existing: bool = True) -> bool:
        """Download a specific NCBI database."""
        if db_key not in MARINE_DATABASES:
            logger.error(f"Unknown database: {db_key}")
            return False
            
        db = MARINE_DATABASES[db_key]
        url = f"{self.base_url}{db.filename}"
        filepath = self.download_dir / db.filename
        
        # Skip if already exists and complete
        if skip_existing and filepath.exists():
            actual_size_mb = filepath.stat().st_size / (1024 * 1024)
            if actual_size_mb > db.size_mb * 0.9:  # 90% of expected size
                logger.info(f"✅ {db.name} already downloaded ({actual_size_mb:.1f}MB)")
                return True
        
        # Get MD5 hash for verification
        md5_hash = self.get_md5_hash(db.filename)
        
        # Download database
        success = self.download_with_progress(url, filepath, db.size_mb)
        if not success:
            return False
            
        # Verify integrity
        if not self.verify_file_integrity(filepath, md5_hash):
            filepath.unlink()  # Remove corrupted file
            return False
            
        # Extract database
        if not self.extract_database(filepath):
            return False
            
        logger.info(f"✅ Successfully downloaded and extracted {db.name}")
        return True
    
    def download_priority_databases(self, max_databases: int = 3) -> List[str]:
        """Download highest priority databases for marine eDNA."""
        # Sort databases by priority
        sorted_dbs = sorted(MARINE_DATABASES.items(), key=lambda x: x[1].priority)
        
        successful_downloads = []
        total_size_mb = 0
        
        logger.info(f"🌊 Starting download of top {max_databases} marine eDNA databases")
        
        for i, (db_key, db) in enumerate(sorted_dbs[:max_databases]):
            logger.info(f"\n📊 Database {i+1}/{max_databases}: {db.name}")
            logger.info(f"   Description: {db.description}")
            logger.info(f"   Size: {db.size_mb}MB")
            
            start_time = time.time()
            success = self.download_database(db_key)
            download_time = time.time() - start_time
            
            if success:
                successful_downloads.append(db_key)
                total_size_mb += db.size_mb
                logger.info(f"✅ {db.name} completed in {download_time:.1f}s")
            else:
                logger.error(f"❌ Failed to download {db.name}")
        
        # Summary
        logger.info(f"\n🎉 Download Summary:")
        logger.info(f"   Successfully downloaded: {len(successful_downloads)}/{max_databases} databases")
        logger.info(f"   Total data downloaded: {total_size_mb}MB")
        logger.info(f"   Databases ready: {', '.join(successful_downloads)}")
        
        return successful_downloads
    
    def get_database_info(self) -> Dict[str, Dict[str, Union[str, int]]]:
        """Get information about available databases."""
        info = {}
        for db_key, db in MARINE_DATABASES.items():
            filepath = self.download_dir / db.filename
            extract_dir = self.download_dir / db.filename.replace('.tar.gz', '')
            
            info[db_key] = {
                'name': db.name,
                'description': db.description,
                'size_mb': db.size_mb,
                'priority': db.priority,
                'downloaded': filepath.exists(),
                'extracted': extract_dir.exists(),
                'local_path': str(filepath) if filepath.exists() else None,
                'extract_path': str(extract_dir) if extract_dir.exists() else None
            }
        
        return info


def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Download NCBI databases for marine eDNA analysis")
    parser.add_argument("--download-dir", default="data/ncbi_databases", 
                       help="Directory to download databases to")
    parser.add_argument("--max-databases", type=int, default=3,
                       help="Maximum number of databases to download (by priority)")
    parser.add_argument("--database", 
                       help="Specific database to download (16s_rrna, env_nt, ssu_euk, etc.)")
    parser.add_argument("--info", action="store_true",
                       help="Show information about available databases")
    
    args = parser.parse_args()
    
    downloader = NCBIDataDownloader(args.download_dir)
    
    if args.info:
        info = downloader.get_database_info()
        print("\n🌊 Marine eDNA NCBI Databases:")
        print("="*60)
        
        for db_key, db_info in sorted(info.items(), key=lambda x: x[1]['priority']):
            status = "✅ Downloaded" if db_info['downloaded'] else "⏳ Not Downloaded"
            extracted = "📦 Extracted" if db_info['extracted'] else "📥 Not Extracted"
            
            print(f"\n{db_info['name']} ({db_key})")
            print(f"  Priority: {db_info['priority']} | Size: {db_info['size_mb']}MB")
            print(f"  Status: {status} | {extracted}")
            print(f"  Description: {db_info['description']}")
        
        return
    
    if args.database:
        # Download specific database
        success = downloader.download_database(args.database)
        if success:
            print(f"✅ Successfully downloaded {args.database}")
        else:
            print(f"❌ Failed to download {args.database}")
            sys.exit(1)
    else:
        # Download priority databases
        successful = downloader.download_priority_databases(args.max_databases)
        if successful:
            print(f"✅ Successfully downloaded {len(successful)} databases")
        else:
            print("❌ No databases were successfully downloaded")
            sys.exit(1)


if __name__ == "__main__":
    main()