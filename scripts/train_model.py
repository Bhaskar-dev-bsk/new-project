"""
ISL Sign Language Model Training Script.

Trains a CNN classifier on hand landmark features for Indian Sign Language recognition.
Requires a dataset of labeled landmark sequences in data/processed/.
"""

import os
import numpy as np

try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
except ImportError:
    print("TensorFlow required: pip install tensorflow")
    exit(1)

ISL_VOCABULARY = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
    "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
    "WATER", "HELP", "DOCTOR", "FOOD", "YES", "NO", "THANK_YOU",
    "PLEASE", "SORRY", "HELLO", "GOODBYE", "NEED", "WANT", "PAIN",
    "QUICK", "POLICE", "HUNGRY", "TIRED",
]

NUM_CLASSES = len(ISL_VOCABULARY)
INPUT_DIM = 21 * 3  # 21 landmarks × 3 coordinates


def build_model():
    model = models.Sequential([
        layers.Input(shape=(INPUT_DIM,)),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(128, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(64, activation="relu"),
        layers.Dense(NUM_CLASSES, activation="softmax"),
    ])
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def generate_synthetic_data(n_samples_per_class=50):
    """Generate synthetic training data for development."""
    X, y = [], []
    for class_idx in range(NUM_CLASSES):
        for _ in range(n_samples_per_class):
            features = np.random.randn(INPUT_DIM).astype(np.float32) + class_idx * 0.1
            X.append(features)
            y.append(class_idx)
    return np.array(X), np.array(y)


def main():
    print(f"Training ISL classifier for {NUM_CLASSES} signs...")

    X, y = generate_synthetic_data()
    split = int(len(X) * 0.8)
    X_train, X_val = X[:split], X[split:]
    y_train, y_val = y[:split], y[split:]

    model = build_model()
    model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=20,
        batch_size=32,
        verbose=1,
    )

    os.makedirs("models", exist_ok=True)
    model.save("models/isl_classifier.h5")
    print("Model saved to models/isl_classifier.h5")


if __name__ == "__main__":
    main()
