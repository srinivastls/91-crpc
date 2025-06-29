from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
import json
from pathlib import Path
import logging
import uvicorn
from urllib.parse import unquote
from datetime import datetime
import tempfile
import pandas as pd
import numpy as np
from pathlib import Path

# Import the pipeline and chat service
from src.pipeline import ChatAnalysisPipeline
from src.chat_service import ChatService
from src.memberinit import ScammerDetectionAgent
from src.roberta_classifier import RoBERTaClassifier
from src.data_converter import ChatDataConverter
from src.aggregate_files import aggregate_files
from src.automated_email import run

# Import email automation modules
from src.email_generator import (
    generate_dot_email,
    generate_bank_email,
    generate_payment_email,
    generate_meta_email
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Chat Analysis API",
    description="API for running ChatAnalysisPipeline with information extraction, decoy classification, and automated email functionality",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
pipeline = None
chat_service = ChatService()

# Initialize member-initiated chat agent
member_chat_agent = ScammerDetectionAgent(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "https://chatbotaiap.openai.azure.com/"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY", "2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
)

# Initialize RoBERTa classifier
roberta_classifier = None
try:
    roberta_classifier = RoBERTaClassifier()
    logger.info("RoBERTa classifier initialized successfully")
except Exception as e:
    logger.warning(f"Failed to initialize RoBERTa classifier: {e}")
    roberta_classifier = None

# Email configuration
GMAIL_USER = "bhuvanoutlier@gmail.com"
GMAIL_PASS = "uhozuqzierqorvqu"
JSON_PATH = "scammer_profile.json"
ATTACHMENTS_DIR = "attachments"
os.makedirs(ATTACHMENTS_DIR, exist_ok=True)

# Load email configuration
with open("config.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

EMAIL_TARGETS = cfg["email_targets"]
RETRY_INTERVAL = cfg.get("retry_interval", 300)
TIMEOUT = cfg.get("timeout", 3600)
REMINDER_INTERVAL = cfg.get("reminder_interval", 300)

# Pydantic models for request/response
class PipelineInitRequest(BaseModel):
    input_chat: str = "GroupChat.txt"
    group_info: str = "GroupInfo.json"

class PipelineRunRequest(BaseModel):
    input_chat: Optional[str] = "GroupChat.txt"
    group_info: Optional[str] = "GroupInfo.json"
    skip_conversion: bool = False

class HealthResponse(BaseModel):
    status: str
    message: str

class PipelineResponse(BaseModel):
    status: str
    message: str
    results: Optional[Dict[str, Any]] = None
    extractor_available: Optional[bool] = None
    classifier_available: Optional[bool] = None

class PipelineStatusResponse(BaseModel):
    status: str
    message: Optional[str] = None
    extractor_available: Optional[bool] = None
    classifier_available: Optional[bool] = None
    config: Optional[Dict[str, str]] = None

class DecoyChatRequest(BaseModel):
    phone_number: str

class DecoyResponseRequest(BaseModel):
    phone_number: str
    response_message: str

class DecoyNumbersResponse(BaseModel):
    status: str
    decoy_numbers: List[str]
    count: int

class ChatResponse(BaseModel):
    status: str
    message: str
    chat_id: Optional[str] = None
    initial_message: Optional[str] = None
    ai_reply: Optional[str] = None
    current_step: Optional[int] = None
    chat_continuing: Optional[bool] = None

class MemberChatRequest(BaseModel):
    message: str

class MemberChatResponse(BaseModel):
    status: str
    message: str
    ai_response: Optional[str] = None
    person_type: Optional[str] = None
    confidence: Optional[float] = None
    extracted_info: Optional[Dict[str, str]] = None
    suspicious_indicators: Optional[List[str]] = None
    reasoning: Optional[str] = None
    conversation_length: Optional[int] = None

class MemberChatSummaryResponse(BaseModel):
    status: str
    message: str
    summary: Optional[Dict[str, Any]] = None

class RoBERTaSingleMessageRequest(BaseModel):
    message: str

class RoBERTaBatchMessagesRequest(BaseModel):
    messages: List[str]

class RoBERTaCSVRequest(BaseModel):
    csv_file_path: str
    output_path: Optional[str] = None

class RoBERTaResponse(BaseModel):
    status: str
    message: str
    results: Optional[Dict[str, Any]] = None
    predictions: Optional[List[Dict[str, Any]]] = None
    summary: Optional[Dict[str, Any]] = None

class GroupChatClassificationRequest(BaseModel):
    group_chat_file: str = "GroupChat.txt"
    suspicious_threshold: Optional[float] = 0.3  # Percentage of suspicious messages to consider group suspicious

class GroupChatClassificationResponse(BaseModel):
    status: str
    message: str
    group_suspicious: bool
    suspicious_percentage: float
    total_messages: int
    suspicious_count: int
    benign_count: int
    threshold_used: float
    results: Optional[Dict[str, Any]] = None

# Email automation models
class EmailProfileRequest(BaseModel):
    profile_data: Dict[str, Any]

class EmailTargetRequest(BaseModel):
    target_type: str  # "dot", "bank", "payment", "meta"
    profile_data: Optional[Dict[str, Any]] = None

class EmailStatusRequest(BaseModel):
    target_type: str

class EmailResponse(BaseModel):
    status: str
    message: str
    subject: Optional[str] = None
    body: Optional[str] = None
    recipient: Optional[str] = None
    message_id: Optional[str] = None
    sent: Optional[bool] = None

class EmailValidationResponse(BaseModel):
    status: str
    message: str
    warnings: List[str]
    available_targets: List[str]
    is_valid: bool

class EmailReminderRequest(BaseModel):
    target_type: str
    is_final: bool = False

class AggregatedDataInsertRequest(BaseModel):
    aggregated_file_path: str = "output/aggregated_extracted_info.json"
    investigation_metadata: Optional[Dict[str, str]] = None

class AggregatedDataInsertResponse(BaseModel):
    status: str
    message: str
    phone_numbers_processed: List[str]
    profile_created: bool
    available_targets: List[str]

# Email utility functions
def make_json_serializable(obj):
    """Convert numpy types and other non-serializable objects to standard Python types"""
    if isinstance(obj, (datetime, pd.Timestamp)):
        return obj.isoformat()
    if isinstance(obj, (pd.Timestamp, np.datetime64)):
        return str(obj)
    if isinstance(obj, (np.int64, np.int32, np.int16)):
        return int(obj)
    if isinstance(obj, (np.float64, np.float32)):
        return float(obj)
    if isinstance(obj, dict):
        return {k: make_json_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [make_json_serializable(x) for x in obj]
    return obj

def load_profile():
    """Load profile from JSON file"""
    try:
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            profile = json.load(f)
        return profile
    except FileNotFoundError:
        return {}

def get_primary_profile(profile_data):
    """Get the primary profile (first profile with all details) from the list"""
    if isinstance(profile_data, list) and len(profile_data) > 0:
        # New list structure (data.json format)
        first_item = profile_data[0]
        if isinstance(first_item, dict) and 'scammer_profile' in first_item:
            return first_item['scammer_profile']
    elif isinstance(profile_data, dict):
        if 'scammer_profiles' in profile_data:
            # Old list structure
            profiles = profile_data.get('scammer_profiles', [])
            if profiles:
                return profiles[0]  # Return first profile (primary)
        else:
            # Old single profile structure
            return profile_data
    return {}

def get_all_profiles(profile_data):
    """Get all profiles from the data"""
    if isinstance(profile_data, list):
        # New list structure (data.json format)
        profiles = []
        for item in profile_data:
            if isinstance(item, dict) and 'scammer_profile' in item:
                profiles.append(item['scammer_profile'])
        return profiles
    elif isinstance(profile_data, dict):
        if 'scammer_profiles' in profile_data:
            # Old list structure
            return profile_data.get('scammer_profiles', [])
        else:
            # Old single profile structure
            return [profile_data]
    return []

def save_profile(profile):
    """Save profile to JSON file"""
    serializable_profile = make_json_serializable(profile)
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(serializable_profile, f, indent=4, ensure_ascii=False)

def mark_sent(profile, key):
    """Mark email as sent for a specific target"""
    if 'email_status' not in profile:
        profile['email_status'] = {}
    profile['email_status'][f"sent_to_{key}"] = True
    save_profile(profile)

def is_sent(profile, key):
    """Check if email was sent to a specific target"""
    return profile.get('email_status', {}).get(f"sent_to_{key}", False)

def save_message_id(profile, key, message_id):
    """Save message ID for a specific target"""
    if 'email_status' not in profile:
        profile['email_status'] = {}
    if 'message_ids' not in profile['email_status']:
        profile['email_status']['message_ids'] = {}
    profile['email_status']['message_ids'][key] = message_id
    save_profile(profile)

def get_message_id(profile, key):
    """Get message ID for a specific target"""
    return profile.get('email_status', {}).get('message_ids', {}).get(key)

def validate_profile_data(profile):
    """Validate that profile has required data for each target type"""
    warnings = []
    available_targets = []
    
    # Check DOT requirements - look for phone numbers in telecom section
    primary_phone = profile.get('telecom', {}).get('primary_phone', {}).get('phone_number', '')
    multisim_phones = [phone.get('phone_number', '') for phone in profile.get('telecom', {}).get('multisim_check', [])]
    all_phones = [primary_phone] + multisim_phones if primary_phone else multisim_phones
    
    if all_phones and any(phone for phone in all_phones):
        available_targets.extend(['dot', 'meta'])
    else:
        warnings.append("DOT: No mobile numbers found in telecom section")
        warnings.append("META: No mobile numbers found for social media investigation")
    
    # Check Bank requirements - look for bank accounts in banking section
    primary_account = profile.get('banking', {}).get('primary_account', {})
    cross_linked_accounts = profile.get('banking', {}).get('cross_linked_accounts', [])
    all_accounts = [primary_account] + cross_linked_accounts if primary_account.get('account_number') else cross_linked_accounts
    
    if all_accounts and any(account.get('account_number') for account in all_accounts):
        available_targets.append('bank')
    else:
        warnings.append("BANK: No bank accounts found in banking section")
    
    # Check Payment requirements - look for UPI IDs in upi_merchant section
    primary_merchant = profile.get('upi_merchant', {}).get('primary_merchant', {})
    multiple_services = profile.get('upi_merchant', {}).get('multiple_upi_services', [])
    all_upi_ids = [primary_merchant.get('upi_id')] + [service.get('upi_id') for service in multiple_services]
    all_upi_ids = [upi for upi in all_upi_ids if upi]
    
    if all_upi_ids:
        available_targets.append('payment')
    else:
        warnings.append("PAYMENT: No UPI IDs found in upi_merchant section")
    
    return warnings, available_targets

def send_email(subject: str, body: str, recipient: str, in_reply_to: str = None) -> str:
    """Send email using SMTP"""
    from email.message import EmailMessage
    import smtplib
    
    msg = EmailMessage()
    msg['From'] = GMAIL_USER
    msg['To'] = recipient
    msg['Subject'] = subject
    msg.set_content(body)
    if in_reply_to:
        msg['In-Reply-To'] = in_reply_to
        msg['References'] = in_reply_to
    
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(GMAIL_USER, GMAIL_PASS)
        smtp.send_message(msg)
    
    return msg['Message-ID']

def initialize_pipeline(input_chat: str = "GroupChat.txt", group_info: str = "GroupInfo.json"):
    """Initialize the ChatAnalysisPipeline with default or custom files."""
    global pipeline
    try:
        pipeline = ChatAnalysisPipeline(input_chat, group_info)
        return True
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {e}")
        return False

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        message="Chat Analysis API is running"
    )

@app.post("/api/pipeline/initialize", response_model=PipelineResponse)
async def initialize_pipeline_endpoint(request: PipelineInitRequest):
    """Initialize the pipeline with custom file paths."""
    try:
        success = initialize_pipeline(request.input_chat, request.group_info)
        
        if success:
            return PipelineResponse(
                status="success",
                message="Pipeline initialized successfully",
                extractor_available=bool(pipeline.extractor),
                classifier_available=bool(pipeline.classifier)
            )
        else:
            raise HTTPException(status_code=500, detail="Failed to initialize pipeline")
            
    except Exception as e:
        logger.error(f"Error in initialize endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/pipeline/run", response_model=PipelineResponse)
async def run_full_pipeline(request: PipelineRunRequest):
    """Run the complete analysis pipeline."""
    try:
        global pipeline
        
        # Initialize pipeline if not already done
        if pipeline is None:
            if not initialize_pipeline(request.input_chat, request.group_info):
                raise HTTPException(status_code=500, detail="Failed to initialize pipeline")
        
        # Run the full pipeline
        results = pipeline.run_full_pipeline(skip_conversion=request.skip_conversion)
        
        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        return PipelineResponse(
            status="success",
            message="Pipeline completed successfully",
            results=results
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in run pipeline endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/pipeline/extract", response_model=PipelineResponse)
async def run_extraction_only(request: PipelineRunRequest):
    """Run only the information extraction part of the pipeline."""
    try:
        global pipeline
        
        # Initialize pipeline if not already done
        if pipeline is None:
            if not initialize_pipeline(request.input_chat, request.group_info):
                raise HTTPException(status_code=500, detail="Failed to initialize pipeline")
        
        # Run extraction only
        results = pipeline.run_extraction_only()
        
        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        return PipelineResponse(
            status="success",
            message="Extraction completed successfully",
            results=results
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in extraction endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/pipeline/classify", response_model=PipelineResponse)
async def run_classification_only(request: PipelineRunRequest):
    """Run only the decoy classification part of the pipeline."""
    try:
        global pipeline
        
        # Initialize pipeline if not already done
        if pipeline is None:
            if not initialize_pipeline(request.input_chat, request.group_info):
                raise HTTPException(status_code=500, detail="Failed to initialize pipeline")
        
        # Run classification only
        results = pipeline.run_classification_only()
        
        # Always include the first file
        input_files = ["output/extracted_info_azure.json"]

        # Conditionally add the aggregated file if it exists
        aggregated_file = Path("output/aggregated_extracted_info.json")
        if aggregated_file.is_file():
            input_files.append(str(aggregated_file))
            
        classification_file = "output/decoy_classification_azure.json"
        output_file = "output/aggregated_extracted_info.json"

        result = aggregate_files(
            input_files=input_files,
            output_file=output_file,
            classification_file=classification_file
        )

        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        return PipelineResponse(
            status="success",
            message="Classification completed successfully",
            results=results
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in classification endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/pipeline/status", response_model=PipelineStatusResponse)
async def get_pipeline_status():
    """Get the current status of the pipeline."""
    global pipeline
    
    if pipeline is None:
        return PipelineStatusResponse(
            status="not_initialized",
            message="Pipeline has not been initialized"
        )
    
    return PipelineStatusResponse(
        status="initialized",
        extractor_available=bool(pipeline.extractor),
        classifier_available=bool(pipeline.classifier),
        config={
            "input_chat": pipeline.config["files"]["input_chat"],
            "group_info": pipeline.config["files"]["group_info"],
            "csv_output": pipeline.config["files"]["csv_output"],
            "extraction_output": pipeline.config["files"]["extraction_output"],
            "classification_output": pipeline.config["files"]["classification_output"]
        }
    )

@app.post("/api/files/upload")
async def upload_files(
    chat_file: UploadFile = File(..., description="Chat file (GroupChat.txt)"),
    group_info_file: UploadFile = File(..., description="Group info file (GroupInfo.json)")
):
    """Upload chat and group info files."""
    try:
        # Save files
        chat_filename = "GroupChat.txt"
        group_info_filename = "GroupInfo.json"
        
        with open(chat_filename, "wb") as f:
            content = await chat_file.read()
            f.write(content)
        
        with open(group_info_filename, "wb") as f:
            content = await group_info_file.read()
            f.write(content)
        
        # Initialize pipeline with uploaded files
        success = initialize_pipeline(chat_filename, group_info_filename)
        
        if success:
            return {
                "status": "success",
                "message": "Files uploaded and pipeline initialized successfully",
                "chat_file": chat_filename,
                "group_info_file": group_info_filename
            }
        else:
            raise HTTPException(
                status_code=500, 
                detail="Files uploaded but failed to initialize pipeline"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in file upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/results/extraction")
async def get_extraction_results():
    """Get the latest extraction results."""
    try:
        extraction_file = "output/extracted_info_azure.json"
        
        if not os.path.exists(extraction_file):
            raise HTTPException(
                status_code=404, 
                detail="Extraction results not found"
            )
        
        with open(extraction_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
        
        return {
            "status": "success",
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading extraction results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/results/classification")
async def get_classification_results():
    """Get the latest classification results."""
    try:
        classification_file = "output/decoy_classification_azure.json"
        
        if not os.path.exists(classification_file):
            raise HTTPException(
                status_code=404, 
                detail="Classification results not found"
            )
        
        with open(classification_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
        
        return {
            "status": "success",
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading classification results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/decoy-numbers", response_model=DecoyNumbersResponse)
async def get_decoy_numbers():
    """Extract and return all phone numbers classified as decoys."""
    try:
        decoy_numbers = chat_service.extract_decoy_numbers()
        
        return DecoyNumbersResponse(
            status="success",
            decoy_numbers=decoy_numbers,
            count=len(decoy_numbers)
        )
        
    except Exception as e:
        logger.error(f"Error extracting decoy numbers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat/start", response_model=ChatResponse)
async def start_decoy_chat(request: DecoyChatRequest):
    """Start a chat session with a decoy phone number."""
    try:
        result = chat_service.start_chat_with_decoy(request.phone_number)
        
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        
        return ChatResponse(
            status=result["status"],
            message=result["message"],
            chat_id=result.get("chat_id"),
            initial_message=result.get("initial_message")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting decoy chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat/respond", response_model=ChatResponse)
async def process_decoy_response(request: DecoyResponseRequest):
    """Process a response from a decoy and generate AI reply."""
    try:
        result = chat_service.process_decoy_response(
            request.phone_number, 
            request.response_message
        )
        
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        
        return ChatResponse(
            status=result["status"],
            message=result["message"],
            ai_reply=result.get("ai_reply"),
            current_step=result.get("current_step"),
            chat_continuing=result.get("chat_continuing")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing decoy response: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/status/{phone_number}")
async def get_chat_status(phone_number: str):
    """Get current status of a chat session."""
    try:
        # Decode URL-encoded phone number
        decoded_phone = unquote(phone_number)
        logger.info(f"Getting chat status for phone: {phone_number} (decoded: {decoded_phone})")
        
        result = chat_service.get_chat_status(decoded_phone)
        
        if result["status"] == "not_found":
            raise HTTPException(status_code=404, detail=result["message"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/history/{phone_number}")
async def get_chat_history(phone_number: str):
    """Get chat history for a phone number."""
    try:
        # Decode URL-encoded phone number
        decoded_phone = unquote(phone_number)
        logger.info(f"Getting chat history for phone: {phone_number} (decoded: {decoded_phone})")
        
        result = chat_service.get_chat_history(decoded_phone)
        
        if result["status"] == "not_found":
            raise HTTPException(status_code=404, detail=result["message"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/active")
async def get_all_active_chats():
    """Get all active chat sessions."""
    try:
        return chat_service.get_all_active_chats()
        
    except Exception as e:
        logger.error(f"Error getting active chats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat/end/{phone_number}")
async def end_chat(phone_number: str):
    """End an active chat session."""
    try:
        # Decode URL-encoded phone number
        decoded_phone = unquote(phone_number)
        logger.info(f"Ending chat for phone: {phone_number} (decoded: {decoded_phone})")
        
        result = chat_service.end_chat(decoded_phone)
        
        if result["status"] == "error":
            raise HTTPException(status_code=404, detail=result["message"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ending chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat/start-all-decoys")
async def start_chats_with_all_decoys():
    """Start chat sessions with all identified decoy numbers."""
    try:
        decoy_numbers = chat_service.extract_decoy_numbers()
        
        if not decoy_numbers:
            return {
                "status": "no_decoys",
                "message": "No decoy numbers found in classification results",
                "started_chats": [],
                "failed_chats": []
            }
        
        started_chats = []
        failed_chats = []
        
        for phone_number in decoy_numbers:
            result = chat_service.start_chat_with_decoy(phone_number)
            
            if result["status"] == "started":
                started_chats.append({
                    "phone_number": phone_number,
                    "chat_id": result["chat_id"],
                    "initial_message": result["initial_message"]
                })
            else:
                failed_chats.append({
                    "phone_number": phone_number,
                    "error": result["message"]
                })
        
        return {
            "status": "success",
            "message": f"Started {len(started_chats)} chats, {len(failed_chats)} failed",
            "total_decoys": len(decoy_numbers),
            "started_chats": started_chats,
            "failed_chats": failed_chats
        }
        
    except Exception as e:
        logger.error(f"Error starting chats with all decoys: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Member-initiated chat endpoints
@app.post("/api/member-chat/message", response_model=MemberChatResponse)
async def process_member_message(request: MemberChatRequest):
    """Process a message from a user in the member-initiated conversation."""
    try:
        global member_chat_agent
        
        # Process the message
        result = member_chat_agent.process_message(request.message)
        
        return MemberChatResponse(
            status="success",
            message="Message processed successfully",
            ai_response=result["response"],
            person_type=result["person_type"],
            confidence=result["confidence"],
            extracted_info=result["extracted_info"],
            suspicious_indicators=result["suspicious_indicators"],
            reasoning=result["reasoning"],
            conversation_length=result["conversation_length"]
        )
        
    except Exception as e:
        logger.error(f"Error processing member message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/member-chat/summary", response_model=MemberChatSummaryResponse)
async def get_member_chat_summary():
    """Get a summary of the current member-initiated conversation."""
    try:
        global member_chat_agent
        
        # Get the summary
        summary = member_chat_agent.get_summary()
        
        return MemberChatSummaryResponse(
            status="success",
            message="Summary retrieved successfully",
            summary=summary
        )
        
    except Exception as e:
        logger.error(f"Error getting member chat summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/member-chat/reset")
async def reset_member_chat():
    """Reset the member-initiated conversation."""
    try:
        global member_chat_agent
        
        # Create a new agent instance to reset the conversation
        member_chat_agent = ScammerDetectionAgent(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "https://chatbotaiap.openai.azure.com/"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY", "2qi6N6omcDISWZB7vEUILP11JhlujNOrWFB9MyGTJuJjI5A0hmNBJQQJ99BFAC77bzfXJ3w3AAABACOGI5JI"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
        )
        
        return {
            "status": "success",
            "message": "Member-initiated chat reset successfully"
        }
        
    except Exception as e:
        logger.error(f"Error resetting member chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# RoBERTa Classifier endpoints
@app.post("/api/roberta/single-message", response_model=RoBERTaResponse)
async def classify_single_message(request: RoBERTaSingleMessageRequest):
    """Classify a single message using RoBERTa."""
    try:
        global roberta_classifier
        
        if roberta_classifier is None:
            raise HTTPException(status_code=503, detail="RoBERTa classifier not available")
        
        result = roberta_classifier.predict_single_message(request.message)
        
        return RoBERTaResponse(
            status="success",
            message="Message classified successfully",
            results=result,
            predictions=[result]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error classifying single message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/roberta/batch-messages", response_model=RoBERTaResponse)
async def classify_batch_messages(request: RoBERTaBatchMessagesRequest):
    """Classify multiple messages using RoBERTa."""
    try:
        global roberta_classifier
        
        if roberta_classifier is None:
            raise HTTPException(status_code=503, detail="RoBERTa classifier not available")
        
        predictions = roberta_classifier.predict_batch_messages(request.messages)
        summary = roberta_classifier.get_classification_summary(predictions)
        
        return RoBERTaResponse(
            status="success",
            message=f"Batch classification completed for {len(request.messages)} messages",
            predictions=predictions,
            summary=summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error classifying batch messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/roberta/csv-file", response_model=RoBERTaResponse)
async def classify_csv_file(request: RoBERTaCSVRequest):
    """Classify messages from a CSV file using RoBERTa."""
    try:
        global roberta_classifier
        
        if roberta_classifier is None:
            raise HTTPException(status_code=503, detail="RoBERTa classifier not available")
        
        # Check if file exists
        if not os.path.exists(request.csv_file_path):
            raise HTTPException(status_code=404, detail=f"CSV file not found: {request.csv_file_path}")
        
        result = roberta_classifier.classify_csv_file(
            request.csv_file_path, 
            request.output_path
        )
        
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["error"])
        
        return RoBERTaResponse(
            status="success",
            message="CSV file classified successfully",
            results=result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error classifying CSV file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/roberta/status")
async def get_roberta_status():
    """Get the status of the RoBERTa classifier."""
    try:
        global roberta_classifier
        
        return {
            "status": "available" if roberta_classifier is not None else "unavailable",
            "message": "RoBERTa classifier is ready" if roberta_classifier is not None else "RoBERTa classifier failed to initialize",
            "model": "mshenoda/roberta-spam" if roberta_classifier is not None else None
        }
        
    except Exception as e:
        logger.error(f"Error getting RoBERTa status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Group Chat Classification endpoint
@app.post("/api/roberta/classify-group-chat", response_model=GroupChatClassificationResponse)
async def classify_group_chat(request: GroupChatClassificationRequest):
    """Classify a group chat file and determine if the group is suspicious."""
    try:
        global roberta_classifier
        
        if roberta_classifier is None:
            raise HTTPException(status_code=503, detail="RoBERTa classifier not available")
        
        # Check if group chat file exists
        if not os.path.exists(request.group_chat_file):
            raise HTTPException(status_code=404, detail=f"Group chat file not found: {request.group_chat_file}")
        
        # Convert group chat to CSV
        converter = ChatDataConverter()
        temp_csv_path = f"temp_group_chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        try:
            # Convert the group chat file to CSV
            conversion_success = converter.convert_chat_to_csv(request.group_chat_file, temp_csv_path)
            
            if not conversion_success:
                raise HTTPException(status_code=500, detail="Failed to convert group chat file to CSV")
            
            # Classify the CSV file
            classification_result = roberta_classifier.classify_csv_file(temp_csv_path)
            
            if classification_result["status"] == "error":
                raise HTTPException(status_code=500, detail=classification_result["error"])
            
            # Determine if group is suspicious
            suspicious_percentage = classification_result["suspicious_percentage"]
            threshold = request.suspicious_threshold or 0.3
            group_suspicious = suspicious_percentage >= (threshold * 100)
            
            # Prepare response
            response_data = {
                "status": "success",
                "message": f"Group chat classified successfully. Group is {'SUSPICIOUS' if group_suspicious else 'BENIGN'}.",
                "group_suspicious": group_suspicious,
                "suspicious_percentage": suspicious_percentage,
                "total_messages": classification_result["total_messages"],
                "suspicious_count": classification_result["suspicious_count"],
                "benign_count": classification_result["benign_count"],
                "threshold_used": threshold,
                "results": classification_result
            }
            
            return GroupChatClassificationResponse(**response_data)
            
        finally:
            # Clean up temporary CSV file
            if os.path.exists(temp_csv_path):
                os.remove(temp_csv_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error classifying group chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Email automation endpoints
@app.post("/api/email/save-profile", response_model=EmailResponse)
async def save_email_profile(request: EmailProfileRequest):
    """Save profile data for email automation."""
    try:
        profile = request.profile_data
        save_profile(profile)
        
        # Validate the profile data
        warnings, available_targets = validate_profile_data(profile)
        
        return EmailResponse(
            status="success",
            message=f"Profile saved successfully. Available targets: {', '.join(available_targets)}",
            sent=False
        )
    except Exception as e:
        logger.error(f"Error saving email profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/send", response_model=EmailResponse)
async def send_email_to_target(request: EmailTargetRequest):
    """Send email to a specific target type."""
    try:
        target_type = request.target_type.lower()
        if target_type not in EMAIL_TARGETS:
            raise HTTPException(status_code=400, detail=f"Invalid target type. Must be one of: {list(EMAIL_TARGETS.keys())}")
        
        # Load profile or use provided profile data
        if request.profile_data:
            profile = request.profile_data
        else:
            profile = load_profile()
        
        if not profile:
            raise HTTPException(status_code=400, detail="No profile data available. Please save profile first.")
        
        # Get the primary profile (first profile with all details)
        primary_profile = get_primary_profile(profile)
        if not primary_profile:
            raise HTTPException(status_code=400, detail="No primary profile found. Please insert aggregated data first.")
        
        # Convert scammer_profile format to email format if needed
        if 'telecom' in primary_profile:  # This is scammer_profile format
            primary_profile = convert_scammer_profile_to_email_format(primary_profile)
        
        # Generate email content based on target type
        generators = {
            "dot": generate_dot_email,
            "bank": generate_bank_email,
            "payment": generate_payment_email,
            "meta": generate_meta_email
        }
        
        if target_type not in generators:
            raise HTTPException(status_code=400, detail=f"Invalid target type: {target_type}")
        
        subject, body = generators[target_type](primary_profile)
        recipient = EMAIL_TARGETS[target_type]
        
        # Send the email
        message_id = send_email(subject, body, recipient)
        
        # Mark as sent and save message ID
        mark_sent(profile, target_type)
        save_message_id(profile, target_type, message_id)
        
        return EmailResponse(
            status="success",
            message=f"Email sent successfully to {target_type}",
            subject=subject,
            body=body,
            recipient=recipient,
            message_id=message_id,
            sent=True
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending email to target: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/send-all", response_model=EmailResponse)
async def send_emails_to_all_targets(request: EmailProfileRequest):
    """Send emails to all available targets based on profile data."""
    try:
        profile = request.profile_data
        save_profile(profile)
        
        # Get the primary profile (first profile with all details)
        primary_profile = get_primary_profile(profile)
        if not primary_profile:
            raise HTTPException(status_code=400, detail="No primary profile found. Please insert aggregated data first.")
        
        # Convert scammer_profile format to email format if needed
        if 'telecom' in primary_profile:  # This is scammer_profile format
            primary_profile = convert_scammer_profile_to_email_format(primary_profile)
        
        # Validate profile and get available targets
        warnings, available_targets = validate_profile_data(primary_profile)
        
        if not available_targets:
            raise HTTPException(status_code=400, detail="No valid targets found. Please check your profile data.")
        
        sent_emails = []
        failed_emails = []
        
        # Send emails to all available targets
        for target in available_targets:
            try:
                if is_sent(profile, target):
                    continue  # Skip if already sent
                
                generators = {
                    "dot": generate_dot_email,
                    "bank": generate_bank_email,
                    "payment": generate_payment_email,
                    "meta": generate_meta_email
                }
                
                subject, body = generators[target](primary_profile)
                recipient = EMAIL_TARGETS[target]
                message_id = send_email(subject, body, recipient)
                
                # Mark as sent and save message ID
                mark_sent(profile, target)
                save_message_id(profile, target, message_id)
                
                sent_emails.append({
                    "target": target,
                    "recipient": recipient,
                    "message_id": message_id
                })
                
            except Exception as e:
                failed_emails.append({
                    "target": target,
                    "error": str(e)
                })
        
        return EmailResponse(
            status="success",
            message=f"Sent {len(sent_emails)} emails successfully. Failed: {len(failed_emails)}",
            sent=len(sent_emails) > 0
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending emails to all targets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/status/{target_type}")
async def get_email_status(target_type: str):
    """Get email status for a specific target type."""
    try:
        if target_type not in EMAIL_TARGETS:
            raise HTTPException(status_code=400, detail=f"Invalid target type. Must be one of: {list(EMAIL_TARGETS.keys())}")
        
        profile = load_profile()
        sent = is_sent(profile, target_type)
        message_id = get_message_id(profile, target_type)
        
        return {
            "status": "success",
            "target_type": target_type,
            "sent": sent,
            "message_id": message_id,
            "recipient": EMAIL_TARGETS[target_type]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting email status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/validate", response_model=EmailValidationResponse)
async def validate_email_profile(request: EmailProfileRequest):
    """Validate profile data for email automation."""
    try:
        warnings, available_targets = validate_profile_data(request.profile_data)
        
        return EmailValidationResponse(
            status="success",
            message="Profile validation completed",
            warnings=warnings,
            available_targets=available_targets,
            is_valid=len(warnings) == 0
        )
    except Exception as e:
        logger.error(f"Error validating email profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/reminder", response_model=EmailResponse)
async def send_email_reminder(request: EmailReminderRequest):
    """Send a reminder email to a specific target."""
    try:
        target_type = request.target_type.lower()
        if target_type not in EMAIL_TARGETS:
            raise HTTPException(status_code=400, detail=f"Invalid target type. Must be one of: {list(EMAIL_TARGETS.keys())}")
        
        profile = load_profile()
        if not profile:
            raise HTTPException(status_code=400, detail="No profile data available. Please save profile first.")
        
        # Get the primary profile (first profile with all details)
        primary_profile = get_primary_profile(profile)
        if not primary_profile:
            raise HTTPException(status_code=400, detail="No primary profile found. Please insert aggregated data first.")
        
        # Convert scammer_profile format to email format if needed
        if 'telecom' in primary_profile:  # This is scammer_profile format
            primary_profile = convert_scammer_profile_to_email_format(primary_profile)
        
        # Check if original email was sent
        if not is_sent(profile, target_type):
            raise HTTPException(status_code=400, detail=f"No original email sent to {target_type}. Send original email first.")
        
        # Get original message ID for threading
        orig_msg_id = get_message_id(profile, target_type)
        
        # Generate reminder email
        generators = {
            "dot": generate_dot_email,
            "bank": generate_bank_email,
            "payment": generate_payment_email,
            "meta": generate_meta_email
        }
        
        subject, body = generators[target_type](primary_profile)
        recipient = EMAIL_TARGETS[target_type]
        
        # Create threaded reminder
        reminder_subject = f"Re: {subject}"
        reminder_type = "final" if request.is_final else "gentle"
        reminder_text = f"\n\n**This is a {reminder_type} reminder to provide the requested data**"
        reminder_body = body + reminder_text
        
        # Send reminder email
        message_id = send_email(reminder_subject, reminder_body, recipient, in_reply_to=orig_msg_id)
        
        return EmailResponse(
            status="success",
            message=f"{reminder_type.capitalize()} reminder sent successfully to {target_type}",
            subject=reminder_subject,
            body=reminder_body,
            recipient=recipient,
            message_id=message_id,
            sent=True
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending email reminder: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/targets")
async def get_email_targets():
    """Get all available email targets."""
    try:
        return {
            "status": "success",
            "targets": EMAIL_TARGETS,
            "count": len(EMAIL_TARGETS)
        }
    except Exception as e:
        logger.error(f"Error getting email targets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/email/profile")
async def get_email_profile():
    """Get the current email profile."""
    try:
        profile = load_profile()
        return {
            "status": "success",
            "profile": profile,
            "has_profile": bool(profile)
        }
    except Exception as e:
        logger.error(f"Error getting email profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/email/reset/{target_type}")
async def reset_email_status(target_type: str):
    """Reset email status for a specific target type."""
    try:
        if target_type not in EMAIL_TARGETS:
            raise HTTPException(status_code=400, detail=f"Invalid target type. Must be one of: {list(EMAIL_TARGETS.keys())}")
        
        profile = load_profile()
        if 'email_status' in profile:
            if f"sent_to_{target_type}" in profile['email_status']:
                del profile['email_status'][f"sent_to_{target_type}"]
            if 'message_ids' in profile['email_status'] and target_type in profile['email_status']['message_ids']:
                del profile['email_status']['message_ids'][target_type]
            save_profile(profile)
        
        return {
            "status": "success",
            "message": f"Email status reset for {target_type}"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting email status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/email/insert-aggregated-data", response_model=AggregatedDataInsertResponse)
async def insert_aggregated_data(request: AggregatedDataInsertRequest):
    """Insert aggregated extracted info data into the email profile format, using phone numbers as primary keys."""
    try:
        # Load aggregated data
        if not os.path.exists(request.aggregated_file_path):
            raise HTTPException(status_code=404, detail=f"Aggregated file not found: {request.aggregated_file_path}")
        
        with open(request.aggregated_file_path, 'r', encoding='utf-8') as f:
            aggregated_data = json.load(f)
        
        # Convert aggregated data to email profile format
        profile_data = convert_aggregated_to_profile(aggregated_data, request.investigation_metadata)
        
        # Save the converted profile
        save_profile(profile_data)
        
        # Validate the profile data
        warnings, available_targets = validate_profile_data(profile_data)
        
        # Get phone numbers from the aggregated data
        phone_numbers = aggregated_data.get('phone_numbers', [])
        
        return AggregatedDataInsertResponse(
            status="success",
            message=f"Aggregated data converted and inserted successfully. {len(phone_numbers)} phone numbers processed.",
            phone_numbers_processed=phone_numbers,
            profile_created=True,
            available_targets=available_targets
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inserting aggregated data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def convert_aggregated_to_profile(aggregated_data: Dict[str, Any], investigation_metadata: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
    """Convert aggregated extracted info to list of scammer_profile.json format using format.json as template."""
    
    # Load the format template
    try:
        with open("src/format.json", 'r', encoding='utf-8') as f:
            format_template = json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="format.json template not found")
    
    # Get data from aggregated file
    phone_numbers = aggregated_data.get('phone_numbers', [])
    upi_ids = aggregated_data.get('upi_ids', [])
    emails = aggregated_data.get('emails', [])
    bank_accounts = aggregated_data.get('bank_accounts', [])
    social_handles = aggregated_data.get('social_handles', [])
    links = aggregated_data.get('links', [])
    
    # Default investigation metadata
    default_metadata = {
        "investigating_officer": "Inspector of Police",
        "station_name": "Cyber Crime Unit",
        "contact_email": "nodel.aihackathon@gmail.com",
        "contact_phone": "9999999999"
    }
    
    # Use provided metadata or default
    final_metadata = {**default_metadata, **(investigation_metadata or {})}
    
    # Create list of scammer profiles (matching data.json structure)
    scammer_profiles_list = []
    
    for i, phone_number in enumerate(phone_numbers):
        # Start with the format template
        scammer_profile = format_template["scammer_profile"].copy()
        
        # Set basic case information
        scammer_profile["case_id"] = f"CASE_{phone_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        scammer_profile["investigation_date"] = datetime.now().strftime("%Y-%m-%d")
        scammer_profile["status"] = "under_investigation"
        
        # Set the phone number for this profile
        scammer_profile["telecom"]["primary_phone"]["phone_number"] = phone_number
        
        # Only fill details for the first phone number (index 0)
        if i == 0:
            # Fill all details for the first profile
            
            # Add other phone numbers to multisim_check
            for j, other_phone in enumerate(phone_numbers[1:], 1):
                scammer_profile["telecom"]["multisim_check"].append({
                    "phone_number": other_phone,
                    "sim_holder_name": "",
                    "service_provider": "",
                    "status": "active",
                    "registration_date": ""
                })
            
            # Map bank accounts to banking section
            if bank_accounts:
                # First bank account gets full details
                primary_account = bank_accounts[0] if isinstance(bank_accounts[0], dict) else {"account_number": bank_accounts[0]}
                scammer_profile["banking"]["primary_account"].update(primary_account)
                
                # Other accounts go to cross_linked_accounts
                for account in bank_accounts[1:]:
                    if isinstance(account, dict):
                        scammer_profile["banking"]["cross_linked_accounts"].append({
                            "account_number": account.get("account_number", ""),
                            "bank_name": account.get("bank_name", ""),
                            "ifsc": account.get("ifsc", ""),
                            "relationship": "same_phone"
                        })
            
            # Map UPI IDs to upi_merchant section
            if upi_ids:
                # First UPI ID gets full details
                primary_upi = upi_ids[0]
                scammer_profile["upi_merchant"]["primary_merchant"]["upi_id"] = primary_upi
                
                # Extract bank from UPI ID
                if '@' in primary_upi:
                    bank = primary_upi.split('@')[-1].upper()
                    scammer_profile["upi_merchant"]["primary_merchant"]["bank"] = bank
                
                # Other UPI IDs go to multiple_upi_services
                for upi in upi_ids[1:]:
                    service_provider = "other"
                    if '@' in upi:
                        bank = upi.split('@')[-1].lower()
                        if bank in ['paytm', 'phonepe', 'googlepay', 'bhim']:
                            service_provider = bank
                    
                    scammer_profile["upi_merchant"]["multiple_upi_services"].append({
                        "upi_id": upi,
                        "service_provider": service_provider,
                        "registration_date": "",
                        "status": "active"
                    })
            
            # Map social handles to social_media section
            if social_handles:
                # First phone number is used for meta platforms
                scammer_profile["social_media"]["meta_platforms"]["phone_number"] = phone_number
                
                # Map social handles to appropriate platforms
                for handle in social_handles:
                    if handle.startswith('@'):
                        # Assume Instagram for handles starting with @
                        scammer_profile["social_media"]["meta_platforms"]["instagram_handles"].append({
                            "username": handle[1:],  # Remove @
                            "profile_id": "",
                            "creation_date": "",
                            "status": "active"
                        })
            
            # Map emails to social_media linked_profiles
            for email in emails:
                scammer_profile["social_media"]["linked_profiles"].append({
                    "platform": "email",
                    "username": email,
                    "connection_type": "same_phone",
                    "verification_status": "unverified"
                })
            
            # Map links to additional_info
            if links:
                scammer_profile["additional_info"]["notes"] = f"Related links: {', '.join(links)}"
            
            # Set investigation metadata in additional_info
            scammer_profile["additional_info"]["investigation_officer"] = final_metadata["investigating_officer"]
            
            # Add aggregated data as reference
            scammer_profile["aggregated_data"] = aggregated_data
        
        else:
            # For other phone numbers, keep everything empty except the phone number
            # This creates empty profiles for additional phone numbers
            pass
        
        # Add to list with scammer_profile key (matching data.json structure)
        scammer_profiles_list.append({
            "scammer_profile": scammer_profile
        })
    
    # Return the list of profiles (matching data.json structure)
    return scammer_profiles_list

def convert_scammer_profile_to_email_format(scammer_profile: Dict[str, Any]) -> Dict[str, Any]:
    """Convert scammer_profile format to email generator format"""
    
    # Extract phone numbers from telecom section
    primary_phone = scammer_profile.get('telecom', {}).get('primary_phone', {}).get('phone_number', '')
    multisim_phones = [phone.get('phone_number', '') for phone in scammer_profile.get('telecom', {}).get('multisim_check', [])]
    all_phones = [primary_phone] + multisim_phones if primary_phone else multisim_phones
    all_phones = [phone for phone in all_phones if phone]
    
    # Extract bank accounts from banking section
    primary_account = scammer_profile.get('banking', {}).get('primary_account', {})
    cross_linked_accounts = scammer_profile.get('banking', {}).get('cross_linked_accounts', [])
    all_accounts = []
    
    if primary_account.get('account_number'):
        all_accounts.append(primary_account)
    all_accounts.extend(cross_linked_accounts)
    
    # Extract UPI IDs from upi_merchant section
    primary_merchant = scammer_profile.get('upi_merchant', {}).get('primary_merchant', {})
    multiple_services = scammer_profile.get('upi_merchant', {}).get('multiple_upi_services', [])
    all_upi_ids = []
    
    if primary_merchant.get('upi_id'):
        all_upi_ids.append({
            'merchant_id': primary_merchant.get('upi_id'),
            'gateway_name': f"UPI-{primary_merchant.get('bank', 'UNKNOWN')}",
            'upi_id': primary_merchant.get('upi_id')
        })
    
    for service in multiple_services:
        if service.get('upi_id'):
            all_upi_ids.append({
                'merchant_id': service.get('upi_id'),
                'gateway_name': f"UPI-{service.get('service_provider', 'other')}",
                'upi_id': service.get('upi_id')
            })
    
    # Extract social accounts from social_media section
    social_accounts = []
    
    # Instagram handles
    for handle in scammer_profile.get('social_media', {}).get('meta_platforms', {}).get('instagram_handles', []):
        if handle.get('username'):
            social_accounts.append({
                'mobile_number': all_phones[0] if all_phones else '',
                'platform': 'Instagram',
                'handle': f"@{handle.get('username')}",
                'profile_url': ''
            })
    
    # Facebook profiles
    for profile in scammer_profile.get('social_media', {}).get('meta_platforms', {}).get('facebook_profiles', []):
        if profile.get('profile_name'):
            social_accounts.append({
                'mobile_number': all_phones[0] if all_phones else '',
                'platform': 'Facebook',
                'handle': profile.get('profile_name'),
                'profile_url': profile.get('profile_url', '')
            })
    
    # Linked profiles (emails)
    for profile in scammer_profile.get('social_media', {}).get('linked_profiles', []):
        if profile.get('platform') == 'email' and profile.get('username'):
            social_accounts.append({
                'mobile_number': all_phones[0] if all_phones else '',
                'platform': 'Email',
                'handle': profile.get('username'),
                'profile_url': ''
            })
    
    # Create email format
    email_format = {
        "platform_info": {
            "mobile_numbers": all_phones,
            "social_accounts": social_accounts
        },
        "merchant_info": {
            "bank_accounts": all_accounts,
            "payment_gateways": all_upi_ids,
            "merchant_ids": []
        },
        "investigation_metadata": {
            "investigating_officer": scammer_profile.get('additional_info', {}).get('investigation_officer', 'Inspector of Police'),
            "station_name": "Cyber Crime Unit",
            "contact_email": "nodel.aihackathon@gmail.com",
            "contact_phone": "9999999999"
        }
    }
    
    return email_format

@app.post("/api/mail/send-mail")
async def insert_aggregated_data():
    """Insert aggregated extracted info data into the email profile format, using phone numbers as primary keys."""
    run()

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize pipeline on startup."""
    global pipeline
    initialize_pipeline()

if __name__ == "__main__":
    # Run the FastAPI app with uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
