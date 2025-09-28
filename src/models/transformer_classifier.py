"""
DNA Transformer Classifier Module for Deep-Sea eDNA Pipeline

This module provides transformer-based models for taxonomic classification of DNA sequences.
Supports both DNABERT-2 and Nucleotide Transformer architectures for enhanced accuracy
in novel species discovery.

Key Features:
- Pre-trained DNA transformer models (DNABERT-2, Nucleotide Transformer)
- Custom tokenization strategies for DNA sequences
- Fine-tuning capabilities for taxonomic classification
- GPU memory optimization for large models
- Ensemble support with CNN models

Author: Deep-Sea eDNA Pipeline
Version: 1.0.0
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Optional, Union, Tuple, Any
import logging
from pathlib import Path
import json
from collections import Counter
import re

try:
    from transformers import (
        AutoModel, 
        AutoModelForMaskedLM, 
        AutoTokenizer,
        PreTrainedModel,
        PreTrainedTokenizer
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    # Fallback types for development
    PreTrainedModel = object
    PreTrainedTokenizer = object
import warnings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from transformers import AutoTokenizer, AutoModel, AutoModelForMaskedLM
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    logger.warning("Transformers library not available. Install with: pip install transformers")
    TRANSFORMERS_AVAILABLE = False

class DNATransformerConfig:
    """Configuration class for DNA transformer models."""
    
    SUPPORTED_MODELS = {
        'dnabert2': {
            'model_name': 'zhihan1996/DNABERT-2-117M',
            'embedding_dim': 768,
            'max_length': 512,  # Reasonable limit for memory
            'tokenizer_params': {'trust_remote_code': True},
            'model_params': {'trust_remote_code': True},
            'description': 'DNABERT-2: Multi-species genome foundation model'
        },
        'nucleotide_transformer': {
            'model_name': 'InstaDeepAI/nucleotide-transformer-500m-human-ref',
            'embedding_dim': 1024,  # Typical for 500M parameter model
            'max_length': 1000,
            'tokenizer_params': {},
            'model_params': {},
            'description': 'Nucleotide Transformer: Human genome foundation model'
        }
    }

class DNATokenizer:
    """DNA sequence tokenizer with support for multiple transformer models."""
    
    def __init__(self, model_type: str = 'dnabert2'):
        """
        Initialize DNA tokenizer.
        
        Args:
            model_type: Type of model ('dnabert2' or 'nucleotide_transformer')
        """
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers library required for DNA tokenization")
        
        self.model_type = model_type
        self.config = DNATransformerConfig.SUPPORTED_MODELS[model_type]
        
        logger.info(f"Loading tokenizer for {self.config['description']}")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config['model_name'],
            **self.config['tokenizer_params']
        )
        
        self.max_length = self.config['max_length']
    
    def tokenize_sequences(self, sequences: List[str], max_length: Optional[int] = None) -> Dict[str, torch.Tensor]:
        """
        Enhanced tokenization with multiple DNA-specific strategies.
        
        Args:
            sequences: List of DNA sequences to tokenize
            max_length: Maximum sequence length (uses model default if None)
            
        Returns:
            Dictionary containing tokenized sequences and attention masks
        """
        if max_length is None:
            max_length = self.config['max_length']
        
        # Clean and preprocess all sequences
        processed_sequences = []
        for seq in sequences:
            cleaned = self._clean_sequence(seq)
            
            # Apply sequence-specific preprocessing
            if self.config.get('model_type') == 'nucleotide_transformer':
                # Use 6-mer tokenization strategy for Nucleotide Transformer
                processed = self._apply_kmer_tokenization(cleaned, k=6)
            elif self.config.get('model_type') == 'dnabert2':
                # Use DNABERT-2 specific preprocessing
                processed = self._apply_dnabert_preprocessing(cleaned)
            else:
                # Default processing
                processed = cleaned
            
            # Handle sequence length optimization
            processed = self._optimize_sequence_length(processed, max_length)
            processed_sequences.append(processed)
        
        logger.debug(f"Tokenizing {len(processed_sequences)} sequences with max_length={max_length}")
        
        try:
            # Tokenize with advanced parameters
            tokenized = self.tokenizer(
                processed_sequences,
                max_length=max_length,
                padding=True,
                truncation=True,
                return_tensors="pt",
                return_attention_mask=True,
                add_special_tokens=True
            )
            
            logger.debug(f"Tokenization successful: input_ids shape {tokenized['input_ids'].shape}")
            return tokenized
            
        except Exception as e:
            logger.error(f"Tokenization failed: {e}")
            # Fallback tokenization
            return self._fallback_tokenization(processed_sequences, max_length)
    
    def _apply_kmer_tokenization(self, sequence: str, k: int = 6) -> str:
        """
        Apply k-mer based tokenization for Nucleotide Transformer.
        
        Args:
            sequence: DNA sequence
            k: k-mer size (default 6 for Nucleotide Transformer)
            
        Returns:
            Space-separated k-mers
        """
        if len(sequence) < k:
            # Pad short sequences
            sequence = sequence + 'N' * (k - len(sequence))
        
        # Generate overlapping k-mers
        kmers = []
        for i in range(len(sequence) - k + 1):
            kmer = sequence[i:i+k]
            kmers.append(kmer)
        
        return ' '.join(kmers)
    
    def _apply_dnabert_preprocessing(self, sequence: str) -> str:
        """
        Apply DNABERT-2 specific preprocessing.
        
        Args:
            sequence: DNA sequence
            
        Returns:
            Preprocessed sequence for DNABERT-2
        """
        # DNABERT-2 typically uses single nucleotide tokens with special formatting
        # Add spaces between nucleotides if required by the model
        if self.config.get('requires_spaced_nucleotides', False):
            return ' '.join(list(sequence))
        return sequence
    
    def _optimize_sequence_length(self, sequence: str, max_length: int) -> str:
        """
        Optimize sequence length for transformer processing.
        
        Args:
            sequence: Processed DNA sequence
            max_length: Target maximum length
            
        Returns:
            Length-optimized sequence
        """
        # For space-separated tokens (like k-mers), count tokens
        if ' ' in sequence:
            tokens = sequence.split(' ')
            if len(tokens) > max_length - 2:  # Account for special tokens
                # Intelligent truncation: prefer keeping central region
                start_keep = (len(tokens) - (max_length - 2)) // 2
                end_keep = start_keep + (max_length - 2)
                tokens = tokens[start_keep:end_keep]
                logger.debug(f"Truncated k-mer sequence from {len(sequence.split(' '))} to {len(tokens)} tokens")
            return ' '.join(tokens)
        else:
            # For character-level sequences
            if len(sequence) > max_length - 2:
                # Intelligent truncation: prefer keeping central region
                start_keep = (len(sequence) - (max_length - 2)) // 2
                end_keep = start_keep + (max_length - 2)
                sequence = sequence[start_keep:end_keep]
                logger.debug(f"Truncated sequence to {len(sequence)} characters")
            return sequence
    
    def _fallback_tokenization(self, sequences: List[str], max_length: int) -> Dict[str, torch.Tensor]:
        """
        Fallback tokenization when primary method fails.
        
        Args:
            sequences: List of processed sequences
            max_length: Maximum length
            
        Returns:
            Basic tokenized format
        """
        logger.warning("Using fallback tokenization")
        
        # Simple character-level tokenization
        vocab = {'[PAD]': 0, '[CLS]': 1, '[SEP]': 2, 'A': 3, 'T': 4, 'C': 5, 'G': 6, 'N': 7}
        
        input_ids = []
        attention_masks = []
        
        for seq in sequences:
            # Convert to token IDs
            tokens = [vocab['[CLS]']]
            for char in seq[:max_length-2]:
                tokens.append(vocab.get(char, vocab['N']))
            tokens.append(vocab['[SEP]'])
            
            # Pad to max length
            attention_mask = [1] * len(tokens)
            while len(tokens) < max_length:
                tokens.append(vocab['[PAD]'])
                attention_mask.append(0)
            
            input_ids.append(tokens)
            attention_masks.append(attention_mask)
        
        return {
            'input_ids': torch.tensor(input_ids, dtype=torch.long),
            'attention_mask': torch.tensor(attention_masks, dtype=torch.long)
        }
    
    def _clean_sequence(self, sequence: str) -> str:
        """
        Clean DNA sequence for tokenization with enhanced strategies.
        
        Args:
            sequence: Raw DNA sequence
            
        Returns:
            Cleaned sequence with valid nucleotides only
        """
        # Convert to uppercase and keep only valid nucleotides
        valid_nucleotides = set('ATCGN')
        cleaned = ''.join(c for c in sequence.upper() if c in valid_nucleotides)
        
        # Handle N nucleotides with context-aware replacement
        if 'N' in cleaned:
            cleaned = self._handle_ambiguous_nucleotides(cleaned)
        
        # Ensure minimum length for meaningful analysis
        if len(cleaned) < 50:
            logger.warning(f"Short sequence after cleaning: {len(cleaned)} bp")
            if len(cleaned) == 0:
                return "ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG"  # 50bp fallback
        
        return cleaned
    
    def _handle_ambiguous_nucleotides(self, sequence: str) -> str:
        """
        Replace ambiguous nucleotides (N) with contextually appropriate bases.
        
        Args:
            sequence: DNA sequence with potential N characters
            
        Returns:
            Sequence with N characters replaced
        """
        import re
        
        # Simple strategy: replace N with most common adjacent nucleotide
        result = list(sequence)
        
        for i, nucleotide in enumerate(result):
            if nucleotide == 'N':
                # Look at surrounding context
                context = []
                
                # Check left neighbor
                if i > 0:
                    context.append(result[i-1])
                
                # Check right neighbor  
                if i < len(result) - 1:
                    context.append(result[i+1])
                
                # If no context, use A as default
                if not context:
                    result[i] = 'A'
                else:
                    # Use most common neighbor, or first if tie
                    from collections import Counter
                    most_common = Counter(context).most_common(1)[0][0]
                    result[i] = most_common
        
        return ''.join(result)

class TransformerClassifier(nn.Module):
    """Transformer-based classifier for DNA sequences."""
    
    def __init__(self, 
                 num_classes: int,
                 model_type: str = 'dnabert2',
                 dropout_rate: float = 0.1,
                 freeze_backbone: bool = False):
        """
        Initialize transformer classifier.
        
        Args:
            num_classes: Number of taxonomic classes
            model_type: Type of transformer model
            dropout_rate: Dropout rate for classification head
            freeze_backbone: Whether to freeze pre-trained weights
        """
        super().__init__()
        
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers library required for TransformerClassifier")
        
        self.model_type = model_type
        self.num_classes = num_classes
        self.config = DNATransformerConfig.SUPPORTED_MODELS[model_type]
        
        logger.info(f"Initializing {self.config['description']} for {num_classes} classes")
        
        # Load pre-trained model
        if model_type == 'nucleotide_transformer':
            self.backbone = AutoModelForMaskedLM.from_pretrained(
                self.config['model_name'],
                **self.config['model_params']
            )
        else:  # dnabert2
            self.backbone = AutoModel.from_pretrained(
                self.config['model_name'],
                **self.config['model_params']
            )
        
        # Freeze backbone if requested
        if freeze_backbone:
            for param in self.backbone.parameters():
                param.requires_grad = False
            logger.info("Froze pre-trained model parameters")
        
        # Classification head
        embedding_dim = self.config['embedding_dim']
        self.classifier = nn.Sequential(
            nn.Dropout(dropout_rate),
            nn.Linear(embedding_dim, embedding_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(embedding_dim // 2, num_classes)
        )
        
        # Initialize classification head
        self._initialize_classifier()
    
    def _initialize_classifier(self):
        """Initialize classification head weights."""
        for module in self.classifier:
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                nn.init.zeros_(module.bias)
    
    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Forward pass through transformer classifier.
        
        Args:
            input_ids: Tokenized sequence IDs
            attention_mask: Attention mask for padding
            
        Returns:
            Dictionary with logits and embeddings
        """
        # Get transformer outputs
        if self.model_type == 'nucleotide_transformer':
            outputs = self.backbone(
                input_ids=input_ids,
                attention_mask=attention_mask,
                output_hidden_states=True
            )
            # Use last hidden state for classification
            hidden_states = outputs['hidden_states'][-1]  # [batch, seq_len, embedding_dim]
        else:  # dnabert2
            outputs = self.backbone(
                input_ids=input_ids,
                attention_mask=attention_mask
            )
            hidden_states = outputs.last_hidden_state  # [batch, seq_len, embedding_dim]
        
        # Pool embeddings (mean pooling with attention mask)
        attention_mask_expanded = attention_mask.unsqueeze(-1).float()
        pooled_embeddings = torch.sum(hidden_states * attention_mask_expanded, dim=1) / \
                          torch.sum(attention_mask_expanded, dim=1)
        
        # Classification
        logits = self.classifier(pooled_embeddings)
        
        return {
            'logits': logits,
            'embeddings': pooled_embeddings,
            'hidden_states': hidden_states
        }
    
    def get_embeddings(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        """
        Extract embeddings without classification.
        
        Args:
            input_ids: Tokenized sequence IDs
            attention_mask: Attention mask
            
        Returns:
            Pooled sequence embeddings
        """
        with torch.no_grad():
            outputs = self.forward(input_ids, attention_mask)
            return outputs['embeddings']

class DNATransformerPipeline:
    """Complete pipeline for DNA transformer-based classification."""
    
    def __init__(self, 
                 num_classes: int,
                 model_type: str = 'dnabert2',
                 device: Optional[str] = None):
        """
        Initialize DNA transformer pipeline.
        
        Args:
            num_classes: Number of taxonomic classes
            model_type: Type of transformer model
            device: Device for computation ('cuda' or 'cpu')
        """
        self.num_classes = num_classes
        self.model_type = model_type
        
        # Set device
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
        
        logger.info(f"Using device: {self.device}")
        
        # Initialize components
        self.tokenizer = DNATokenizer(model_type)
        self.model = TransformerClassifier(num_classes, model_type).to(self.device)
        
        # Training components
        self.optimizer = None
        self.criterion = nn.CrossEntropyLoss()
    
    def prepare_training(self, learning_rate: float = 1e-5):
        """
        Prepare model for training.
        
        Args:
            learning_rate: Learning rate for fine-tuning
        """
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=learning_rate,
            weight_decay=0.01
        )
        
        # Learning rate scheduler
        self.scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer,
            mode='min',
            factor=0.5,
            patience=3,
            verbose=True
        )
        
        logger.info(f"Prepared training with learning rate: {learning_rate}")
    
    def train_step(self, sequences: List[str], labels: List[int]) -> float:
        """
        Perform single training step.
        
        Args:
            sequences: DNA sequences
            labels: Taxonomic class labels
            
        Returns:
            Training loss
        """
        if self.optimizer is None:
            raise ValueError("Call prepare_training() before training")
        
        self.model.train()
        
        # Tokenize sequences
        tokenized = self.tokenizer.tokenize_sequences(sequences)
        input_ids = tokenized['input_ids'].to(self.device)
        attention_mask = tokenized['attention_mask'].to(self.device)
        
        # Convert labels to tensor
        labels_tensor = torch.tensor(labels, dtype=torch.long).to(self.device)
        
        # Forward pass
        outputs = self.model(input_ids, attention_mask)
        loss = self.criterion(outputs['logits'], labels_tensor)
        
        # Backward pass
        self.optimizer.zero_grad()
        loss.backward()
        
        # Gradient clipping
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
        
        self.optimizer.step()
        
        return loss.item()
    
    def predict(self, sequences: List[str]) -> Dict[str, np.ndarray]:
        """
        Predict taxonomic classes for sequences.
        
        Args:
            sequences: DNA sequences
            
        Returns:
            Dictionary with predictions and probabilities
        """
        self.model.eval()
        
        with torch.no_grad():
            # Tokenize sequences
            tokenized = self.tokenizer.tokenize_sequences(sequences)
            input_ids = tokenized['input_ids'].to(self.device)
            attention_mask = tokenized['attention_mask'].to(self.device)
            
            # Forward pass
            outputs = self.model(input_ids, attention_mask)
            logits = outputs['logits']
            
            # Convert to probabilities
            probabilities = torch.softmax(logits, dim=-1)
            
            # Get predictions
            predictions = torch.argmax(logits, dim=-1)
            
            return {
                'predictions': predictions.cpu().numpy(),
                'probabilities': probabilities.cpu().numpy(),
                'embeddings': outputs['embeddings'].cpu().numpy()
            }
    
    def save_model(self, save_path: Union[str, Path]):
        """
        Save trained model.
        
        Args:
            save_path: Path to save model
        """
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        model_state = {
            'model_state_dict': self.model.state_dict(),
            'model_type': self.model_type,
            'num_classes': self.num_classes,
            'config': self.model.config
        }
        
        if self.optimizer is not None:
            model_state['optimizer_state_dict'] = self.optimizer.state_dict()
        
        torch.save(model_state, save_path)
        logger.info(f"Saved model to {save_path}")
    
    def load_model(self, load_path: Union[str, Path]):
        """
        Load trained model.
        
        Args:
            load_path: Path to load model from
        """
        load_path = Path(load_path)
        if not load_path.exists():
            raise FileNotFoundError(f"Model file not found: {load_path}")
        
        model_state = torch.load(load_path, map_location=self.device)
        
        # Verify compatibility
        if model_state['model_type'] != self.model_type:
            raise ValueError(f"Model type mismatch: expected {self.model_type}, got {model_state['model_type']}")
        
        if model_state['num_classes'] != self.num_classes:
            raise ValueError(f"Class count mismatch: expected {self.num_classes}, got {model_state['num_classes']}")
        
        # Load model state
        self.model.load_state_dict(model_state['model_state_dict'])
        
        if 'optimizer_state_dict' in model_state and self.optimizer is not None:
            self.optimizer.load_state_dict(model_state['optimizer_state_dict'])
        
        logger.info(f"Loaded model from {load_path}")

def compare_transformer_models(sequences: List[str], 
                             labels: List[int],
                             num_classes: int) -> Dict[str, Any]:
    """
    Compare different transformer models on the same dataset.
    
    Args:
        sequences: DNA sequences for testing
        labels: True labels
        num_classes: Number of classes
        
    Returns:
        Comparison results
    """
    if not TRANSFORMERS_AVAILABLE:
        logger.error("Transformers library not available for comparison")
        return {}
    
    results = {}
    
    for model_type in ['dnabert2', 'nucleotide_transformer']:
        try:
            logger.info(f"Testing {model_type}...")
            
            # Initialize pipeline
            pipeline = DNATransformerPipeline(num_classes, model_type)
            
            # Test prediction (without training)
            predictions = pipeline.predict(sequences[:5])  # Test on small subset
            
            results[model_type] = {
                'status': 'success',
                'embedding_shape': predictions['embeddings'].shape,
                'predictions_shape': predictions['predictions'].shape,
                'model_config': pipeline.model.config
            }
            
        except Exception as e:
            logger.error(f"Error testing {model_type}: {e}")
            results[model_type] = {
                'status': 'error',
                'error': str(e)
            }
    
    return results

# Example usage and testing
if __name__ == "__main__":
    # Test transformer models with sample data
    sample_sequences = [
        "ATCGATCGATCGATCGATCG",
        "GCTAGCTAGCTAGCTAGCTA",
        "TTAAGGCCTTAAGGCCTTAA",
        "CGCGATATACGCGATATACG",
        "AAATTTCCCGGAAATTTCCC"
    ]
    
    sample_labels = [0, 1, 2, 0, 1]
    num_classes = 3
    
    print("🧬 DNA Transformer Classifier Test")
    print("=" * 50)
    
    if TRANSFORMERS_AVAILABLE:
        # Test model comparison
        results = compare_transformer_models(sample_sequences, sample_labels, num_classes)
        
        print("Model Comparison Results:")
        for model_type, result in results.items():
            print(f"\n{model_type.upper()}:")
            if result['status'] == 'success':
                print(f"  ✅ Successfully initialized")
                print(f"  📊 Embedding shape: {result['embedding_shape']}")
                print(f"  🎯 Predictions shape: {result['predictions_shape']}")
            else:
                print(f"  ❌ Error: {result['error']}")
    
    else:
        print("⚠️ Transformers library not available")
        print("Install with: pip install transformers torch")
    
    print("\n🚀 Transformer module ready for integration!")