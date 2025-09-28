import tensorflow as tf  # type: ignore
from tensorflow.keras.models import Sequential  # type: ignore
from tensorflow.keras.layers import Conv1D, MaxPooling1D, Flatten, Dense, Dropout  # type: ignore
from typing import Tuple, Any

def create_cnn_model(input_shape: Tuple[int, int], num_classes: int) -> Any:
    """
    Creates and returns a simple 1D CNN model for DNA sequence classification.

    Args:
        input_shape (tuple): The shape of the input data (e.g., (sequence_length, num_features)).
        num_classes (int): The number of taxonomic classes to predict.
    
    Returns:
        tf.keras.Model: The compiled Keras model.
    """
    model = Sequential([  # type: ignore
        # Shallow network design with a single convolutional layer
        Conv1D(filters=64, kernel_size=3, activation='relu', input_shape=input_shape),  # Reduced kernel size
        # A dropout layer to prevent overfitting by randomly dropping neurons during training
        Dropout(0.2),
        # Pooling layer to reduce dimensionality
        MaxPooling1D(pool_size=2),
        # Flatten the output to feed into the dense layers
        Flatten(),
        # A dense hidden layer for learning high-level features
        Dense(128, activation='relu'),
        # Output layer with a softmax activation for multi-class classification
        Dense(num_classes, activation='softmax')
    ])
    
    # Compile the model
    model.compile(optimizer='adam',  # type: ignore
                  loss='categorical_crossentropy',
                  metrics=['accuracy'])
    
    return model  # type: ignore

# --- Example Usage (for demonstration and testing) ---
if __name__ == "__main__":
    # In a real scenario, input_shape would be determined by your preprocessed data.
    # We'll use a placeholder for now.
    # The input shape is typically (length of k-mer vector, 1)
    
    # Let's assume a k-mer size of 6, leading to 4^6 possible unique k-mers.
    # Your input will be a vector of counts for each of these possible k-mers.
    # The size of this vector is 4^6 = 4096.
    
    # Number of taxonomic classes (e.g., phylum, class, order)
    # This number depends on your training data and the taxonomic level you want to classify.
    num_taxa_classes = 10 
    
    # Input shape: (number of features, 1) where 1 indicates a single channel.
    # For now, we will use a dummy number of features.
    input_features_size = 4096
    
    model = create_cnn_model(input_shape=(input_features_size, 1), num_classes=num_taxa_classes)
    
    print("✅ CNN Model created successfully!")
    model.summary()  # type: ignore
    
    # You can now save this model architecture to a file for later use.
    # For example, to save the entire model:
    # model.save('my_cnn_model.keras')
