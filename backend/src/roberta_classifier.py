import pandas as pd
from transformers import pipeline
import re
import logging
from typing import Dict, List, Optional, Union, Any
import os
import numpy as np


logger = logging.getLogger(__name__)

def convert_numpy_types(obj: Any) -> Any:
    """Convert numpy types to standard Python types for JSON serialization."""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    else:
        return obj

class RoBERTaClassifier:
    """RoBERTa-based text classifier for spam/suspicious message detection."""
    
    def __init__(self):
        """Initialize the RoBERTa classifier."""
        try:
            self.classifier = pipeline("text-classification", model="mshenoda/roberta-spam")
            self.emoji_pattern = re.compile(
                "["
                "\U0001F600-\U0001F64F"  # emoticons
                "\U0001F300-\U0001F5FF"  # symbols & pictographs
                "\U0001F680-\U0001F6FF"  # transport & map symbols
                "\U0001F1E0-\U0001F1FF"  # flags
                "\U00002500-\U00002BEF"  # CJK characters
                "\U00002702-\U000027B0"
                "\U00002702-\U000027B0"
                "\U000024C2-\U0001F251"
                "\U0001f926-\U0001f937"
                "\U00010000-\U0010ffff"
                "\u2640-\u2642"
                "\u2600-\u2B55"
                "\u200d"
                "\u23cf"
                "\u23e9"
                "\u231a"
                "\ufe0f"
                "\u3030"
                "]+",
                flags=re.UNICODE
            )
            logger.info("RoBERTa classifier initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize RoBERTa classifier: {e}")
            raise
    
    def remove_emojis(self, text: str) -> str:
        """Remove emojis from text."""
        return self.emoji_pattern.sub(r'', text)
    
    def predict_single_message(self, message: str) -> Dict[str, Union[str, float]]:
        """
        Predict if a single message is suspicious or benign.
        
        Args:
            message: The message to classify
            
        Returns:
            Dictionary with prediction results
        """
        try:
            # Clean the message
            cleaned_message = self.remove_emojis(str(message))
            
            # Truncate to model's max length (512 tokens)
            truncated_message = cleaned_message[:512]
            
            # Get prediction
            result = self.classifier(truncated_message)[0]
            
            # Determine label
            is_suspicious = result['label'] == 'LABEL_1'
            label = 'suspicious' if is_suspicious else 'benign'
            confidence = float(result['score'])  # Convert to float
            
            return convert_numpy_types({
                "message": message,
                "cleaned_message": cleaned_message,
                "prediction": label,
                "confidence": confidence,
                "is_suspicious": bool(is_suspicious)  # Convert to bool
            })
            
        except Exception as e:
            logger.error(f"Error predicting single message: {e}")
            return {
                "message": message,
                "cleaned_message": str(message),
                "prediction": "unknown",
                "confidence": 0.0,
                "is_suspicious": False,
                "error": str(e)
            }
    
    def predict_batch_messages(self, messages: List[str]) -> List[Dict[str, Union[str, float]]]:
        """
        Predict classifications for a batch of messages.
        
        Args:
            messages: List of messages to classify
            
        Returns:
            List of prediction results
        """
        try:
            results = []
            for message in messages:
                result = self.predict_single_message(message)
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error predicting batch messages: {e}")
            return []
    
    def classify_csv_file(self, csv_file_path: str, output_path: Optional[str] = None) -> Dict[str, any]:
        """
        Classify messages from a CSV file.
        
        Args:
            csv_file_path: Path to the input CSV file
            output_path: Path to save the classified results (optional)
            
        Returns:
            Dictionary with classification results and statistics
        """
        try:
            # Read CSV file
            df = pd.read_csv(csv_file_path)
            df.columns = [col.strip().lower() for col in df.columns]
            
            # Ensure 'message' column exists
            if 'message' not in df.columns:
                raise ValueError("CSV file must contain a 'message' column")
            
            # Clean messages
            df['cleaned_message'] = df['message'].astype(str).apply(self.remove_emojis)
            
            # Predict labels
            predictions = []
            for message in df['cleaned_message']:
                result = self.predict_single_message(message)
                predictions.append(result)
            
            # Add predictions to dataframe
            df['prediction'] = [p['prediction'] for p in predictions]
            df['confidence'] = [float(p['confidence']) for p in predictions]
            df['is_suspicious'] = [bool(p['is_suspicious']) for p in predictions]
            
            # Calculate statistics
            total_messages = int(len(df))
            suspicious_count = int(df['is_suspicious'].sum())
            benign_count = int(total_messages - suspicious_count)
            suspicious_percentage = float((suspicious_count / total_messages) * 100) if total_messages > 0 else 0.0
            
            # Save results if output path provided
            if output_path:
                df.to_csv(output_path, index=False)
                logger.info(f"Results saved to '{output_path}'")
            
            return {
                "status": "success",
                "total_messages": total_messages,
                "suspicious_count": suspicious_count,
                "benign_count": benign_count,
                "suspicious_percentage": suspicious_percentage,
                "output_path": output_path,
                "predictions": convert_numpy_types(predictions),
                "dataframe": convert_numpy_types([dict(row) for row in df.to_dict('records')])
            }
            
        except Exception as e:
            logger.error(f"Error classifying CSV file: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def get_classification_summary(self, predictions: List[Dict]) -> Dict[str, any]:
        """
        Get a summary of classification results.
        
        Args:
            predictions: List of prediction results
            
        Returns:
            Summary statistics
        """
        try:
            total = int(len(predictions))  # Convert to int
            suspicious = int(sum(1 for p in predictions if p.get('is_suspicious', False)))  # Convert to int
            benign = int(total - suspicious)  # Convert to int
            
            avg_confidence = float(sum(p.get('confidence', 0) for p in predictions) / total) if total > 0 else 0.0  # Convert to float
            
            return convert_numpy_types({
                "total_messages": total,
                "suspicious_count": suspicious,
                "benign_count": benign,
                "suspicious_percentage": float((suspicious / total) * 100) if total > 0 else 0.0,  # Convert to float
                "average_confidence": avg_confidence
            })
            
        except Exception as e:
            logger.error(f"Error generating classification summary: {e}")
            return {
                "error": str(e)
            } 