import numpy as np
from tensorflow.keras.utils import to_categorical  # type: ignore
from sklearn.model_selection import train_test_split  # type: ignore
from collections import Counter
import random
import sys
import os
from typing import Tuple, List, Any

# Add the src directory to Python path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models.cnn_classifier import create_cnn_model

# A simple function to simulate DNA sequences and their k-mers for training.
# In a real project, this would be replaced by a function that loads and processes
# your actual FASTQ files.
def generate_dummy_data(num_samples: int, seq_length: int, k_size: int, num_classes: int) -> Tuple[Any, Any]:
    """Generates dummy k-mer data and one-hot encoded labels."""
    sequences: List[str] = []
    labels: List[int] = []
    
    # Generate sequences for each class
    for class_id in range(num_classes):
        base_sequence = "A" * seq_length if class_id == 0 else "T" * seq_length
        for _ in range(num_samples // num_classes):
            # Create a sequence with some noise
            seq = list(base_sequence)
            for _ in range(3): # Add a few random mutations
                if seq_length > 0:  # Ensure we have a valid sequence length
                    seq[random.randint(0, seq_length - 1)] = random.choice("ACGT")
            sequences.append("".join(seq))
            labels.append(class_id)
            
    # Pad or truncate sequences to a consistent length
    sequences = [s[:seq_length].ljust(seq_length, 'N') for s in sequences]

    # Convert sequences to k-mer counts (simple representation for demonstration)
    all_kmers: List[Counter[str]] = []
    for seq in sequences:
        kmer_counts: Counter[str] = Counter()
        for i in range(len(seq) - k_size + 1):
            kmer_counts[seq[i:i+k_size]] += 1
        all_kmers.append(kmer_counts)
    
    # Create a consistent vocabulary of all possible k-mers
    kmer_vocab = {k: i for i, k in enumerate(sorted(all_kmers[0]))}  # type: ignore
    
    # Convert k-mer counts to numerical features
    features = np.zeros((len(all_kmers), len(kmer_vocab)), dtype=np.float32)
    for i, counts in enumerate(all_kmers):
        for kmer, count in counts.items():
            if kmer in kmer_vocab:
                features[i, kmer_vocab[kmer]] = count
    
    # Reshape features to fit the CNN input (samples, features, 1)
    features = features.reshape(features.shape[0], features.shape[1], 1)
    
    return features, np.array(labels)

# --- Main Training Script ---
if __name__ == "__main__":
    # --- 1. Generate or Load Data ---
    print("🚀 Generating dummy data...")
    num_samples = 2000  # Number of sequences for training
    seq_length = 50  # Increased length of each sequence
    k_size = 4      # Reduced k-mer size to get more variety
    num_taxa_classes = 2 # Let's start with 2 classes for a simple example
    
    X, y = generate_dummy_data(num_samples, seq_length, k_size, num_taxa_classes)
    
    # Convert labels to one-hot encoding for the model
    y_one_hot = to_categorical(y, num_classes=num_taxa_classes)  # type: ignore
    
    # Split data into training and validation sets
    X_train, X_val, y_train, y_val = train_test_split(X, y_one_hot, test_size=0.2, random_state=42)  # type: ignore
    
    print("✅ Data generation complete.")
    print(f"Training data shape: {X_train.shape}")  # type: ignore
    print(f"Validation data shape: {X_val.shape}")  # type: ignore
    
    # --- 2. Build the CNN Model ---
    print("\n🛠️ Building the CNN model...")
    input_shape = (X_train.shape[1], 1)  # type: ignore
    model = create_cnn_model(input_shape=input_shape, num_classes=num_taxa_classes)  # type: ignore
    model.summary()  # type: ignore
    
    # --- 3. Train the Model ---
    print("\n🔬 Training the model...")
    history = model.fit(  # type: ignore
        X_train, y_train,
        epochs=10,
        batch_size=32,
        validation_data=(X_val, y_val)
    )
    
    # --- 4. Evaluate and Save ---
    print("\n📊 Evaluating the model...")
    loss, accuracy = model.evaluate(X_val, y_val, verbose=0)  # type: ignore
    print(f"Final Validation Accuracy: {accuracy*100:.2f}%")
    
    # Save the trained model for future use
    model.save('trained_cnn_model.keras')  # type: ignore
    print("✅ Model saved as 'trained_cnn_model.keras'")
