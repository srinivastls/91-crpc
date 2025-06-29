import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

from .data_converter import ChatDataConverter
from .data_preprocessor import DataPreprocessor
from .information_extractor import InformationExtractor
from .decoy_classifier import DecoyClassifier


class ChatAnalysisPipeline:
    """Main pipeline orchestrating the entire chat analysis process."""
    
    def __init__(self, input_chat: str, group_info: str):
        """Initialize pipeline with configuration."""
        load_dotenv()
        
        self.config = self._load_default_config(input_chat, group_info)
        
        self.converter = ChatDataConverter()
        self.preprocessor = DataPreprocessor()
        self.extractor = None
        self.classifier = None
        
        self._initialize_ai_components()
        print(f"Extractor available: {bool(self.extractor)}")
        print(f"Classifier available: {bool(self.classifier)}")
        
    def _load_default_config(self, input_chat: str, group_info: str) -> Dict[str, Any]:
        """Load default configuration from environment variables."""
        os.makedirs("output", exist_ok=True)
        return {
            "azure": {
                "endpoint": os.getenv("AZURE_OPENAI_ENDPOINT"),
                "api_key": os.getenv("AZURE_OPENAI_API_KEY"),
                "api_version": os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
                "deployment_name": os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
            },
            "files": {
                "input_chat": input_chat,
                "csv_output": "chat_log.csv",
                "group_info": group_info,
                "extraction_output": str(Path("output/extracted_info_azure.json").resolve()),
                "classification_output": str(Path("output/decoy_classification_azure.json").resolve())
            }
        }
    
    def _initialize_ai_components(self):
        """Initialize AI components with Azure credentials."""
        azure_config = self.config["azure"]
        
        if not all([azure_config["endpoint"], azure_config["api_key"]]):
            print("Warning: Azure OpenAI credentials not found. AI features will be disabled.")
            return
        
        try:
            self.extractor = InformationExtractor(
                azure_endpoint=azure_config["endpoint"],
                api_key=azure_config["api_key"],
                api_version=azure_config["api_version"],
                deployment_name=azure_config["deployment_name"]
            )
            
            self.classifier = DecoyClassifier(
                azure_endpoint=azure_config["endpoint"],
                api_key=azure_config["api_key"],
                api_version=azure_config["api_version"],
                deployment_name=azure_config["deployment_name"]
            )
            
            print("AI components initialized successfully")
            
        except Exception as e:
            print(f"Error initializing AI components: {e}")
    
    def run_full_pipeline(self, skip_conversion: bool = False) -> Dict[str, Any]:
        """Run the complete analysis pipeline."""
        
        results = {}
        files = self.config["files"]
        
        # Step 1: Convert chat data (optional)
        if not skip_conversion:
            print("\nStep 1: Converting chat data to CSV...")
            success = self.converter.convert_chat_to_csv(
                files["input_chat"], 
                files["csv_output"]
            )
            if not success:
                return {"error": "Failed to convert chat data"}
            results["conversion"] = "success"
        
        # Step 2: Preprocess data
        print("\nStep 2: Preprocessing data...")
        df = self.preprocessor.load_and_preprocess_chat_data(files["csv_output"])
        if df.empty:
            return {"error": "Failed to load chat data"}
        
        admin_numbers = self.preprocessor.load_admin_info(files["group_info"])
        user_messages = self.preprocessor.group_messages_by_user(df)
        
        results["preprocessing"] = {
            "total_messages": len(df),
            "unique_users": len(user_messages),
            "admin_count": len(admin_numbers)
        }
        
        # Step 3: Extract information (if AI available)
        if self.extractor:
            print("Extractor available:", bool(self.extractor))
            print("Classifier available:", bool(self.classifier))

            print("\nStep 3: Extracting structured information...")
            extracted_data = self.extractor.process_dataframe(df)
            
            with open(files["extraction_output"], "w", encoding="utf-8") as f:
                json.dump(extracted_data, f, indent=4, ensure_ascii=False)
            
            # Calculate extraction summary
            total_upi = sum(len(item["extracted"].get("upi_ids", [])) for item in extracted_data)
            total_emails = sum(len(item["extracted"].get("emails", [])) for item in extracted_data)
            total_bank = sum(len(item["extracted"].get("bank_accounts", [])) for item in extracted_data)
            
            results["extraction"] = {
                "messages_with_data": len(extracted_data),
                "upi_ids": total_upi,
                "emails": total_emails,
                "bank_accounts": total_bank,
                "output_file": files["extraction_output"]
            }
        
        # Step 4: Classify decoy agents (if AI available)
        if self.classifier:
            print("\nStep 4: Classifying potential decoy agents...")
            classifications = self.classifier.classify_all_users(user_messages, admin_numbers)
            
            with open(files["classification_output"], "w") as f:
                json.dump(classifications, f, indent=4)
            
            # Calculate classification summary
            decoy_count = sum(1 for v in classifications.values() if v == "decoy")
            admin_count = sum(1 for v in classifications.values() if v == "admin")
            regular_count = len(classifications) - decoy_count - admin_count
            
            results["classification"] = {
                "total_users": len(classifications),
                "decoys": decoy_count,
                "admins": admin_count,
                "regular_users": regular_count,
                "output_file": files["classification_output"]
            }
        
        return results
    
    def run_extraction_only(self) -> Dict[str, Any]:
        """Run only the information extraction part of the pipeline."""
        if not self.extractor:
            return {"error": "Information extractor not available"}
        
        files = self.config["files"]
        df = self.preprocessor.load_and_preprocess_chat_data(files["csv_output"])
        
        if df.empty:
            return {"error": "Failed to load chat data"}
        
        extracted_data = self.extractor.process_dataframe(df)
        
        with open(files["extraction_output"], "w", encoding="utf-8") as f:
            json.dump(extracted_data, f, indent=4, ensure_ascii=False)
        
        return {"extraction": {"messages_processed": len(df), "data_found": len(extracted_data)}}
    
    def run_classification_only(self) -> Dict[str, Any]:
        """Run only the decoy classification part of the pipeline."""
        if not self.classifier:
            return {"error": "Decoy classifier not available"}
        
        files = self.config["files"]
        df = self.preprocessor.load_and_preprocess_chat_data(files["csv_output"])
        admin_numbers = self.preprocessor.load_admin_info(files["group_info"])
        user_messages = self.preprocessor.group_messages_by_user(df)
        
        classifications = self.classifier.classify_all_users(user_messages, admin_numbers)
        
        with open(files["classification_output"], "w") as f:
            json.dump(classifications, f, indent=4)
        
        return {"classification": {"users_classified": len(classifications)}}


# main.py - Example usage
def main():
    """Example usage of the Chat Analysis Pipeline."""
    
    # Initialize pipeline
    pipeline = ChatAnalysisPipeline("GroupChat.txt", "GroupInfo.json")
    
    # Run full pipeline
    results = pipeline.run_full_pipeline()
    
    # Print summary
    print("\nPIPELINE SUMMARY")
    print("=" * 30)
    for step, data in results.items():
        if isinstance(data, dict):
            print(f"\n{step.upper()}:")
            for key, value in data.items():
                print(f"  {key}: {value}")
        else:
            print(f"{step}: {data}")

if __name__ == "__main__":
    main()