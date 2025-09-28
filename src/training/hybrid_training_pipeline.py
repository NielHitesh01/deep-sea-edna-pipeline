"""
Hybrid Training Pipeline for Deep-Sea eDNA Analysis

This module provides unified training for both CNN and Transformer models,
supporting advanced features like mixed precision training, GPU optimization,
and ensemble learning for enhanced novel species discovery.
"""

import os
import sys
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torch.cuda.amp import GradScaler, autocast
import numpy as np
import pandas as pd
from typing import List, Dict, Optional, Tuple, Union, Any
import logging
from dataclasses import dataclass
import json
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm

# Add project root to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.models.transformer_classifier import TransformerClassifier, DNATokenizer
from src.models.cnn_classifier import create_cnn_model
from src.data_preprocessing.enhanced_preprocess import process_multiple_fastq_files

logger = logging.getLogger(__name__)

@dataclass
class TrainingConfig:
    """Configuration for hybrid training pipeline."""
    model_type: str = "transformer"  # "transformer", "cnn", or "ensemble"
    transformer_model: str = "dnabert2"  # "dnabert2" or "nucleotide_transformer"
    
    # Training parameters
    batch_size: int = 16
    num_epochs: int = 10
    learning_rate: float = 2e-5
    warmup_steps: int = 500
    weight_decay: float = 0.01
    
    # GPU and performance
    use_mixed_precision: bool = True
    max_grad_norm: float = 1.0
    accumulation_steps: int = 1
    
    # Data parameters
    max_sequence_length: int = 512
    train_ratio: float = 0.8
    val_ratio: float = 0.1
    test_ratio: float = 0.1
    
    # Model saving
    save_path: str = "models/hybrid_model"
    save_best_only: bool = True
    early_stopping_patience: int = 3
    
    # Logging
    log_interval: int = 100
    eval_interval: int = 500


class DNASequenceDataset(Dataset):
    """PyTorch Dataset for DNA sequences and labels."""
    
    def __init__(
        self, 
        sequences: List[str], 
        labels: List[int], 
        tokenizer: Optional[DNATokenizer] = None,
        max_length: int = 512,
        for_cnn: bool = False
    ):
        self.sequences = sequences
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.for_cnn = for_cnn
        
        if for_cnn:
            self._prepare_cnn_features()
    
    def _prepare_cnn_features(self):
        """Prepare features for CNN model."""
        # Convert sequences to k-mer features for CNN
        # This is a simplified approach - in practice, you'd use FCGR or other methods
        from collections import Counter
        
        k_size = 4
        all_kmers = []
        
        for seq in self.sequences:
            kmer_counts = Counter()
            for i in range(len(seq) - k_size + 1):
                kmer_counts[seq[i:i+k_size]] += 1
            all_kmers.append(kmer_counts)
        
        # Create vocabulary
        all_kmer_types = set()
        for counts in all_kmers:
            all_kmer_types.update(counts.keys())
        
        kmer_vocab = {k: i for i, k in enumerate(sorted(all_kmer_types))}
        
        # Convert to features
        self.features = np.zeros((len(all_kmers), len(kmer_vocab)), dtype=np.float32)
        for i, counts in enumerate(all_kmers):
            for kmer, count in counts.items():
                if kmer in kmer_vocab:
                    self.features[i, kmer_vocab[kmer]] = count
        
        # Reshape for CNN
        self.features = self.features.reshape(self.features.shape[0], self.features.shape[1], 1)
    
    def __len__(self) -> int:
        return len(self.sequences)
    
    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        if self.for_cnn:
            return (
                torch.FloatTensor(self.features[idx]),
                torch.LongTensor([self.labels[idx]])[0]
            )
        
        sequence = self.sequences[idx]
        label = self.labels[idx]
        
        if self.tokenizer:
            # Tokenize for transformer
            tokenized = self.tokenizer.tokenize_sequences([sequence], self.max_length)
            return (
                {
                    'input_ids': tokenized['input_ids'][0],
                    'attention_mask': tokenized['attention_mask'][0]
                },
                torch.LongTensor([label])[0]
            )
        else:
            # Simple tokenization fallback
            return (
                torch.LongTensor([ord(c) for c in sequence[:self.max_length]]),
                torch.LongTensor([label])[0]
            )


class HybridTrainer:
    """Unified trainer for CNN and Transformer models."""
    
    def __init__(self, config: TrainingConfig):
        self.config = config
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.scaler = GradScaler() if config.use_mixed_precision else None
        
        logger.info(f"Initializing HybridTrainer on device: {self.device}")
        logger.info(f"Mixed precision training: {config.use_mixed_precision}")
    
    def create_model(self, num_classes: int) -> nn.Module:
        """Create the appropriate model based on configuration."""
        if self.config.model_type == "transformer":
            logger.info(f"Creating {self.config.transformer_model} transformer model")
            model = TransformerClassifier(
                model_type=self.config.transformer_model,
                num_classes=num_classes
            )
            return model.to(self.device)
        
        elif self.config.model_type == "cnn":
            logger.info("Creating CNN model")
            # This would need adaptation to PyTorch
            # For now, we'll create a simple CNN
            model = self._create_pytorch_cnn(num_classes)
            return model.to(self.device)
        
        else:
            raise ValueError(f"Unsupported model type: {self.config.model_type}")
    
    def _create_pytorch_cnn(self, num_classes: int) -> nn.Module:
        """Create a simple PyTorch CNN for comparison."""
        class SimpleCNN(nn.Module):
            def __init__(self, input_size: int, num_classes: int):
                super().__init__()
                self.conv1 = nn.Conv1d(1, 32, kernel_size=3, padding=1)
                self.conv2 = nn.Conv1d(32, 64, kernel_size=3, padding=1)
                self.conv3 = nn.Conv1d(64, 128, kernel_size=3, padding=1)
                self.pool = nn.AdaptiveMaxPool1d(1)
                self.fc1 = nn.Linear(128, 64)
                self.fc2 = nn.Linear(64, num_classes)
                self.dropout = nn.Dropout(0.3)
                
            def forward(self, x):
                # Reshape for conv1d: (batch, channels, sequence)
                x = x.transpose(1, 2)  # (batch, 1, features)
                x = torch.relu(self.conv1(x))
                x = torch.relu(self.conv2(x))
                x = torch.relu(self.conv3(x))
                x = self.pool(x)
                x = x.view(x.size(0), -1)
                x = self.dropout(torch.relu(self.fc1(x)))
                x = self.fc2(x)
                return x
        
        # Estimate input size based on typical k-mer features
        input_size = 256  # Approximate k-mer feature size
        return SimpleCNN(input_size, num_classes)
    
    def prepare_data(
        self, 
        sequences: List[str], 
        labels: List[int]
    ) -> Tuple[DataLoader, DataLoader, DataLoader]:
        """Prepare data loaders for training, validation, and testing."""
        
        # Encode labels
        le = LabelEncoder()
        encoded_labels = le.fit_transform(labels)
        num_classes = len(le.classes_)
        
        logger.info(f"Number of classes: {num_classes}")
        logger.info(f"Class distribution: {dict(zip(*np.unique(encoded_labels, return_counts=True)))}")
        
        # Split data
        X_temp, X_test, y_temp, y_test = train_test_split(
            sequences, encoded_labels, 
            test_size=self.config.test_ratio, 
            stratify=encoded_labels, 
            random_state=42
        )
        
        val_size = self.config.val_ratio / (1 - self.config.test_ratio)
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, 
            test_size=val_size, 
            stratify=y_temp, 
            random_state=42
        )
        
        # Create tokenizer if needed
        tokenizer = None
        if self.config.model_type == "transformer":
            tokenizer = DNATokenizer(self.config.transformer_model)
        
        # Create datasets
        is_cnn = self.config.model_type == "cnn"
        
        train_dataset = DNASequenceDataset(
            X_train, y_train, tokenizer, self.config.max_sequence_length, is_cnn
        )
        val_dataset = DNASequenceDataset(
            X_val, y_val, tokenizer, self.config.max_sequence_length, is_cnn
        )
        test_dataset = DNASequenceDataset(
            X_test, y_test, tokenizer, self.config.max_sequence_length, is_cnn
        )
        
        # Create data loaders
        train_loader = DataLoader(
            train_dataset, batch_size=self.config.batch_size, 
            shuffle=True, num_workers=2, pin_memory=True
        )
        val_loader = DataLoader(
            val_dataset, batch_size=self.config.batch_size, 
            shuffle=False, num_workers=2, pin_memory=True
        )
        test_loader = DataLoader(
            test_dataset, batch_size=self.config.batch_size, 
            shuffle=False, num_workers=2, pin_memory=True
        )
        
        logger.info(f"Training samples: {len(train_dataset)}")
        logger.info(f"Validation samples: {len(val_dataset)}")
        logger.info(f"Test samples: {len(test_dataset)}")
        
        return train_loader, val_loader, test_loader
    
    def train(
        self, 
        model: nn.Module, 
        train_loader: DataLoader, 
        val_loader: DataLoader
    ) -> Dict[str, List[float]]:
        """Train the model with advanced features."""
        
        # Setup optimizer and scheduler
        optimizer = optim.AdamW(
            model.parameters(),
            lr=self.config.learning_rate,
            weight_decay=self.config.weight_decay
        )
        
        total_steps = len(train_loader) * self.config.num_epochs
        scheduler = optim.lr_scheduler.LinearLR(
            optimizer, 
            start_factor=0.1, 
            total_iters=self.config.warmup_steps
        )
        
        criterion = nn.CrossEntropyLoss()
        
        # Training history
        history = {
            'train_loss': [],
            'train_acc': [],
            'val_loss': [],
            'val_acc': []
        }
        
        best_val_acc = 0
        patience_counter = 0
        
        logger.info("Starting training...")
        
        for epoch in range(self.config.num_epochs):
            model.train()
            train_loss = 0
            train_acc = 0
            num_batches = 0
            
            progress_bar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{self.config.num_epochs}')
            
            for batch_idx, (inputs, labels) in enumerate(progress_bar):
                if isinstance(inputs, dict):
                    # Transformer inputs
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                else:
                    # CNN inputs
                    inputs = inputs.to(self.device)
                labels = labels.to(self.device)
                
                optimizer.zero_grad()
                
                # Forward pass with mixed precision
                if self.config.use_mixed_precision:
                    with autocast():
                        if isinstance(inputs, dict):
                            outputs = model(**inputs)
                        else:
                            outputs = model(inputs)
                        loss = criterion(outputs, labels)
                    
                    # Backward pass
                    self.scaler.scale(loss).backward()
                    
                    if (batch_idx + 1) % self.config.accumulation_steps == 0:
                        self.scaler.unscale_(optimizer)
                        torch.nn.utils.clip_grad_norm_(model.parameters(), self.config.max_grad_norm)
                        self.scaler.step(optimizer)
                        self.scaler.update()
                        scheduler.step()
                else:
                    # Regular training
                    if isinstance(inputs, dict):
                        outputs = model(**inputs)
                    else:
                        outputs = model(inputs)
                    loss = criterion(outputs, labels)
                    
                    loss.backward()
                    
                    if (batch_idx + 1) % self.config.accumulation_steps == 0:
                        torch.nn.utils.clip_grad_norm_(model.parameters(), self.config.max_grad_norm)
                        optimizer.step()
                        scheduler.step()
                
                # Calculate accuracy
                _, predicted = torch.max(outputs.data, 1)
                accuracy = (predicted == labels).float().mean()
                
                train_loss += loss.item()
                train_acc += accuracy.item()
                num_batches += 1
                
                # Update progress bar
                progress_bar.set_postfix({
                    'Loss': f'{loss.item():.4f}',
                    'Acc': f'{accuracy.item():.4f}'
                })
            
            # Validation
            val_loss, val_acc = self.evaluate(model, val_loader, criterion)
            
            # Update history
            history['train_loss'].append(train_loss / num_batches)
            history['train_acc'].append(train_acc / num_batches)
            history['val_loss'].append(val_loss)
            history['val_acc'].append(val_acc)
            
            logger.info(f'Epoch {epoch+1}/{self.config.num_epochs}:')
            logger.info(f'  Train Loss: {train_loss/num_batches:.4f}, Train Acc: {train_acc/num_batches:.4f}')
            logger.info(f'  Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}')
            
            # Early stopping and model saving
            if val_acc > best_val_acc:
                best_val_acc = val_acc
                patience_counter = 0
                if self.config.save_best_only:
                    self.save_model(model, f'{self.config.save_path}_best.pth')
            else:
                patience_counter += 1
                if patience_counter >= self.config.early_stopping_patience:
                    logger.info(f'Early stopping after {epoch+1} epochs')
                    break
        
        return history
    
    def evaluate(
        self, 
        model: nn.Module, 
        data_loader: DataLoader, 
        criterion: nn.Module
    ) -> Tuple[float, float]:
        """Evaluate model performance."""
        model.eval()
        total_loss = 0
        total_acc = 0
        num_batches = 0
        
        with torch.no_grad():
            for inputs, labels in data_loader:
                if isinstance(inputs, dict):
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                else:
                    inputs = inputs.to(self.device)
                labels = labels.to(self.device)
                
                if isinstance(inputs, dict):
                    outputs = model(**inputs)
                else:
                    outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                _, predicted = torch.max(outputs.data, 1)
                accuracy = (predicted == labels).float().mean()
                
                total_loss += loss.item()
                total_acc += accuracy.item()
                num_batches += 1
        
        return total_loss / num_batches, total_acc / num_batches
    
    def save_model(self, model: nn.Module, path: str):
        """Save model state."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': model.state_dict(),
            'config': self.config,
            'model_type': self.config.model_type
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str, num_classes: int) -> nn.Module:
        """Load saved model."""
        checkpoint = torch.load(path, map_location=self.device)
        model = self.create_model(num_classes)
        model.load_state_dict(checkpoint['model_state_dict'])
        return model


def run_hybrid_training(
    sequences: List[str],
    labels: List[int],
    config: Optional[TrainingConfig] = None
) -> Dict[str, Any]:
    """
    Main function to run hybrid training pipeline.
    
    Args:
        sequences: List of DNA sequences
        labels: List of corresponding labels
        config: Training configuration
        
    Returns:
        Training results and model performance
    """
    if config is None:
        config = TrainingConfig()
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize trainer
    trainer = HybridTrainer(config)
    
    # Prepare data
    train_loader, val_loader, test_loader = trainer.prepare_data(sequences, labels)
    
    # Create model
    num_classes = len(set(labels))
    model = trainer.create_model(num_classes)
    
    logger.info(f"Model has {sum(p.numel() for p in model.parameters())} parameters")
    
    # Train model
    history = trainer.train(model, train_loader, val_loader)
    
    # Final evaluation
    criterion = nn.CrossEntropyLoss()
    test_loss, test_acc = trainer.evaluate(model, test_loader, criterion)
    
    logger.info(f"Final Test Accuracy: {test_acc:.4f}")
    
    # Save final model
    trainer.save_model(model, f'{config.save_path}_final.pth')
    
    return {
        'history': history,
        'test_accuracy': test_acc,
        'test_loss': test_loss,
        'model_path': f'{config.save_path}_final.pth',
        'config': config
    }


if __name__ == "__main__":
    # Example usage with dummy data
    logger.info("Generating dummy data for testing...")
    
    # Create dummy sequences and labels
    sequences = []
    labels = []
    
    # Generate sequences for different classes
    for class_id in range(3):  # 3 classes
        base_seq = "ATCG" * (50 + class_id * 10)  # Different lengths for variety
        for i in range(100):  # 100 samples per class
            # Add some variation
            seq = list(base_seq)
            for _ in range(5):  # Add mutations
                if len(seq) > 0:
                    pos = np.random.randint(0, len(seq))
                    seq[pos] = np.random.choice(['A', 'T', 'C', 'G'])
            sequences.append(''.join(seq))
            labels.append(class_id)
    
    # Test both transformer and CNN
    for model_type in ["transformer", "cnn"]:
        logger.info(f"\n{'='*50}")
        logger.info(f"Testing {model_type.upper()} model")
        logger.info(f"{'='*50}")
        
        config = TrainingConfig(
            model_type=model_type,
            num_epochs=3,  # Quick test
            batch_size=8,
            save_path=f"test_models/{model_type}_model"
        )
        
        results = run_hybrid_training(sequences, labels, config)
        logger.info(f"{model_type.upper()} Test Accuracy: {results['test_accuracy']:.4f}")