import pandas as pd
import json
from collections import defaultdict
from typing import Set, Dict, List, Tuple
from datetime import datetime


class DataPreprocessor:
    """Handles data cleaning, normalization, and preparation."""
    
    @staticmethod
    def normalize_number(number: str) -> str:
        """Normalize phone numbers to consistent format."""
        number = str(number).strip().replace(" ", "")
        if number.startswith("+"):
            return number
        elif number.startswith("91") and len(number) == 12:
            return "+" + number
        elif number.startswith("0") and len(number) == 11:
            return "+91" + number[1:]
        elif len(number) == 10:
            return "+91" + number
        else:
            return number
    
    def load_and_preprocess_chat_data(self, csv_file: str) -> pd.DataFrame:
        """Load and preprocess chat data from CSV."""
        try:
            df = pd.read_csv(csv_file)
            df["mobile_number"] = df["mobile_number"].astype(str).apply(self.normalize_number)
            df["message"] = df["message"].astype(str).str.strip()
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            df = df.sort_values(by="timestamp")
            
            print(f"Loaded and preprocessed {len(df)} messages from {csv_file}")
            return df
            
        except Exception as e:
            print(f"Error loading chat data: {e}")
            return pd.DataFrame()
    
    def load_admin_info(self, group_info_file: str) -> Set[str]:
        """Load admin information from GroupInfo.json."""
        try:
            with open(group_info_file, "r") as f:
                group_info = json.load(f)
            
            admin_numbers = set()
            for participant in group_info.get("participants", []):
                number = self.normalize_number(participant.get("number", ""))
                if participant.get("is_admin") or participant.get("is_superadmin"):
                    admin_numbers.add(number)
            
            print(f"Loaded {len(admin_numbers)} admin numbers")
            return admin_numbers
            
        except Exception as e:
            print(f"Error loading admin info: {e}")
            return set()
    
    def group_messages_by_user(self, df: pd.DataFrame) -> Dict[str, List[Tuple]]:
        """Group messages by mobile number."""
        user_messages = defaultdict(list)
        for _, row in df.iterrows():
            ts = row["timestamp"]
            msg = row["message"]
            mobile = row["mobile_number"]
            user_messages[mobile].append((ts, msg))
        
        print(f"Grouped messages for {len(user_messages)} unique users")
        return dict(user_messages)
