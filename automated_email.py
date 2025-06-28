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

# ─── CONFIG ────────────────────────────────────────────────────────────────────
GMAIL_USER     = "aiandhrapolice@gmail.com"
GMAIL_PASS     = "tiwvmdauashsxfgz"
JSON_PATH      = "scammer_profile.json"
ATTACHMENTS_DIR = "attachments"
os.makedirs(ATTACHMENTS_DIR, exist_ok=True)

# ─── CONFIG ────────────────────────────────────────────────────────────────────
RETRY_INTERVAL    = 60      # seconds between inbox checks
TIMEOUT           = 3600 # overall timeout before giving up
REMINDER_INTERVAL = 60      # seconds between reminder rounds

# Email mapping for each target type
EMAIL_TARGETS = {
    "dot": "bhuvan.maddala@gmail.com",
    "bank": "lakshmisrinivas365@gmail.com", 
    "payment": "saisumakar05082005@gmail.com",
    "meta": "sumakar5005@gmail.com"
}

# ─── DYNAMIC EMAIL TEMPLATES ──────────────────────────────────────────────────
def generate_dot_email(profile):
    """Generate DOT email with dynamic mobile numbers"""
    mobile_numbers = profile.get('platform_info', {}).get('mobile_numbers', [])
    if not mobile_numbers:
        mobile_numbers = ["[No mobile numbers found]"]
    
    mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])
    
    subject = "Request for Subscriber Details of Mobile Numbers Involved in WhatsApp-Based Online Scam"
    
    body = f"""\
Respected Sir/Madam,
I am writing to request subscriber information under Section 91 of the Criminal Procedure Code, 1973, in connection with an investigation into an online fraud involving cheating and cyber deception under Section 420 of the IPC and Section 66-D of the Information Technology Act.

During the course of the investigation, several mobile numbers were found to be associated with a fraudulent WhatsApp group promoting fake investment opportunities. These numbers appear to have played a role in orchestrating or facilitating the scam.

The mobile numbers identified are as follows:
{mobile_list}

To aid in the investigation and enable further legal action, I kindly request you to furnish the following subscriber details for each of the listed numbers:
●	SIM Holder Name
●	ID Proof submitted during activation
●	Registered Address
●	Date of Activation
●	Service Provider Name
●	SIM Retailer (including name and outlet address, if available)

This information is essential for identifying and tracing the individuals involved. I would be grateful if the requested data, along with relevant attested documents, could be provided at the earliest.

Thank you for your prompt attention and cooperation in this matter of public concern.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_bank_email(profile):
    """Generate Bank email with dynamic account details"""
    bank_accounts = profile.get('merchant_info', {}).get('bank_accounts', [])
    if not bank_accounts:
        account_list = "• [No bank accounts found]"
    else:
        account_lines = []
        for i, account in enumerate(bank_accounts, 1):
            account_lines.append(f"Account {i}:")
            account_lines.append(f"• Account Number: {account.get('account_number', 'N/A')}")
            account_lines.append(f"• Bank Name: {account.get('bank_name', 'N/A')}")
            account_lines.append(f"• IFSC Code: {account.get('ifsc_code', 'N/A')}")
            account_lines.append(f"• Branch: {account.get('branch', 'N/A')}")
            account_lines.append("")
        account_list = "\n".join(account_lines)
    
    subject = "Request for Account Holder Details and Transaction History – Suspected Involvement in Online Scam Activity (U/s 91 CrPC)"
    
    body = f"""\
Respected Sir/Madam,
This is to bring to your kind attention that during cyber surveillance and routine intelligence monitoring, a WhatsApp group has been identified that appears to be involved in a large-scale online investment fraud. The group lures unsuspecting individuals with deceptive investment opportunities and collects funds under false pretenses.

As part of the preliminary investigation, we have identified the following bank account(s) suspected to be used for receiving money from victims:

Suspected Beneficiary Account Details:
{account_list}

Request for Information under Section 91 CrPC:
You are kindly requested to provide the following details for each of the above-mentioned accounts:
1.	Account Holder's Full Name
2.	Father's Name
3.	Registered Address as per KYC
4.	Mobile Number linked to the account
5.	Email ID linked to the account (if available)
6.	Date of Account Opening
7.	Mode of Account Opening (Online/Offline)
8.	KYC Documents submitted (Photo ID & Address Proof)
9.	Last 10 transactions carried out from the account (credit/debit with date, amount, and counterparty details, if available)

This information is critical for verifying the identity and activities of the suspected individuals and proceeding with further legal action. We request your cooperation in treating this matter as urgent and furnishing the requested details along with attested supporting documents at the earliest.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_payment_email(profile):
    """Generate Payment Gateway email with dynamic merchant details"""
    payment_gateways = profile.get('merchant_info', {}).get('payment_gateways', [])
    merchant_ids = profile.get('merchant_info', {}).get('merchant_ids', [])
    
    # Combine both sources of merchant information
    merchant_details = []
    
    # Add from payment_gateways
    for gateway in payment_gateways:
        details = f"• Merchant ID: {gateway.get('merchant_id', 'N/A')}"
        if gateway.get('gateway_name'):
            details += f" (Gateway: {gateway.get('gateway_name')})"
        if gateway.get('upi_id'):
            details += f" | UPI ID: {gateway.get('upi_id')}"
        if gateway.get('payment_url'):
            details += f" | Payment URL: {gateway.get('payment_url')}"
        merchant_details.append(details)
    
    # Add standalone merchant IDs
    for mid in merchant_ids:
        if not any(gw.get('merchant_id') == mid for gw in payment_gateways):
            merchant_details.append(f"• Merchant ID: {mid}")
    
    if not merchant_details:
        merchant_list = "• [No merchant/payment details found]"
    else:
        merchant_list = "\n".join(merchant_details)
    
    subject = "Request for Merchant and Transaction Details – Suspected Online Scam Activity – U/s 91 CrPC"
    
    body = f"""\
Respected Sir/Madam,
This communication is issued under the authority of Section 91 of the Criminal Procedure Code (CrPC), 1973, in connection with a suspected case of online financial fraud currently under preliminary inquiry.

During our cyber surveillance and intelligence operations, it has come to light that fraudulent actors have been using your payment gateway services to receive funds from victims by posing as legitimate investment platforms or business schemes.

Suspected Merchant / Payment Details:
{merchant_list}

Information Requested:
Kindly provide the following details for the above-mentioned merchant/payment identifier(s):
●	Registered Merchant Name
●	Merchant Business Name / Description
●	Mobile Number and Email ID Registered
●	Date of Account Creation
●	Bank Account(s) Linked to the Merchant Account
●	KYC Documents Submitted

This information is essential for identifying the individuals or entities involved and for taking appropriate legal and financial action. We request you to treat this request as urgent and confidential, and kindly share the required details with the undersigned at the earliest.

Please feel free to contact us for any clarifications or to coordinate securely regarding the transmission of sensitive data.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

def generate_meta_email(profile):
    """Generate Meta email with dynamic mobile numbers and social accounts"""
    mobile_numbers = profile.get('platform_info', {}).get('mobile_numbers', [])
    social_accounts = profile.get('platform_info', {}).get('social_accounts', [])
    
    if not mobile_numbers:
        mobile_list = "• [No mobile numbers found]"
    else:
        mobile_list = "\n".join([f"• {num}" for num in mobile_numbers])
    
    # Add known social accounts information if available
    social_info = ""
    if social_accounts:
        social_info = "\n\n3. Known Associated Social Media Accounts:\n"
        for account in social_accounts:
            social_info += f"• Mobile: {account.get('mobile_number', 'N/A')} | "
            social_info += f"Platform: {account.get('platform', 'N/A')} | "
            if account.get('handle'):
                social_info += f"Handle: {account.get('handle')}"
            elif account.get('profile_url'):
                social_info += f"Profile: {account.get('profile_url')}"
            social_info += "\n"
    
    subject = "Request for Social Media Account Details and Login Metadata – Section 91 CrPC & 69(A) IT Act"
    
    body = f"""\
Respected Sir/Madam,
This is an official request under Section 91 of the Criminal Procedure Code, 1973, pertaining to an ongoing investigation into an online scam involving fraudulent activity on Meta platforms.

To aid the investigation, I request you to kindly provide the following information for the mobile numbers listed below:

1. Mobile Numbers Under Investigation:
{mobile_list}

2. Instagram and Facebook Account Linkages:
Please share all Instagram handles and Facebook profiles/pages linked to the above mobile numbers.
{social_info}
3. Account Access and Login Metadata:
For each account linked to the above numbers, kindly provide:
●	Platform (Instagram / Facebook)
●	Handle / Profile URL
●	Date of access or login
●	IP Address
●	Device Type (OS & Browser/App)
●	Login Location (City, State)

Please treat this request as urgent and confidential. The data may be shared securely with the undersigned via official communication channels.

Warm regards,
{profile.get('investigation_metadata', {}).get('investigating_officer', 'Inspector of Police')}
{profile.get('investigation_metadata', {}).get('station_name', 'Cyber Crime Unit')}
Email: {profile.get('investigation_metadata', {}).get('contact_email', 'nodel.aihackathon@gmail.com')}
Phone: {profile.get('investigation_metadata', {}).get('contact_phone', '9999999999')}
"""
    return subject, body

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
    print(f"[DEBUG] Profile loaded: keys={list(profile.keys())}")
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
    if 'email_status' not in profile:
        profile['email_status'] = {}
    profile['email_status'][f"sent_to_{key}"] = True
    save_profile(profile)

def is_sent(profile, key):
    return profile.get('email_status', {}).get(f"sent_to_{key}", False)

def save_message_id(profile, key, message_id):
    if 'email_status' not in profile:
        profile['email_status'] = {}
    if 'message_ids' not in profile['email_status']:
        profile['email_status']['message_ids'] = {}
    profile['email_status']['message_ids'][key] = message_id
    save_profile(profile)

def get_message_id(profile, key):
    return profile.get('email_status', {}).get('message_ids', {}).get(key)

# ─── EMAIL SENDING ─────────────────────────────────────────────────────────────
def send_email(subject: str, body: str, recipient: str, in_reply_to: str = None) -> str:
    print(f"[DEBUG] Sending email to {recipient}: subject='{subject}'")
    msg = EmailMessage()
    msg['From']    = GMAIL_USER
    msg['To']      = recipient
    msg['Subject'] = subject
    msg.set_content(body)
    if in_reply_to:
        msg['In-Reply-To'] = in_reply_to
        msg['References']  = in_reply_to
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
    
    # Check DOT requirements
    mobile_numbers = profile.get('platform_info', {}).get('mobile_numbers', [])
    if not mobile_numbers:
        warnings.append("DOT: No mobile numbers found in platform_info.mobile_numbers")
    
    # Check Bank requirements
    bank_accounts = profile.get('merchant_info', {}).get('bank_accounts', [])
    if not bank_accounts:
        warnings.append("BANK: No bank accounts found in merchant_info.bank_accounts")
    
    # Check Payment requirements
    payment_gateways = profile.get('merchant_info', {}).get('payment_gateways', [])
    merchant_ids = profile.get('merchant_info', {}).get('merchant_ids', [])
    if not payment_gateways and not merchant_ids:
        warnings.append("PAYMENT: No payment gateway info found in merchant_info")
    
    # Check Meta requirements (same as DOT)
    if not mobile_numbers:
        warnings.append("META: No mobile numbers found for social media investigation")
    
    if warnings:
        print("[WARNING] Profile validation issues:")
        for warning in warnings:
            print(f"  - {warning}")
    
    return len(warnings) == 0

# ─── MAIN WORKFLOW ─────────────────────────────────────────────────────────────
def run():
    profile = load_profile()
    
    # Validate profile data
    validate_profile_data(profile)
    
    start_time = datetime.now()
    send_times = {}
    replied = {}
    
    # Determine which targets to send emails to based on available data
    available_targets = []
    
    # Check each target type
    if profile.get('platform_info', {}).get('mobile_numbers'):
        available_targets.extend(['dot', 'meta'])
    
    if profile.get('merchant_info', {}).get('bank_accounts'):
        available_targets.append('bank')
    
    payment_gateways = profile.get('merchant_info', {}).get('payment_gateways', [])
    merchant_ids = profile.get('merchant_info', {}).get('merchant_ids', [])
    if payment_gateways or merchant_ids:
        available_targets.append('payment')
    
    print(f"[DEBUG] Available targets based on data: {available_targets}")
    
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

    if not available_targets:
        print("[ERROR] No valid targets found. Please check your profile data.")
        return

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