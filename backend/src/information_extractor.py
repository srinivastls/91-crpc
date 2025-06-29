import json
import re
import os
from typing import Dict, List, Any, Optional
from openai import AzureOpenAI
import pandas as pd


class InformationExtractor:
    """Extracts structured information from chat messages using Azure OpenAI."""
    
    def __init__(self, 
                 azure_endpoint: str,
                 api_key: str, 
                 api_version: str = "2024-02-15-preview",
                 deployment_name: str = "gpt-4o"):
        self.client = AzureOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version
        )
        self.deployment_name = deployment_name
    
    def _safe_json_extract(self, text: str) -> Optional[Dict[str, List[str]]]:
        """Extract the first valid JSON block from response."""
        try:
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except Exception as e:
            print(f"JSON parsing error: {e}")
        return None
    
    def _create_extraction_prompt(self, message: str) -> str:
        """Create the extraction prompt for the given message."""
        return f"""CRITICAL: You are a STRICT pattern matcher. DO NOT CREATE OR GUESS ANY DATA.

        ABSOLUTE RULES:
        - ONLY copy text that exists EXACTLY in the message
        - If you cannot find the EXACT pattern, use empty array []
        - NO creativity, NO assumptions, NO similar patterns
        - COPY EXACTLY what you see, nothing more

        WHEN TO EXTRACT:
        - UPI IDs: ONLY if message contains "sent to"/"paid to"/"transfer to"/"pay to"/"send to" AND pattern like "xxx@yyy"
        - Emails: ONLY if message is a scammer's message and contains a valid email pattern 
        - Bank accounts along with IFSC code: ONLY if message says "account" AND has 9-18 digit number
        - Links: ONLY if message contains a valid URL (http:// or https://)
        - Phone numbers: ONLY if message says "phone"/"call"/"number" AND has 10 digits
        - Social handles: ONLY @username (not email, not UPI)
        - Others: ONLY if message contains information that can help identify the user (like an ID proof number)

        RETURN ONLY THIS JSON FORMAT:
        {{
        "upi_ids": [],
        "emails": [],
        "bank_accounts": [],
        "links": [],
        "phone_numbers": [],
        "social_handles": [],
        "optional_info": []
        }}

        MESSAGE: "{message}"

        JSON OUTPUT:"""
    
    def extract_from_message(self, message: str) -> Optional[Dict[str, List[str]]]:
        """Extract information from a single message."""
        try:
            response = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "system", "content": "You are a strict information extraction tool. Return only valid JSON."},
                    {"role": "user", "content": self._create_extraction_prompt(message)}
                ],
                temperature=0,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            response_text = response.choices[0].message.content.strip()
            return self._safe_json_extract(response_text)
            
        except Exception as e:
            print(f"API Error: {e}")
            return None
    
    def process_dataframe(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Process DataFrame and extract information from all messages."""
        extracted_data = []
        total_messages = len(df)
        
        print(f"Processing {total_messages} messages for information extraction...")
        
        for idx, row in df.iterrows():
            mobile = row["mobile_number"]
            message = row["message"]
            timestamp = row.get("timestamp", "")
            
            if idx % 50 == 0:  # Progress indicator
                print(f"Progress: {idx+1}/{total_messages}")
            
            result = self.extract_from_message(message)
            
            if result and any(len(v) > 0 for v in result.values() if isinstance(v, list)):
                extracted_data.append({
                    "mobile_number": mobile,
                    "timestamp": str(timestamp),
                    "message": message,
                    "extracted": result
                })
        
        print(f"Found extractable data in {len(extracted_data)} messages")
        return extracted_data
