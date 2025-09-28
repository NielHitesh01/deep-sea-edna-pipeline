#!/usr/bin/env python3
"""
NCBI Real Data Integration Workflow

This script provides a complete workflow for downloading, processing, and training
models with real NCBI BLAST databases for the Deep-Sea eDNA Pipeline.

Usage:
    python run_ncbi_integration.py --setup-only  # Download and setup data only
    python run_ncbi_integration.py --train-only  # Train models with existing data  
    python run_ncbi_integration.py --full        # Complete workflow (default)

Author: Deep-Sea eDNA Pipeline Team
Date: September 2025
"""

import os
import sys
import argparse
from pathlib import Path
import logging
import time
from typing import Optional, List

# Add project root to path
sys.path.append(str(Path(__file__).parent))

try:
    from src.data_processing.ncbi_data_downloader import NCBIDataDownloader, MARINE_DATABASES
    from src.data_processing.blast_database_parser import BLASTDatabaseParser
    from src.training.ncbi_integrated_pipeline import NCBIIntegratedPipeline, NCBITrainingConfig
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please ensure you're running from the project root directory")
    sys.exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def setup_directories(base_dir: str = "data") -> dict:
    """Setup required directories for NCBI integration."""
    
    dirs = {
        'base': Path(base_dir),
        'ncbi': Path(base_dir) / "ncbi_databases",
        'results': Path("results") / "ncbi_integration", 
        'logs': Path("logs")
    }
    
    for name, path in dirs.items():
        path.mkdir(parents=True, exist_ok=True)
        logger.info(f"📁 {name.title()} directory: {path}")
    
    return dirs

def check_system_requirements() -> dict:
    """Check system requirements and available tools."""
    
    requirements = {
        'python_version': sys.version_info >= (3, 8),
        'disk_space_gb': 5.0,  # Minimum 5GB for NCBI databases
        'biopython': False,
        'sklearn': False,
        'tensorflow': False,
        'blast_tools': False
    }
    
    # Check Python packages
    try:
        import Bio
        requirements['biopython'] = True
    except ImportError:
        pass
    
    try:
        import sklearn
        requirements['sklearn'] = True
    except ImportError:
        pass
    
    try:
        import tensorflow
        requirements['tensorflow'] = True
    except ImportError:
        pass
    
    # Check BLAST tools
    try:
        import subprocess
        result = subprocess.run(['blastdbcmd', '-version'], 
                              capture_output=True, text=True, timeout=5)
        requirements['blast_tools'] = result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    # Check disk space (simplified check)
    try:
        import shutil
        total, used, free = shutil.disk_usage("/")
        free_gb = free / (1024**3)
        requirements['disk_space_gb'] = free_gb
    except:
        requirements['disk_space_gb'] = 10.0  # Assume sufficient
    
    return requirements

def display_system_status(requirements: dict) -> bool:
    """Display system requirements status."""
    
    print("\n🔍 System Requirements Check:")
    print("="*40)
    
    all_good = True
    
    # Python version
    status = "✅" if requirements['python_version'] else "❌"
    print(f"{status} Python 3.8+: {'.'.join(map(str, sys.version_info[:3]))}")
    if not requirements['python_version']:
        all_good = False
    
    # Disk space
    disk_gb = requirements['disk_space_gb']
    status = "✅" if disk_gb >= 5.0 else "⚠️"
    print(f"{status} Disk space: {disk_gb:.1f} GB available (need 5GB)")
    
    # Python packages
    packages = ['biopython', 'sklearn', 'tensorflow']
    for package in packages:
        status = "✅" if requirements[package] else "⚠️"
        print(f"{status} {package.title()}: {'Available' if requirements[package] else 'Not installed'}")
    
    # BLAST tools
    status = "✅" if requirements['blast_tools'] else "⚠️"
    print(f"{status} BLAST+ tools: {'Available' if requirements['blast_tools'] else 'Not available'}")
    
    if not requirements['blast_tools']:
        print("   ℹ️ BLAST+ tools not found. Alternative parsing methods will be used.")
        print("   ℹ️ For better performance, install BLAST+: https://blast.ncbi.nlm.nih.gov/Blast.cgi?PAGE_TYPE=BlastDocs&DOC_TYPE=Download")
    
    # Required packages check
    critical_packages = ['biopython', 'sklearn']
    missing_critical = [pkg for pkg in critical_packages if not requirements[pkg]]
    
    if missing_critical:
        print(f"\n❌ Critical packages missing: {', '.join(missing_critical)}")
        print("Install with: pip install " + " ".join(missing_critical))
        all_good = False
    
    return all_good

def display_database_info():
    """Display available NCBI databases information."""
    
    print("\n🌊 Available Marine NCBI Databases:")
    print("="*50)
    
    total_size = 0
    for db_key, db in sorted(MARINE_DATABASES.items(), key=lambda x: x[1].priority):
        priority_stars = "⭐" * min(db.priority, 3)
        print(f"{priority_stars} {db.name}")
        print(f"   Size: {db.size_mb}MB | Priority: {db.priority}")
        print(f"   Description: {db.description}")
        print()
        total_size += db.size_mb
    
    print(f"📊 Total size for all databases: {total_size}MB (~{total_size/1024:.1f}GB)")

def run_data_setup(config: NCBITrainingConfig, max_databases: int = 3) -> bool:
    """Run NCBI data download and setup."""
    
    print(f"\n📥 Setting up NCBI databases (max {max_databases})...")
    print("="*50)
    
    try:
        # Initialize downloader
        downloader = NCBIDataDownloader(config.ncbi_data_dir)
        
        # Download priority databases
        successful_downloads = downloader.download_priority_databases(max_databases)
        
        if not successful_downloads:
            print("❌ Failed to download any databases")
            return False
        
        print(f"✅ Downloaded {len(successful_downloads)} databases")
        
        # Parse databases
        print("\n📊 Parsing BLAST databases...")
        parser = BLASTDatabaseParser(config.ncbi_data_dir)
        dataset_files = parser.process_all_databases(config.max_sequences_per_db)
        
        if dataset_files:
            print("✅ Successfully parsed databases and created training datasets:")
            for split_name, file_path in dataset_files.items():
                print(f"   {split_name}: {file_path}")
            return True
        else:
            print("❌ Failed to parse databases")
            return False
    
    except Exception as e:
        print(f"❌ Data setup failed: {e}")
        return False

def run_model_training(config: NCBITrainingConfig) -> bool:
    """Run model training with NCBI data."""
    
    print(f"\n🧠 Training models with NCBI data...")
    print("="*40)
    
    try:
        # Initialize pipeline
        pipeline = NCBIIntegratedPipeline(config)
        
        # Train models
        results = pipeline.train_models_with_ncbi_data()
        
        if results:
            print("✅ Model training completed:")
            for result in results:
                print(f"   {result.model_type}: {result.test_accuracy:.4f} accuracy")
                print(f"      Training time: {result.training_time_seconds:.2f}s")
                print(f"      Data: {result.num_sequences_used} sequences, {result.num_classes} classes")
            
            # Generate comprehensive report
            pipeline.generate_comprehensive_report(results)
            return True
        else:
            print("❌ No models were successfully trained")
            return False
    
    except Exception as e:
        print(f"❌ Model training failed: {e}")
        return False

def run_full_workflow(args) -> bool:
    """Run the complete NCBI integration workflow."""
    
    print("🚀 Starting NCBI Integration Workflow")
    print("="*60)
    
    start_time = time.time()
    
    # Setup directories
    dirs = setup_directories()
    
    # Configuration
    config = NCBITrainingConfig(
        ncbi_data_dir=str(dirs['ncbi']),
        max_sequences_per_db=args.max_sequences,
        force_redownload=args.force_redownload,
        kmer_size=args.kmer_size
    )
    
    success = True
    
    # Step 1: Data setup (if not train-only)
    if not args.train_only:
        success = run_data_setup(config, args.max_databases)
        if not success:
            print("❌ Data setup failed, cannot continue")
            return False
    
    # Step 2: Model training (if not setup-only)
    if not args.setup_only:
        success = run_model_training(config)
    
    total_time = time.time() - start_time
    
    if success:
        print(f"\n🎉 Workflow completed successfully in {total_time:.2f} seconds!")
        print(f"📁 Results saved to: {dirs['results']}")
        
        if not args.setup_only:
            print(f"📋 Detailed report: {dirs['results']}/ncbi_integration_report.md")
    else:
        print(f"\n❌ Workflow failed after {total_time:.2f} seconds")
    
    return success

def main():
    """Main function with argument parsing."""
    
    parser = argparse.ArgumentParser(
        description="NCBI Real Data Integration for Deep-Sea eDNA Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_ncbi_integration.py                    # Full workflow
  python run_ncbi_integration.py --setup-only      # Download data only
  python run_ncbi_integration.py --train-only      # Train models only
  python run_ncbi_integration.py --max-databases 2 # Use only top 2 databases
        """
    )
    
    # Workflow options
    workflow_group = parser.add_mutually_exclusive_group()
    workflow_group.add_argument("--setup-only", action="store_true",
                               help="Download and setup data only (no training)")
    workflow_group.add_argument("--train-only", action="store_true",
                               help="Train models only (data must already exist)")
    workflow_group.add_argument("--full", action="store_true", default=True,
                               help="Run complete workflow (default)")
    
    # Data options
    parser.add_argument("--max-databases", type=int, default=3,
                       help="Maximum number of databases to download (default: 3)")
    parser.add_argument("--max-sequences", type=int, default=5000,
                       help="Maximum sequences per database (default: 5000)")
    parser.add_argument("--kmer-size", type=int, default=6,
                       help="K-mer size for feature extraction (default: 6)")
    
    # System options
    parser.add_argument("--force-redownload", action="store_true",
                       help="Force redownload of databases")
    parser.add_argument("--check-only", action="store_true",
                       help="Check system requirements only")
    parser.add_argument("--info", action="store_true",
                       help="Show database information only")
    
    args = parser.parse_args()
    
    # Check system requirements
    requirements = check_system_requirements()
    system_ok = display_system_status(requirements)
    
    if args.check_only:
        return 0 if system_ok else 1
    
    if args.info:
        display_database_info()
        return 0
    
    if not system_ok:
        print("\n❌ System requirements not met. Please install missing packages.")
        return 1
    
    # Display database information
    display_database_info()
    
    # Ask for confirmation for large downloads
    if not args.train_only:
        total_size = sum(db.size_mb for db in list(MARINE_DATABASES.values())[:args.max_databases])
        print(f"\n⚠️ This will download approximately {total_size}MB (~{total_size/1024:.1f}GB) of data.")
        
        if not args.force_redownload:
            try:
                confirm = input("Continue? [y/N]: ").strip().lower()
                if confirm not in ['y', 'yes']:
                    print("Operation cancelled by user.")
                    return 0
            except KeyboardInterrupt:
                print("\nOperation cancelled by user.")
                return 0
    
    # Run workflow
    success = run_full_workflow(args)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())