"""
Real-World Training Pipeline for Deep-Sea eDNA Analysis

This module integrates all components for processing real FASTQ files with 
reference databases and training CNN models for taxonomic classification.
"""

import os
import sys
import numpy as np
import pandas as pd  # type: ignore
import json
from typing import List, Dict, Optional, Tuple, Any
import logging
from sklearn.model_selection import train_test_split  # type: ignore
from sklearn.preprocessing import LabelEncoder  # type: ignore
from sklearn.metrics import classification_report, confusion_matrix  # type: ignore
import tensorflow as tf  # type: ignore
import matplotlib.pyplot as plt  # type: ignore
import seaborn as sns  # type: ignore


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle numpy types."""
    def default(self, o: Any) -> Any:
        if isinstance(o, np.integer):
            return int(o.item())
        elif isinstance(o, np.floating):
            return float(o.item())
        elif isinstance(o, np.ndarray):
            return o.tolist()
        elif isinstance(o, np.bool_):
            return bool(o)
        elif hasattr(o, 'item'):
            try:
                return o.item()
            except (ValueError, AttributeError):
                return str(o)
        return super().default(o)

# Add project root to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

# Import our custom modules
from src.data_preprocessing.enhanced_preprocess import (
    process_multiple_fastq_files,
    create_kmer_feature_matrix,
    load_taxonomic_labels
)
from src.data_preprocessing.reference_database import (
    TaxonomicDatabase
)
from src.models.cnn_classifier import create_cnn_model

# Import unsupervised learning components
from src.models.novel_species_discovery import NovelSpeciesDiscovery

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RealWorldTrainingPipeline:
    """
    Complete pipeline for training CNN models on real-world deep-sea eDNA data.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the training pipeline.
        
        Args:
            config: Configuration dictionary with pipeline parameters
        """
        self.config = config
        self.k = config.get('kmer_length', 6)  # type: ignore
        self.min_quality = config.get('min_quality', 20)  # type: ignore
        self.output_dir = config.get('output_dir', 'results')  # type: ignore
        self.reference_db = None
        self.model = None
        self.label_encoder = LabelEncoder()
        
        # Unsupervised learning configuration
        self.enable_novel_discovery = config.get('enable_novel_discovery', False)  # type: ignore
        self.novel_discovery_pipeline: Optional[NovelSpeciesDiscovery] = None
        if self.enable_novel_discovery:
            novel_config = config.get('novel_discovery_config', {})  # type: ignore
            self.novel_discovery_pipeline = NovelSpeciesDiscovery(
                k=novel_config.get('k', self.k),  # type: ignore
                fcgr_resolution=novel_config.get('fcgr_resolution', 128),  # type: ignore
                clustering_algorithm=novel_config.get('clustering_algorithm', 'dbscan'),  # type: ignore
                min_cluster_size=novel_config.get('min_cluster_size', 3),  # type: ignore
                confidence_threshold=novel_config.get('confidence_threshold', 0.7)  # type: ignore
            )
        
        # Create output directories
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'models'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'data'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'plots'), exist_ok=True)
    
    def load_reference_database(self, fasta_file: str, taxonomy_file: str) -> bool:
        """
        Load the reference database for taxonomic classification.
        
        Args:
            fasta_file: Path to FASTA file with reference sequences
            taxonomy_file: Path to CSV with taxonomic information
            
        Returns:
            True if successful, False otherwise
        """
        logger.info("Loading reference database...")
        
        try:
            self.reference_db = TaxonomicDatabase("reference")
            self.reference_db.load_fasta_with_taxonomy(fasta_file, taxonomy_file, self.k)
            logger.info(f"Loaded {len(self.reference_db.sequences)} reference sequences")
            return True
        except Exception as e:
            logger.error(f"Failed to load reference database: {e}")
            return False
    
    def process_fastq_data(self, fastq_files: List[str], labels_file: Optional[str] = None) -> Tuple[np.ndarray[Any, Any], Optional[np.ndarray[Any, Any]], List[str]]:
        """
        Process FASTQ files and create feature matrix.
        
        Args:
            fastq_files: List of paths to FASTQ files
            labels_file: Optional CSV file with taxonomic labels
            
        Returns:
            Tuple of (features, labels, sample_names)
        """
        logger.info(f"Processing {len(fastq_files)} FASTQ files...")
        
        # Process all FASTQ files
        kmer_data = process_multiple_fastq_files(
            fastq_files, 
            k=self.k, 
            min_quality=self.min_quality,
            output_dir=os.path.join(self.output_dir, 'data', 'kmers')  # type: ignore
        )
        
        if not kmer_data:
            logger.error("No valid k-mer data extracted from FASTQ files")
            return np.array([]), None, []
        
        # Create feature matrix
        features, sample_names, vocabulary = create_kmer_feature_matrix(
            kmer_data,
            min_kmer_frequency=self.config.get('min_kmer_frequency', 5)  # type: ignore
        )
        
        # Save vocabulary for later use
        vocab_file = os.path.join(self.output_dir, 'data', 'vocabulary.json')  # type: ignore
        with open(vocab_file, 'w') as f:
            json.dump(vocabulary, f)
        
        # Load taxonomic labels if provided
        labels = None
        if labels_file and os.path.exists(labels_file):
            logger.info("Loading taxonomic labels...")
            taxonomic_labels = load_taxonomic_labels(labels_file)
            
            # Map sample names to labels
            label_list: List[str] = []
            valid_samples: List[str] = []
            valid_features: List[Any] = []
            
            for i, sample_name in enumerate(sample_names):
                if sample_name in taxonomic_labels:
                    label_list.append(taxonomic_labels[sample_name])  # type: ignore
                    valid_samples.append(sample_name)  # type: ignore
                    valid_features.append(features[i])  # type: ignore
            
            if label_list:
                # Encode labels to integers
                labels = self.label_encoder.fit_transform(label_list)  # type: ignore
                features = np.array(valid_features)  # type: ignore
                sample_names = valid_samples
                
                # Save label encoder
                label_classes_file = os.path.join(self.output_dir, 'data', 'label_classes.json')
                with open(label_classes_file, 'w') as f:
                    json.dump(list(self.label_encoder.classes_), f)  # type: ignore
                
                logger.info(f"Loaded labels for {len(labels)} samples")  # type: ignore
                logger.info(f"Classes: {list(self.label_encoder.classes_)}")  # type: ignore
            else:
                logger.warning("No matching labels found for samples")
        
        # Use reference database for classification if no labels provided
        elif self.reference_db is not None:
            logger.info("Using reference database for taxonomic classification...")
            labels = self._classify_with_reference_db(kmer_data)
        
        return features, labels, sample_names  # type: ignore
    
    def _classify_with_reference_db(self, kmer_data: Dict[str, Any]) -> np.ndarray[Any, Any]:
        """
        Use reference database to classify sequences.
        
        Args:
            kmer_data: Dictionary of k-mer counts for each sample
            
        Returns:
            Array of predicted class labels
        """
        # This would implement sequence classification using the reference database
        # For now, returning dummy labels
        logger.warning("Reference database classification not fully implemented")
        return np.zeros(len(kmer_data), dtype=int)
    
    def create_and_train_model(self, features: np.ndarray[Any, Any], labels: np.ndarray[Any, Any], 
                              validation_split: float = 0.2) -> Dict[str, Any]:
        """
        Create and train the CNN model.
        
        Args:
            features: Feature matrix
            labels: Target labels
            validation_split: Fraction of data to use for validation
            
        Returns:
            Training history
        """
        logger.info("Creating and training CNN model...")
        
        # Prepare data for CNN (add channel dimension)
        X = features.reshape(features.shape[0], features.shape[1], 1)  # type: ignore
        y = tf.keras.utils.to_categorical(labels)  # type: ignore
        
        # Split data
        X_train, X_val, y_train, y_val = train_test_split(  # type: ignore
            X, y, test_size=validation_split, random_state=42, stratify=labels  # type: ignore
        )
        
        logger.info(f"Training data shape: {X_train.shape}")  # type: ignore
        logger.info(f"Validation data shape: {X_val.shape}")  # type: ignore
        logger.info(f"Number of classes: {y.shape[1]}")  # type: ignore
        
        # Create model
        self.model = create_cnn_model(  # type: ignore
            input_shape=(features.shape[1], 1),  # type: ignore
            num_classes=y.shape[1]  # type: ignore
        )
        
        # Compile model
        self.model.compile(  # type: ignore
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),  # type: ignore
            loss='categorical_crossentropy',
            metrics=['accuracy', 'precision', 'recall']
        )
        
        # Training callbacks
        callbacks = [  # type: ignore
            tf.keras.callbacks.ModelCheckpoint(  # type: ignore
                os.path.join(self.output_dir, 'models', 'best_model.keras'),
                save_best_only=True,
                monitor='val_accuracy',
                verbose=1
            ),
            tf.keras.callbacks.EarlyStopping(  # type: ignore
                monitor='val_loss',
                patience=10,
                restore_best_weights=True
            ),
            tf.keras.callbacks.ReduceLROnPlateau(  # type: ignore
                monitor='val_loss',
                factor=0.2,
                patience=5,
                min_lr=0.0001
            )
        ]
        
        # Train model
        history = self.model.fit(  # type: ignore
            X_train, y_train,  # type: ignore
            validation_data=(X_val, y_val),  # type: ignore
            epochs=self.config.get('epochs', 100),
            batch_size=self.config.get('batch_size', 32),
            callbacks=callbacks,  # type: ignore
            verbose=1
        )
        
        # Save final model
        model_path = os.path.join(self.output_dir, 'models', 'final_model.keras')
        self.model.save(model_path)  # type: ignore
        logger.info(f"Model saved to {model_path}")
        
        # Evaluate model
        self._evaluate_model(X_val, y_val, labels[len(X_train):])  # type: ignore
        
        return history.history  # type: ignore
    
    def _evaluate_model(self, X_val: np.ndarray[Any, Any], y_val: np.ndarray[Any, Any], val_labels: np.ndarray[Any, Any]) -> None:
        """
        Evaluate the trained model and generate reports.
        
        Args:
            X_val: Validation features
            y_val: Validation labels (one-hot encoded)
            val_labels: Validation labels (integer encoded)
        """
        logger.info("Evaluating model performance...")
        
        # Get predictions
        y_pred = self.model.predict(X_val)  # type: ignore
        y_pred_classes = np.argmax(y_pred, axis=1)  # type: ignore
        y_true_classes = np.argmax(y_val, axis=1)  # type: ignore
        
        # Classification report
        class_names = list(self.label_encoder.classes_)  # type: ignore
        report = classification_report(  # type: ignore
            y_true_classes, 
            y_pred_classes,
            target_names=class_names,
            output_dict=True
        )
        
        # Save classification report
        report_file = os.path.join(self.output_dir, 'classification_report.json')
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)  # type: ignore
        
        # Print summary
        accuracy = report['accuracy']  # type: ignore
        macro_f1 = report['macro avg']['f1-score']  # type: ignore
        
        logger.info(f"Model Accuracy: {accuracy:.4f}")
        logger.info(f"Macro F1-Score: {macro_f1:.4f}")
        
        # Create confusion matrix plot
        cm = confusion_matrix(y_true_classes, y_pred_classes)  # type: ignore
        
        plt.figure(figsize=(12, 10))  # type: ignore
        sns.heatmap(  # type: ignore
            cm,  # type: ignore
            annot=True, 
            fmt='d', 
            xticklabels=class_names,
            yticklabels=class_names,
            cmap='Blues'
        )
        plt.title('Confusion Matrix')  # type: ignore
        plt.ylabel('True Label')  # type: ignore
        plt.xlabel('Predicted Label')  # type: ignore
        plt.xticks(rotation=45, ha='right')  # type: ignore
        plt.yticks(rotation=0)  # type: ignore
        plt.tight_layout()  # type: ignore
        plt.savefig(os.path.join(self.output_dir, 'plots', 'confusion_matrix.png'), dpi=300)  # type: ignore
        plt.close()  # type: ignore
        
        logger.info("Evaluation plots saved to results/plots/")
    
    def predict_new_samples(self, fastq_files: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Predict taxonomic classes for new FASTQ samples.
        
        Args:
            fastq_files: List of FASTQ files to classify
            
        Returns:
            Dictionary with predictions for each sample
        """
        logger.info(f"Predicting taxonomic classes for {len(fastq_files)} new samples...")
        
        if self.model is None:  # type: ignore
            raise ValueError("Model not trained yet. Call create_and_train_model first.")
        
        # Process new FASTQ files
        kmer_data = process_multiple_fastq_files(
            fastq_files, 
            k=self.k, 
            min_quality=self.min_quality
        )
        
        if not kmer_data:
            return {}
        
        # Load vocabulary
        vocab_file = os.path.join(self.output_dir, 'data', 'vocabulary.json')
        with open(vocab_file, 'r') as f:
            vocabulary = json.load(f)
        
        # Create feature matrix using the same vocabulary
        predictions = {}
        
        for sample_name, kmer_counts in kmer_data.items():
            # Create feature vector
            features = np.zeros((1, len(vocabulary), 1), dtype=np.float32)
            
            total_kmers = sum(kmer_counts.values())
            if total_kmers > 0:
                for i, kmer in enumerate(vocabulary):
                    features[0, i, 0] = kmer_counts.get(kmer, 0) / total_kmers
            
            # Get prediction
            pred_probs = self.model.predict(features, verbose=0)[0]  # type: ignore
            pred_class_idx = np.argmax(pred_probs)  # type: ignore
            pred_class = self.label_encoder.classes_[pred_class_idx]  # type: ignore
            confidence = pred_probs[pred_class_idx]  # type: ignore
            
            predictions[sample_name] = {
                'predicted_class': pred_class,
                'confidence': float(confidence),  # type: ignore
                'all_probabilities': {
                    class_name: float(prob)  # type: ignore
                    for class_name, prob in zip(self.label_encoder.classes_, pred_probs)  # type: ignore
                }
            }
            
            logger.info(f"{sample_name}: {pred_class} (confidence: {confidence:.4f})")
        
        return predictions  # type: ignore
    
    def run_complete_pipeline(self, fastq_files: List[str],
                            labels_file: Optional[str] = None,
                            reference_fasta: Optional[str] = None,
                            reference_taxonomy: Optional[str] = None) -> Dict[str, Any]:
        """
        Run the complete training pipeline.
        
        Args:
            fastq_files: List of FASTQ files to process
            labels_file: Optional CSV with taxonomic labels
            reference_fasta: Optional reference FASTA file
            reference_taxonomy: Optional reference taxonomy CSV
            
        Returns:
            Dictionary with pipeline results
        """
        logger.info("Starting complete real-world training pipeline...")
        
        results = {}
        
        # Load reference database if provided
        if reference_fasta and reference_taxonomy:
            success = self.load_reference_database(reference_fasta, reference_taxonomy)
            results['reference_database_loaded'] = success
        
        # Process FASTQ data
        features, labels, sample_names = self.process_fastq_data(fastq_files, labels_file)  # type: ignore
        
        if features.size == 0:  # type: ignore
            logger.error("No valid features extracted. Pipeline failed.")
            return {'error': 'No valid features extracted'}  # type: ignore
        
        results['num_samples'] = len(sample_names)
        results['num_features'] = features.shape[1]  # type: ignore
        results['samples_processed'] = sample_names
        
        # Train model if labels are available
        if labels is not None:
            history = self.create_and_train_model(features, labels)  # type: ignore
            results['training_history'] = history
            results['num_classes'] = len(np.unique(labels))  # type: ignore
            results['class_names'] = list(self.label_encoder.classes_)  # type: ignore
        else:
            logger.warning("No labels available for training")
            results['warning'] = 'No labels available for supervised training'
        
        # Run novel species discovery if enabled
        if self.enable_novel_discovery and self.novel_discovery_pipeline:
            logger.info("Running novel species discovery...")
            
            try:
                # Load sequences using the public method
                from pathlib import Path
                from typing import List, Union
                fastq_paths: List[Union[str, Path]] = [Path(f) for f in fastq_files]
                sequences_dict = self.novel_discovery_pipeline.load_sequences(fastq_files=fastq_paths)
                
                # Map known taxa if labels are available
                known_taxa = {}
                if labels is not None and labels_file:
                    taxonomic_labels = load_taxonomic_labels(labels_file)
                    known_taxa = {name: str(label) for name, label in taxonomic_labels.items()}
                
                # Run discovery pipeline
                novel_results = self.novel_discovery_pipeline.run_complete_pipeline(
                    sequences=sequences_dict,
                    known_taxa=known_taxa,
                    save_results=True,
                    output_dir=os.path.join(self.output_dir, 'novel_species_discovery')  # type: ignore
                )
                
                results['novel_species_discovery'] = {
                    'total_sequences': novel_results.total_sequences,
                    'n_clusters': novel_results.n_clusters,
                    'n_novel_candidates': novel_results.n_novel_candidates,
                    'processing_time': novel_results.processing_time,
                    'candidates': [
                        {
                            'cluster_id': c.cluster_id,
                            'size': c.size,
                            'confidence': c.confidence,
                            'validation_score': c.validation_score
                        } for c in novel_results.candidates
                    ]
                }
                
                logger.info(f"Novel species discovery complete: {novel_results.n_novel_candidates} candidates found")
                
            except Exception as e:
                logger.error(f"Novel species discovery failed: {e}")
                results['novel_species_error'] = str(e)
        
        logger.info("Pipeline completed successfully!")
        
        # Save pipeline results
        results_file = os.path.join(self.output_dir, 'pipeline_results.json')
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, cls=NumpyEncoder)  # type: ignore
        
        return results  # type: ignore

# Example configuration and usage
def create_example_config() -> Dict[str, Any]:
    """Create an example configuration for the pipeline."""
    return {
        'kmer_length': 6,
        'min_quality': 20,
        'min_kmer_frequency': 3,
        'output_dir': 'results_real_world',
        'epochs': 50,
        'batch_size': 32,
        'validation_split': 0.2,
        
        # Novel species discovery configuration
        'enable_novel_discovery': True,
        'novel_discovery_config': {
            'k': 6,  # k-mer length for FCGR (can be different from CNN k-mer)
            'fcgr_resolution': 128,  # Resolution of FCGR matrices
            'clustering_algorithm': 'dbscan',  # 'dbscan', 'hierarchical', or 'kmeans'
            'min_cluster_size': 3,  # Minimum size for novel species clusters
            'confidence_threshold': 0.7  # Minimum confidence for candidates
        }
    }

if __name__ == "__main__":
    # Example usage
    config = create_example_config()
    pipeline = RealWorldTrainingPipeline(config)
    
    print("Real-world training pipeline initialized!")
    print("Ready to process FASTQ files with reference databases.")
    
    # Example workflow:
    # 1. pipeline.run_complete_pipeline(
    #        fastq_files=['sample1.fastq', 'sample2.fastq'],
    #        labels_file='taxonomic_labels.csv'
    #    )
    # 2. predictions = pipeline.predict_new_samples(['new_sample.fastq'])