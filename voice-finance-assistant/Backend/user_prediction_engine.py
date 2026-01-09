"""
ML-based User Input Prediction and Validation Engine

Stores user command patterns and predicts if new commands match the user's behavior.
Used to validate user identity and prevent unauthorized command execution.
"""

import os
import json
import numpy as np
from typing import Tuple, Optional, Dict, List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import IsolationForest
import pickle
import hashlib


PREDICTION_DIR = os.path.join(os.path.dirname(__file__), 'prediction_data')
os.makedirs(PREDICTION_DIR, exist_ok=True)


class UserPredictionModel:
    """
    ML model for storing and predicting user input patterns.
    
    - Stores text features (TF-IDF) for each user's commands
    - Uses Isolation Forest to detect anomalies (suspicious commands)
    - Compares new inputs against user's historical patterns
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.model_path = os.path.join(PREDICTION_DIR, f"{user_id}_model.pkl")
        self.history_path = os.path.join(PREDICTION_DIR, f"{user_id}_history.json")
        self.vectorizer_path = os.path.join(PREDICTION_DIR, f"{user_id}_vectorizer.pkl")
        
        self.commands_history: List[str] = []
        self.vectorizer = None
        self.model = None
        
        self._load_model()
    
    def _load_model(self):
        """Load existing model and history if available."""
        if os.path.exists(self.history_path):
            with open(self.history_path, 'r') as f:
                self.commands_history = json.load(f)
        
        if os.path.exists(self.vectorizer_path):
            with open(self.vectorizer_path, 'rb') as f:
                self.vectorizer = pickle.load(f)
        
        if os.path.exists(self.model_path):
            with open(self.model_path, 'rb') as f:
                self.model = pickle.load(f)
    
    def _save_model(self):
        """Save model, vectorizer, and history."""
        with open(self.history_path, 'w') as f:
            json.dump(self.commands_history, f)
        
        if self.vectorizer:
            with open(self.vectorizer_path, 'wb') as f:
                pickle.dump(self.vectorizer, f)
        
        if self.model:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
    
    def enroll_user_pattern(self, commands: List[str]) -> Dict:
        """
        Enroll user by storing initial command patterns.
        Called during user registration or initial setup.
        
        Args:
            commands: List of example commands from the user
        
        Returns:
            Dict with enrollment status and samples stored
        """
        if len(commands) < 3:
            return {
                "status": "failed",
                "message": "Need at least 3 sample commands for enrollment",
                "samples_stored": 0
            }
        
        # Store commands
        self.commands_history = [cmd.lower() for cmd in commands]
        
        # Train TF-IDF vectorizer
        self.vectorizer = TfidfVectorizer(
            max_features=100,
            lowercase=True,
            stop_words='english',
            ngram_range=(1, 2)
        )
        
        # Create feature vectors
        try:
            X = self.vectorizer.fit_transform(self.commands_history).toarray()
            
            # Train Isolation Forest for anomaly detection
            # contamination=0.1 means ~10% of commands considered anomalies
            self.model = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            self.model.fit(X)
            
            self._save_model()
            
            return {
                "status": "enrolled",
                "message": f"User pattern enrolled with {len(commands)} samples",
                "samples_stored": len(commands)
            }
        except Exception as e:
            return {
                "status": "failed",
                "message": f"Enrollment failed: {str(e)}",
                "samples_stored": 0
            }
    
    def add_command_to_history(self, command: str):
        """Add a verified command to user's history."""
        self.commands_history.append(command.lower())
        
        # Retrain model with new data (optional - for continuous learning)
        if len(self.commands_history) % 5 == 0:  # Retrain every 5 new commands
            self._retrain_model()
    
    def _retrain_model(self):
        """Retrain the model with all historical commands."""
        if len(self.commands_history) < 3 or not self.vectorizer:
            return
        
        try:
            X = self.vectorizer.fit_transform(self.commands_history).toarray()
            self.model = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            self.model.fit(X)
            self._save_model()
        except Exception as e:
            print(f"Retraining failed: {e}")
    
    def predict_user_match(self, new_command: str, threshold: float = 0.5) -> Tuple[bool, float, str]:
        """
        Predict if new command matches user's pattern.
        
        Args:
            new_command: New command text to verify
            threshold: Confidence threshold (0.0-1.0). Higher = stricter.
        
        Returns:
            Tuple of (is_valid, confidence_score, reason)
            - is_valid: True if command matches user pattern
            - confidence_score: 0.0-1.0 score of match
            - reason: Explanation of prediction
        """
        if not self.model or not self.vectorizer or len(self.commands_history) < 3:
            return False, 0.0, "User pattern not enrolled or insufficient data"
        
        try:
            new_command_lower = new_command.lower()
            
            # Vectorize the new command
            X_new = self.vectorizer.transform([new_command_lower]).toarray()
            
            # Get anomaly score (-1 for anomaly, 1 for normal)
            # and decision function (negative = anomaly, positive = normal)
            anomaly_pred = self.model.predict(X_new)[0]
            anomaly_score = self.model.decision_function(X_new)[0]
            
            # Convert to confidence (0-1 range)
            # Negative scores are anomalies; we need to convert to probability
            confidence = 1.0 / (1.0 + np.exp(-anomaly_score))  # Sigmoid function
            
            # Determine if valid based on anomaly detection
            is_valid = anomaly_pred == 1  # 1 = normal, -1 = anomaly
            is_valid = is_valid and confidence >= threshold
            
            if is_valid:
                reason = f"Command matches user pattern (confidence: {confidence:.2f})"
            else:
                reason = f"Command looks suspicious - doesn't match user pattern (anomaly score: {anomaly_score:.2f})"
            
            return is_valid, float(confidence), reason
        
        except Exception as e:
            return False, 0.0, f"Prediction error: {str(e)}"
    
    def get_user_signature(self) -> Dict:
        """Get user's command signature for display/debugging."""
        return {
            "user_id": self.user_id,
            "commands_stored": len(self.commands_history),
            "is_enrolled": self.model is not None,
            "sample_commands": self.commands_history[:5] if self.commands_history else []
        }
    
    def reset_user_data(self):
        """Reset all user prediction data."""
        self.commands_history = []
        self.model = None
        self.vectorizer = None
        
        for path in [self.model_path, self.history_path, self.vectorizer_path]:
            if os.path.exists(path):
                os.remove(path)


def get_or_create_prediction_model(user_id: str) -> UserPredictionModel:
    """Factory function to get or create a prediction model for a user."""
    return UserPredictionModel(user_id)
