"""
Example script demonstrating the complete enhanced deep-sea eDNA pipeline
for real-world applications.

This script shows how to:
1. Process multiple FASTQ files from deep-sea samples
2. Use reference databases for taxonomic classification
3. Train CNN models for automated classification
4. Predict taxonomic classes for new samples
"""

import sys
import os
from typing import Dict, Any, List

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.training.real_world_pipeline import RealWorldTrainingPipeline

def main() -> None:
    print("🌊 DEEP-SEA eDNA ANALYSIS PIPELINE - REAL-WORLD EXAMPLE")
    print("="*70)
    
    # Configuration for real-world analysis
    config: Dict[str, Any] = {
        'kmer_length': 6,           # 6-mer features for balance of specificity and generalization
        'min_quality': 25,          # Higher quality threshold for real data
        'min_kmer_frequency': 10,   # Filter out rare k-mers (likely noise)
        'output_dir': 'deep_sea_analysis_results',
        'epochs': 100,              # More epochs for real training
        'batch_size': 64,           # Larger batch size if you have enough data
        'validation_split': 0.2     # 20% for validation
    }
    
    print(f"Configuration:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    # Initialize pipeline
    pipeline = RealWorldTrainingPipeline(config)
    
    print("\n" + "="*70)
    print("STEP 1: PREPARE YOUR DATA")
    print("="*70)
    
    print("""
    To use this pipeline with real data, you need:
    
    1. FASTQ FILES:
       - Place your deep-sea eDNA FASTQ files in a folder
       - Files should be quality-filtered and adapter-trimmed
       - Typical naming: sample_001.fastq, sample_002.fastq, etc.
    
    2. TAXONOMIC LABELS (for supervised learning):
       - CSV file with columns: sample_name, taxonomic_class
       - Example:
         sample_name,taxonomic_class
         sample_001,Gammaproteobacteria
         sample_002,Thaumarchaeota
         sample_003,Marine_Protist
    
    3. REFERENCE DATABASE (optional but recommended):
       - FASTA file with reference sequences
       - CSV file with taxonomic classifications for each sequence
       - Can download from NCBI, PR2, Silva, etc.
    """)
    
    # Example file paths (replace with your actual files)
    example_files: Dict[str, Any] = {
        'fastq_files': [
            'data/deep_sea_samples/station_1_sample_001.fastq',
            'data/deep_sea_samples/station_1_sample_002.fastq',
            'data/deep_sea_samples/station_2_sample_001.fastq',
            'data/deep_sea_samples/station_2_sample_002.fastq',
        ],
        'labels_file': 'data/taxonomic_labels.csv',
        'reference_fasta': 'data/reference_db/marine_references.fasta',
        'reference_taxonomy': 'data/reference_db/taxonomy.csv'
    }
    
    print("Example data structure:")
    print("  data/")
    print("  ├── deep_sea_samples/")
    print("  │   ├── station_1_sample_001.fastq")
    print("  │   ├── station_1_sample_002.fastq")
    print("  │   └── ...")
    print("  ├── taxonomic_labels.csv")
    print("  └── reference_db/")
    print("      ├── marine_references.fasta")
    print("      └── taxonomy.csv")
    
    print("\n" + "="*70)
    print("STEP 2: RUN THE COMPLETE PIPELINE")
    print("="*70)
    
    # Check if example files exist
    fastq_files: List[str] = example_files['fastq_files']  # type: ignore
    has_real_data = all(os.path.exists(f) for f in fastq_files)
    
    if has_real_data:
        print("Real data files found! Running complete pipeline...")
        
        # Run the complete pipeline
        results: Dict[str, Any] = pipeline.run_complete_pipeline(  # type: ignore
            fastq_files=fastq_files,
            labels_file=example_files['labels_file'],  # type: ignore
            reference_fasta=example_files['reference_fasta'],  # type: ignore
            reference_taxonomy=example_files['reference_taxonomy']  # type: ignore
        )
        
        print("✅ Pipeline completed successfully!")
        print(f"Results saved in: {config['output_dir']}")
        
        # Display results summary
        print("\n📊 RESULTS SUMMARY:")
        print(f"  Samples processed: {results.get('num_samples', 0)}")  # type: ignore
        print(f"  Features extracted: {results.get('num_features', 0)}")  # type: ignore
        print(f"  Classes identified: {results.get('num_classes', 0)}")  # type: ignore
        
        if 'class_names' in results:
            print("  Taxonomic classes:")
            for class_name in results['class_names']:
                print(f"    - {class_name}")
        
        # Demonstrate prediction on new samples
        print("\n" + "="*70)
        print("STEP 3: PREDICT NEW SAMPLES")
        print("="*70)
        
        new_sample_files = [
            'data/new_samples/unknown_001.fastq',
            'data/new_samples/unknown_002.fastq'
        ]
        
        if all(os.path.exists(f) for f in new_sample_files):
            print("Predicting taxonomic classes for new samples...")
            predictions: Dict[str, Dict[str, Any]] = pipeline.predict_new_samples(new_sample_files)  # type: ignore
            
            print("\n🔬 PREDICTIONS:")
            for sample_name, prediction in predictions.items():
                prediction_typed: Dict[str, Any] = prediction  # type: ignore
                print(f"  {sample_name}:")
                print(f"    Predicted class: {prediction_typed['predicted_class']}")
                print(f"    Confidence: {prediction_typed['confidence']:.4f}")
                print(f"    Top 3 probabilities:")
                all_probs: Dict[str, float] = prediction_typed['all_probabilities']  # type: ignore
                sorted_probs = sorted(
                    all_probs.items(),  # type: ignore
                    key=lambda x: x[1],  # type: ignore
                    reverse=True
                )[:3]
                for class_name, prob in sorted_probs:
                    print(f"      {class_name}: {prob:.4f}")
                print()
        else:
            print("No new sample files found for prediction demonstration.")
    
    else:
        print("Real data files not found. Running demonstration with sample data...")
        
        # Run with our sample data for demonstration
        sample_files = ['data/sample.fastq']
        
        if os.path.exists(sample_files[0]):
            # Create demonstration labels
            demo_labels = {
                'sample_name': ['sample'],
                'taxonomic_class': ['Marine_Bacteria']
            }
            
            import pandas as pd
            labels_df = pd.DataFrame(demo_labels)
            demo_labels_file = 'data/demo_labels.csv'
            labels_df.to_csv(demo_labels_file, index=False)
            
            print("Running demonstration with sample data...")
            
            # Process sample data
            features, labels, sample_names = pipeline.process_fastq_data(  # type: ignore
                sample_files,
                demo_labels_file
            )
            
            print(f"✅ Processed {len(sample_names)} samples")
            print(f"   Feature matrix shape: {features.shape}")
            print(f"   Available for training: {labels is not None}")
            
            print("\n📋 TO USE WITH YOUR REAL DATA:")
            print("1. Replace the example file paths with your actual data paths")
            print("2. Ensure your FASTQ files are quality-filtered")
            print("3. Prepare your taxonomic labels CSV file")
            print("4. Optionally prepare reference database files")
            print("5. Adjust the configuration parameters as needed")
            print("6. Run this script again!")
        
        else:
            print("❌ No sample data found. Please ensure data/sample.fastq exists.")
    
    print("\n" + "="*70)
    print("PIPELINE CAPABILITIES")
    print("="*70)
    
    capabilities = [
        "🧬 Multi-sample FASTQ processing with quality filtering",
        "🔍 K-mer feature extraction (configurable k-mer length)",
        "📚 Reference database integration (NCBI, PR2, Silva compatible)",
        "🤖 CNN-based taxonomic classification",
        "📊 Comprehensive model evaluation and visualization",
        "🎯 Automated prediction for new samples",
        "💾 Results export (models, features, predictions)",
        "🔧 Configurable parameters for different use cases"
    ]
    
    print("This pipeline provides:")
    for capability in capabilities:
        print(f"  {capability}")
    
    print(f"\n📁 All results saved in: {config['output_dir']}/")
    print("   ├── models/           # Trained CNN models")
    print("   ├── data/             # Processed features and k-mers")
    print("   ├── plots/            # Evaluation visualizations")
    print("   ├── pipeline_results.json")
    print("   └── classification_report.json")
    
    print("\n🌊 Happy deep-sea eDNA analysis! 🧬")

if __name__ == "__main__":
    main()