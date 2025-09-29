#!/usr/bin/env python3

"""
Deep Sea eDNA Pipeline - Command Line Interface
This CLI provides an interactive interface to run various components of the pipeline.
"""

import os
import sys
import argparse
from typing import Dict, Any, List
import rich
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.training.real_world_pipeline import RealWorldTrainingPipeline

console = Console()

def print_header() -> None:
    """Print the application header."""
    console.print(Panel.fit(
        "[bold blue]Deep Sea eDNA Pipeline[/bold blue]\n"
        "[cyan]A comprehensive toolkit for marine eDNA analysis[/cyan]",
        border_style="blue"
    ))

def get_config() -> Dict[str, Any]:
    """Get pipeline configuration from user input."""
    console.print("\n[yellow]Pipeline Configuration[/yellow]")
    
    config = {
        'kmer_length': int(Prompt.ask("K-mer length", default="6")),
        'min_quality': int(Prompt.ask("Minimum quality score", default="25")),
        'min_kmer_frequency': int(Prompt.ask("Minimum k-mer frequency", default="10")),
        'output_dir': Prompt.ask("Output directory", default="deep_sea_analysis_results"),
        'epochs': int(Prompt.ask("Training epochs", default="100")),
        'batch_size': int(Prompt.ask("Batch size", default="64")),
        'validation_split': float(Prompt.ask("Validation split", default="0.2"))
    }
    
    return config

def get_file_paths() -> Dict[str, Any]:
    """Get input file paths from user."""
    console.print("\n[yellow]Input Files[/yellow]")
    
    paths = {
        'fastq_dir': Prompt.ask("FASTQ files directory", default="data/deep_sea_samples"),
        'labels_file': Prompt.ask("Taxonomic labels CSV file", default="data/taxonomic_labels.csv"),
        'reference_fasta': Prompt.ask("Reference FASTA file (optional)", default="data/reference_db/marine_references.fasta"),
        'reference_taxonomy': Prompt.ask("Reference taxonomy file (optional)", default="data/reference_db/taxonomy.csv")
    }
    
    return paths

def run_pipeline(config: Dict[str, Any], file_paths: Dict[str, Any]) -> None:
    """Run the complete pipeline with progress indicators."""
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            transient=True,
        ) as progress:
            # Initialize pipeline
            progress.add_task("Initializing pipeline...", total=None)
            pipeline = RealWorldTrainingPipeline(config)
            
            # Process FASTQ files
            progress.add_task("Processing FASTQ files...", total=None)
            pipeline.process_files(file_paths['fastq_dir'])
            
            # Train model
            if Confirm.ask("Would you like to train the model?"):
                progress.add_task("Training model...", total=None)
                pipeline.train_model()
                
            # Generate reports
            progress.add_task("Generating reports...", total=None)
            pipeline.generate_reports()
            
        console.print("\n[green]✓[/green] Pipeline completed successfully!")
        
        # Display results summary
        results_table = Table(title="Results Summary")
        results_table.add_column("Component", style="cyan")
        results_table.add_column("Location", style="green")
        
        results_table.add_row("Processed Data", f"{config['output_dir']}/data/")
        results_table.add_row("Trained Models", f"{config['output_dir']}/models/")
        results_table.add_row("Analysis Reports", f"{config['output_dir']}/reports/")
        results_table.add_row("Visualizations", f"{config['output_dir']}/plots/")
        
        console.print(results_table)
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}")
        sys.exit(1)

def main() -> None:
    """Main CLI entry point."""
    print_header()
    
    while True:
        console.print("\n[bold cyan]Available Actions:[/bold cyan]")
        console.print("1. Run complete pipeline")
        console.print("2. Process FASTQ files only")
        console.print("3. Train model only")
        console.print("4. Generate reports")
        console.print("5. Exit")
        
        choice = Prompt.ask("\nSelect an action", choices=["1", "2", "3", "4", "5"])
        
        if choice == "5":
            console.print("\n[yellow]Goodbye![/yellow]")
            break
            
        config = get_config()
        file_paths = get_file_paths()
        
        if choice == "1":
            run_pipeline(config, file_paths)
        elif choice == "2":
            pipeline = RealWorldTrainingPipeline(config)
            pipeline.process_files(file_paths['fastq_dir'])
        elif choice == "3":
            pipeline = RealWorldTrainingPipeline(config)
            pipeline.train_model()
        elif choice == "4":
            pipeline = RealWorldTrainingPipeline(config)
            pipeline.generate_reports()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user.[/yellow]")
        sys.exit(0)