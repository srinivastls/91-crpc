#!/usr/bin/env python3
import os
import json
import time
import re
import imaplib
import smtplib
import tempfile
import pandas as pd
from datetime import datetime, timedelta
from email import policy
from email.parser import BytesParser
from email.message import EmailMessage
from datetime import date
import numpy as np
import json
from src import  xlsx_parser
from src.email_generator import (
    generate_dot_email,
    generate_bank_email,
    generate_payment_email,
    generate_meta_email)

combined_data = {}
key_question = {
    "dot": '''return a JSON array of objects, each object having exactly these properties (all as strings unless noted):  
- phone_number  
- sim_holder_name  
- id_proof  
- registered_address  
- date_of_activation  (in ISO 8601 format, e.g. "2025-06-28")  
- service_provider  
- sim_retailer  

Don't include any extra keys, commentary, or markdown—strictly return valid JSON. Don't consider NaN values''',
    "bank": """return a JSON array of objects, each object having exactly these properties (all as strings unless noted):  
  • Name  
  • FatherName  
  • AccountNumber  
  • PhoneNumber  
  • EmailID  
  • DateOfAccountCreation  
  • ModeOfCreation  
  • KYCStatus  
  • BankName  
  • IFSC   

Don't include any extra keys, commentary, or markdown—strictly return valid JSON. Don't consider NaN values""",
    "payment": """
return a JSON array of objects, each object having exactly these properties (all as strings unless noted):
- UPI ID
- Merchant Name
- Bank
- Account Holder
- Registration No.
- Business Address
- GSTIN

Don’t include any extra keys, commentary, or markdown—strictly return valid JSON. Don't consider NaN values
""",
    "meta": """
                   1. **Normalize phone numbers** so that each unique number (ignoring scientific‑notation artifacts) is treated as a string key.  
2. **Group** all records by that phone number.  
3. **Within each phone’s group**, extract the unique SocialMediaHandle values, and for each handle collect the unique IPAddress values seen across all records.  
4. **Ignore** the other columns (Date, Device, Location) — only handles and IPs matter here.  
5. **Output** exactly one JSON object, whose keys are the phone numbers and whose values are objects mapping each handle to its list of IPs.  
6. Do not include any extra commentary, SQL, or metadata—only the JSON.

**Desired output schema example**:

json
{
  "mobile_number": {
    "instagram": {
        "id": "instagram_handle",
        "ips":[
      "182.75.112.91",
      "103.55.99.12"
      ]
    },
    "facebook": {
        "id": "facebook_handle",
        "ips":[
      "182.75.112.91",
      "103.55.99.12"
      ]
    },
  },
  "another_mobile_number": 
   {
    "instagram": {
        "id": "instagram_handle",
        "ips":[
      "182.75.112.91",
      "103.55.99.12"
      ]
    },
    "facebook": {
        "id": "facebook_handle",
        "ips":[
      "182.75.112.91",
      "103.55.99.12"
      ]
    },
  }, 
}
"""            
}

# ─── CONFIG ────────────────────────────────────────────────────────────────────
GMAIL_USER = "aiandhrapolice@gmail.com"
GMAIL_PASS = "tiwvmdauashsxfgz"
JSON_PATH = "scammer_profile.json"
ATTACHMENTS_DIR = "attachments"
os.makedirs(ATTACHMENTS_DIR, exist_ok=True)

# ─── CONFIG ────────────────────────────────────────────────────────────────────
with open("config.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

EMAIL_TARGETS = cfg["email_targets"]
RETRY_INTERVAL = cfg.get("retry_interval", 300)
TIMEOUT = cfg.get("timeout", 3600)
REMINDER_INTERVAL = cfg.get("reminder_interval", 300)

# ─── EMAIL TEMPLATE GENERATOR ─────────────────────────────────────────────────
def get_email_content(target_type, profile):
    """Get email subject and body for a specific target type"""
    generators = {
        "dot": generate_dot_email,
        "bank": generate_bank_email,
        "payment": generate_payment_email,
        "meta": generate_meta_email
    }
    
    if target_type in generators:
        return generators[target_type](profile)
    else:
        raise ValueError(f"Unknown target type: {target_type}")

# ─── JSON HELPERS ──────────────────────────────────────────────────────────────
def load_profile():
    print("[DEBUG] Loading profile from JSON_PATH")
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        profile = json.load(f)
    print(f"[DEBUG] Profile loaded: type={type(profile)}")
    if isinstance(profile, list):
        print(f"[DEBUG] Profile is list with {len(profile)} items")
    elif isinstance(profile, dict):
        print(f"[DEBUG] Profile is dict with keys: {list(profile.keys())}")
    return profile

def make_json_serializable(obj):
    if isinstance(obj, (datetime, pd.Timestamp)):
        return obj.isoformat()
    if isinstance(obj, (date, np.datetime64)):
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

def save_profile(profile):
    print("[DEBUG] Saving profile to JSON_PATH")
    serializable_profile = make_json_serializable(profile)
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(serializable_profile, f, indent=4, ensure_ascii=False)

def mark_sent(profile, key):
    # Handle list format - add email_status to root level
    if isinstance(profile, list):
        # Create a metadata object to store email status
        metadata_file = "email_metadata.json"
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        except FileNotFoundError:
            metadata = {'email_status': {}}
        
        if 'email_status' not in metadata:
            metadata['email_status'] = {}
        metadata['email_status'][f"sent_to_{key}"] = True
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)
    else:
        # Handle dict format
        if 'email_status' not in profile:
            profile['email_status'] = {}
        profile['email_status'][f"sent_to_{key}"] = True
        save_profile(profile)

def is_sent(profile, key):
    # Handle list format
    if isinstance(profile, list):
        metadata_file = "email_metadata.json"
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            return metadata.get('email_status', {}).get(f"sent_to_{key}", False)
        except FileNotFoundError:
            return False
    else:
        # Handle dict format
        return profile.get('email_status', {}).get(f"sent_to_{key}", False)

def save_message_id(profile, key, message_id):
    # Handle list format
    if isinstance(profile, list):
        metadata_file = "email_metadata.json"
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        except FileNotFoundError:
            metadata = {'email_status': {}}
        
        if 'email_status' not in metadata:
            metadata['email_status'] = {}
        if 'message_ids' not in metadata['email_status']:
            metadata['email_status']['message_ids'] = {}
        metadata['email_status']['message_ids'][key] = message_id
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)
    else:
        # Handle dict format
        if 'email_status' not in profile:
            profile['email_status'] = {}
        if 'message_ids' not in profile['email_status']:
            profile['email_status']['message_ids'] = {}
        profile['email_status']['message_ids'][key] = message_id
        save_profile(profile)

def get_message_id(profile, key):
    # Handle list format
    if isinstance(profile, list):
        metadata_file = "email_metadata.json"
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            return metadata.get('email_status', {}).get('message_ids', {}).get(key)
        except FileNotFoundError:
            return None
    else:
        # Handle dict format
        return profile.get('email_status', {}).get('message_ids', {}).get(key)

# ─── EMAIL SENDING ─────────────────────────────────────────────────────────────
def send_email(subject: str, body: str, recipient: str, in_reply_to: str = None) -> str:
    print(f"[DEBUG] Sending email to {recipient}: subject='{subject}'")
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

def extract_email_address(from_field):
    """Extract email address from 'From' field, handling both formats:
    'Name <email@domain.com>' and 'email@domain.com'
    """
    if not from_field:
        return ""
    
    # Use regex to extract email from angle brackets or just the email itself
    email_pattern = r'<([^>]+)>|([^\s<>]+@[^\s<>]+)'
    match = re.search(email_pattern, from_field)
    
    if match:
        # Return the email from angle brackets or the standalone email
        return match.group(1) or match.group(2)
    
    return from_field.strip()

# ─── IMAP FETCH & ATTACHMENTS ──────────────────────────────────────────────────
def fetch_all_replies(since: datetime):
    """Fetch all replies and return a dictionary keyed by target type"""
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(GMAIL_USER, GMAIL_PASS)
    mail.select('INBOX')

    date_str = since.strftime('%d-%b-%Y')
    # Fetch all unread messages since the date
    typ, data = mail.search(None, 'UNSEEN', 'SINCE', date_str)
    msg_nums = data[0].split() if data and data[0] else []
    print(f"[DEBUG] fetch_all_replies: {len(msg_nums)} new unread emails since {date_str}")

    results = {}
    
    for num in msg_nums:
        typ, msg_data = mail.fetch(num, '(RFC822)')
        msg = BytesParser(policy=policy.default).parsebytes(msg_data[0][1])
        subj = msg.get('Subject', '')
        from_field = msg.get('From', '')
        
        print(f"[DEBUG] Processing email #{num} from: {from_field}, subject: {subj}")
        
        # Extract clean email address
        sender_email = extract_email_address(from_field)
        print(f"[DEBUG] Extracted sender email: {sender_email}")
        
        # Match by email address only
        target_key = None
        for key, target_email in EMAIL_TARGETS.items():
            if sender_email.lower() == target_email.lower():
                target_key = key
                break
        
        if not target_key:
            print(f"[DEBUG] No match for sender {sender_email}; marking Seen and skipping")
            mail.store(num, '+FLAGS', '\\Seen')
            continue

        print(f"[DEBUG] Email matched target: {target_key}")
        
        # Initialize result for this target if not exists
        if target_key not in results:
            results[target_key] = {'body': None, 'attachments': []}

        # Extract body text
        body_text = ""
        for part in msg.walk():
            if part.get_content_type() == 'text/plain':
                body_text += part.get_content()
        
        if body_text and results[target_key]['body'] is None:
            results[target_key]['body'] = body_text

        # Download attachments
        for att in msg.iter_attachments():
            fn = att.get_filename() or f"{target_key}_{num}.xlsx"
            if fn.lower().endswith(('.xlsx', '.xls', '.csv')):
                # Create unique filename with target key prefix
                unique_fn = f"{target_key}_{fn}"
                save_path = os.path.join(ATTACHMENTS_DIR, unique_fn)
                with open(save_path, 'wb') as fp:
                    fp.write(att.get_content())
                print(f"[DEBUG] Saved attachment for {target_key}: {save_path}")

                combined_data[save_path] = xlsx_parser.load_excel_buffer(save_path)

                ans = xlsx_parser.ask_question(combined_data, key_question[target_key])
                # save the answer to a json file
                print(f"[DEBUG] Generated answer for {target_key}: {ans}")
                json_path = os.path.join(ATTACHMENTS_DIR, f"{target_key}_answer.json")
                cleaned = ans.strip()
                match = re.search(r"```json\s*(.*?)\s*```", cleaned, re.DOTALL)
                if match:
                    cleaned = match.group(1).strip()
                else:
                    # If no ```json block, try stripping common non-JSON prefixes/suffixes
                    # This is a fallback and less reliable than explicitly getting JSON blocks
                    cleaned = cleaned.replace("json\n", "").strip() # Remove "json\n" if it's at the start without backticks

                print(f"[DEBUG] Cleaned Model response (before parsing): {cleaned}")

                parsed = {} # Initialize parsed as an empty dict in case of parsing failure
                try:
                    parsed = json.loads(cleaned)
                except json.JSONDecodeError as e:
                    print(f"JSONDecodeError after cleaning: {e}")
                    print(f"Failed to parse the following string as JSON:\n---\n{cleaned}\n---")
                    # You might want to log this error or handle it more gracefully
                    # For now, we'll let the script continue with an empty `parsed` if it fails
                except Exception as e:
                    print(f"An unexpected error occurred during JSON parsing: {e}")
                    print(f"String that caused the error:\n---\n{cleaned}\n---")


                output_path = "output2.json"
                with open(output_path, 'w', encoding='utf-8') as json_file:
                    json.dump(
                        parsed,
                        json_file,
                        indent=4,
                        ensure_ascii=False
                    )
                print(f"Successfully saved output to {output_path}")

            
                print(f"[DEBUG] Saved answer for {target_key}: {json_path}")

                results[target_key]['attachments'].append(save_path)

        # Mark as read
        mail.store(num, '+FLAGS', '\\Seen')

    mail.close()
    mail.logout()
    return results

# ─── VALIDATION HELPERS ────────────────────────────────────────────────────────
def validate_profile_data(profile):
    """Validate that profile has required data for each target type"""
    warnings = []
    
    # Handle both list and dict formats
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    # Check if we have any scammer profiles
    if not scammer_profiles:
        warnings.append("No scammer profiles found in data")
        return False
    
    # Check DOT requirements - look for mobile numbers
    mobile_numbers = []
    bank_accounts = []
    payment_gateways = []
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        # Check for mobile numbers
        phone = prof.get('telecom', {}).get('primary_phone', {}).get('phone_number')
        if phone:
            mobile_numbers.append(phone)
        
        meta_phone = prof.get('social_media', {}).get('meta_platforms', {}).get('phone_number')
        if meta_phone and meta_phone not in mobile_numbers:
            mobile_numbers.append(meta_phone)
        
        # Check for bank accounts
        primary_account = prof.get('banking', {}).get('primary_account', {})
        if primary_account.get('account_number'):
            bank_accounts.append(primary_account)
        
        # Check for payment gateways
        primary_upi = prof.get('upi_merchant', {}).get('primary_merchant', {})
        if primary_upi.get('upi_id'):
            payment_gateways.append(primary_upi.get('upi_id'))
        
        multiple_upi = prof.get('upi_merchant', {}).get('multiple_upi_services', [])
        for upi in multiple_upi:
            if upi.get('upi_id'):
                payment_gateways.append(upi.get('upi_id'))
    
    # Generate warnings based on what's available
    if not mobile_numbers:
        warnings.append("DOT/META: No mobile numbers found in any scammer profile")
    
    if not bank_accounts:
        warnings.append("BANK: No bank accounts found in any scammer profile")
    
    if not payment_gateways:
        warnings.append("PAYMENT: No payment gateway info found in any scammer profile")
    
    if warnings:
        print("[WARNING] Profile validation issues:")
        for warning in warnings:
            print(f"  - {warning}")
    else:
        print(f"[DEBUG] Validation successful: {len(mobile_numbers)} phones, {len(bank_accounts)} accounts, {len(payment_gateways)} UPIs")
    
    return len(warnings) == 0

def determine_available_targets(profile):
    """Determine which targets to send emails to based on available data"""
    available_targets = []
    
    # Handle both list and dict formats
    scammer_profiles = profile if isinstance(profile, list) else profile.get('scammer_profile', [])
    
    has_mobiles = False
    has_banks = False
    has_payments = False
    
    for prof in scammer_profiles:
        if isinstance(prof, dict) and 'scammer_profile' in prof:
            prof = prof['scammer_profile']
        
        # Check for mobile numbers
        if not has_mobiles:
            phone = prof.get('telecom', {}).get('primary_phone', {}).get('phone_number')
            meta_phone = prof.get('social_media', {}).get('meta_platforms', {}).get('phone_number')
            if phone or meta_phone:
                has_mobiles = True
        
        # Check for bank accounts
        if not has_banks:
            primary_account = prof.get('banking', {}).get('primary_account', {})
            if primary_account.get('account_number'):
                has_banks = True
        
        # Check for payment gateways
        if not has_payments:
            primary_upi = prof.get('upi_merchant', {}).get('primary_merchant', {})
            multiple_upi = prof.get('upi_merchant', {}).get('multiple_upi_services', [])
            if primary_upi.get('upi_id') or any(upi.get('upi_id') for upi in multiple_upi):
                has_payments = True
    
    if has_mobiles:
        available_targets.extend(['dot', 'meta'])
    
    if has_banks:
        available_targets.append('bank')
    
    if has_payments:
        available_targets.append('payment')
    
    return available_targets

# ─── MAIN WORKFLOW ─────────────────────────────────────────────────────────────
def run():
    profile = load_profile()
    
    # Validate profile data
    validate_profile_data(profile)
    
    start_time = datetime.now()
    send_times = {}
    replied = {}
    
    # Determine which targets to send emails to based on available data
    available_targets = determine_available_targets(profile)
    
    print(f"[DEBUG] Available targets based on data: {available_targets}")
    
    if not available_targets:
        print("[ERROR] No valid targets found. Please check your profile data.")
        return
    
    # Initialize tracking for available targets
    for target in available_targets:
        send_times[target] = start_time
        replied[target] = False

    # Send all emails for available targets
    for target in available_targets:
        if not is_sent(profile, target):
            try:
                subject, body = get_email_content(target, profile)
                recipient = EMAIL_TARGETS[target]
                msg_id = send_email(subject, body, recipient)
                send_times[target] = datetime.now()
                mark_sent(profile, target)
                save_message_id(profile, target, msg_id)
                print(f"[DEBUG] Sent email to {target}: {recipient}")
            except Exception as e:
                print(f"[ERROR] Failed to send email to {target}: {e}")
                continue

    # Poll for replies
    deadline = start_time + timedelta(seconds=TIMEOUT)
    next_reminder = start_time + timedelta(seconds=REMINDER_INTERVAL)

    while datetime.now() < deadline and not all(replied.values()):
        # Check for all replies at once
        all_replies = fetch_all_replies(start_time)
        
        for key, reply_data in all_replies.items():
            if key not in replied or replied[key]:
                print(f"[DEBUG] {key} not in targets or already replied, skipping")
                continue
                
            body = reply_data['body']
            files = reply_data['attachments']
            
            print(f"[DEBUG] run: key={key}, body={'yes' if body else 'no'}, files={len(files)} attachments")

            if not body and not files:
                continue

            replied[key] = True
            print(f"[DEBUG] Marked {key} as replied")

        # Periodic threaded reminders
        now = datetime.now()
        if now >= next_reminder:
            for key, done in replied.items():
                if not done:
                    try:
                        subject, body = get_email_content(key, profile)
                        orig_msg_id = get_message_id(profile, key)
                        threaded_subject = f"Re: {subject}"
                        reminder_body = body + "\n\n**This is a gentle reminder to provide the requested data**"
                        recipient = EMAIL_TARGETS[key]

                        send_email(threaded_subject, reminder_body, recipient=recipient, in_reply_to=orig_msg_id)
                        print(f"[DEBUG] run: sent threaded reminder for {key} at {now.isoformat()}")
                    except Exception as e:
                        print(f"[ERROR] Failed to send reminder to {key}: {e}")
            next_reminder += timedelta(seconds=REMINDER_INTERVAL)

        # Wait before next poll
        time.sleep(RETRY_INTERVAL)

    # Send final reminders for unreplied emails
    for key, done in replied.items():
        if not done:
            try:
                subject, body = get_email_content(key, profile)
                recipient = EMAIL_TARGETS[key]
                orig_msg_id = get_message_id(profile, key)
                threaded_subject = f"Re: {subject}"
                reminder_body = body + "\n\n**This is final reminder please provide the requested data**"
                send_email(threaded_subject, reminder_body, recipient=recipient, in_reply_to=orig_msg_id)
                print(f"[DEBUG] Sent final reminder for {key}")
            except Exception as e:
                print(f"[ERROR] Failed to send final reminder to {key}: {e}")

    print(f"[DEBUG] Final status: {replied}")

if __name__ == '__main__':
    run()