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


TARGETS = {
    "dot": (
        "Request for Subscriber Details of Mobile Numbers Involved in WhatsApp-Based Online Scam",
        """\
Respected Sir/Madam,
I am writing to request subscriber information under Section 91 of the Criminal Procedure Code, 1973, in connection with an investigation into an online fraud involving cheating and cyber deception under Section 420 of the IPC and Section 66-D of the Information Technology Act.
During the course of the investigation, several mobile numbers were found to be associated with a fraudulent WhatsApp group promoting fake investment opportunities. These numbers appear to have played a role in orchestrating or facilitating the scam.

The mobile numbers identified are as follows:
• [Mobile Number 1]
• [Mobile Number 2]
• [Mobile Number 3]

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
 Inspector of Police
 Email: nodel.aihackathon@gmail.com
 Phone: 9999999999

"""
    ),
    "bank": (
        "Request for Account Holder Details and Transaction History – Suspected Involvement in Online Scam Activity (U/s 91 CrPC)",
        """\
Respected Sir/Madam,
This is to bring to your kind attention that during cyber surveillance and routine intelligence monitoring, a WhatsApp group has been identified that appears to be involved in a large-scale online investment fraud. The group lures unsuspecting individuals with deceptive investment opportunities and collects funds under false pretenses.
As part of the preliminary investigation, we have identified the following bank account(s) suspected to be used for receiving money from victims:

Suspected Beneficiary Account Details:

 • Account Number: [Insert Account Number 1]
 • Bank Name: [Insert Bank Name]
 • IFSC Code: [Insert IFSC Code]
 • Account Number: [Insert Account Number 2]
 • Bank Name: [Insert Bank Name]
 • IFSC Code: [Insert IFSC Code]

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
 Inspector of Police
 Email: nodel.aihackathon@gmail.com
 Phone: 9999999999

"""
    ),
    "payment": (
        "Request for Merchant and Transaction Details – Suspected Online Scam Activity – U/s 91 CrPC",
        """\
Respected Sir/Madam,
This communication is issued under the authority of Section 91 of the Criminal Procedure Code (CrPC), 1973, in connection with a suspected case of online financial fraud currently under preliminary inquiry.
During our cyber surveillance and intelligence operations, it has come to light that fraudulent actors have been using your payment gateway services to receive funds from victims by posing as legitimate investment platforms or business schemes.
Suspected Merchant / Payment Details:

 • Merchant ID / MID: [Insert MID or UPI ID or Payment URL]

Information Requested:
 Kindly provide the following details for the above-mentioned merchant/payment identifier:
●	Registered Merchant Name

●	Merchant Business Name / Description

●	Mobile Number and Email ID Registered

●	Date of Account Creation

●	Bank Account(s) Linked to the Merchant Account

●	KYC Documents Submitted
This information is essential for identifying the individuals or entities involved and for taking appropriate legal and financial action. We request you to treat this request as urgent and confidential, and kindly share the required details with the undersigned at the earliest.
Please feel free to contact us for any clarifications or to coordinate securely regarding the transmission of sensitive data.
Warm regards,
 Inspector of Police
 Email: nodel.aihackathon@gmail.com
 Phone: 9999999999

"""
    ),
    "meta": (
        "Follow-up Request for Culprit Contact Details",
        """\
Respected Sir/Madam,
This is an official request under Section 91 of the Criminal Procedure Code, 1973, pertaining to an ongoing investigation into an online scam involving fraudulent activity on Meta platforms.
To aid the investigation, I request you to kindly provide the following information for the mobile numbers listed below:
1. Instagram and Facebook Account Linkages:
Please share all Instagram handles and Facebook profiles/pages linked to the mobile numbers:


 • [Mobile Number 1]
 • [Mobile Number 2]

2. Account Access and Login Metadata:
For each account linked to the above numbers, kindly provide:
●	Platform (Instagram / Facebook)

●	Handle / Profile URL

●	Date of access or login

●	IP Address

●	Device Type (OS & Browser/App)

●	Login Location (City, State)

Please treat this request as urgent and confidential. The data may be shared securely with the undersigned via official communication channels.
Warm regards,
 Inspector of Police
 [Police Station Name / Cyber Crime Unit]
 Email: nodel.aihackathon@gmail.com
 Phone: 9999999999

"""
    )
}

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
    profile[f"sent_to_{key}"] = True
    save_profile(profile)

# ─── RENDER PLACEHOLDERS ──────────────────────────────────────────────────────
def render(template: str, profile: dict) -> str:
    ph_map = {
        "Mobile Number 1": profile['platform_info']['mobile_number_registered'],
        "Mobile Number 2": profile['platform_info']['mobile_number_registered'],
        "Mobile Number 3": profile['platform_info']['mobile_number_registered'],
        "Insert Account Number 1": profile['merchant_info']['account_number_1'] ,
        "Insert Account Number 2": profile['merchant_info']['account_number_2'] ,
        "Insert Bank Name": profile['merchant_info'].get('bank_name', ""),
        "Insert IFSC Code": profile['merchant_info'].get('ifsc_code', ""),
        "Insert MID or UPI ID or Payment URL": profile['merchant_info'].get('merchant_id', "")
    }
    for k, v in ph_map.items():
        template = template.replace(f"[{k}]", v)
    return template

# ─── EMAIL SENDING ─────────────────────────────────────────────────────────────
def send_email(subject: str, body: str, in_reply_to: str = None) -> str:
    print(f"[DEBUG] Sending email: subject='{subject}'")
    msg = EmailMessage()
    msg['From']    = GMAIL_USER
    msg['To']      = "srinutdp1059@gmail.com"
    msg['Subject'] = subject
    msg.set_content(body)
    if in_reply_to:
            msg['In-Reply-To'] = in_reply_to
            msg['References']  = in_reply_to
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(GMAIL_USER, GMAIL_PASS)
        smtp.send_message(msg)
    print(f"[DEBUG] Email sent: subject='{subject}'")
    return msg['Message-ID']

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
        print(f"[DEBUG] Processing email with subject: {subj}")

        # Determine which target this reply belongs to
        target_key = None
        for key, (original_subject, _) in TARGETS.items():
            if f"Re: {original_subject}" in subj or original_subject in subj:
                target_key = key
                break
        
        if target_key is None:
            print(f"[DEBUG] Skipping unrelated email: {subj}")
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

# ─── PARSERS ───────────────────────────────────────────────────────────────────
def parse_xlsx(path: str):
    print(f"[DEBUG] parse_xlsx: reading file {path}")
    try:
        # Try different engines and handle various Excel formats
        if path.lower().endswith('.csv'):
            df = pd.read_csv(path)
        else:
            df = pd.read_excel(path, engine='openpyxl')
        records = df.to_dict(orient='records')
        print(f"[DEBUG] parse_xlsx: extracted {len(records)} records from {path}")
        return records
    except Exception as e:
        print(f"[ERROR] Failed to parse {path}: {e}")
        return []

def parse_body(key: str, body: str):
    out = {}
    if key == 'dot':
        m_email = re.search(r"Email ID\s*:\s*([\w\.-]+@[\w\.-]+)", body)
        if m_email: out['culprit_email'] = m_email.group(1).strip()
        m_phone = re.search(r"Phone Number\s*:\s*(\+?\d[\d\s-]+)", body)
        if m_phone: out['culprit_phone'] = m_phone.group(1).strip()
    elif key == 'bank':
        m_name = re.search(r"Account Holder's Full Name\s*:\s*(.+)", body)
        if m_name: out['account_holder_full_name'] = m_name.group(1).strip()
    elif key == 'payment':
        m_merchant = re.search(r"Registered Merchant Name\s*:\s*(.+)", body)
        if m_merchant: out['registered_merchant_name'] = m_merchant.group(1).strip()
    return out

# ─── MAIN WORKFLOW ─────────────────────────────────────────────────────────────
def run():
    profile    = load_profile()
    start_time = datetime.now()
    send_times = { key: start_time for key in TARGETS }
    replied    = { key: False for key in TARGETS }

    # Send all emails
    for key,(subject,tpl) in TARGETS.items():
        if not profile.get(f"sent_to_{key}" ,False):
            msg_id = send_email(subject, render(tpl, profile))
            profile[f"sent_to_{key}"] = True
            profile[f"message_id_{key}"] = msg_id
            
            save_profile(profile)

    # Poll for replies
    deadline      = start_time + timedelta(seconds=TIMEOUT)
    next_reminder = start_time + timedelta(seconds=REMINDER_INTERVAL)

    while datetime.now() < deadline and not all(replied.values()):
        # Check for all replies at once
        all_replies = fetch_all_replies(start_time)
        
        for key, reply_data in all_replies.items():
            if replied[key]:
                continue
                
            body = reply_data['body']
            files = reply_data['attachments']
            
            print(f"[DEBUG] run: key={key}, body={'yes' if body else 'no'}, files={len(files)} attachments")

            if not body and not files:
                continue

            # Parse the text reply if available
            if body:
                data = parse_body(key, body)
                section = {
                    'dot':     'platform_info',
                    'bank':    'account_info',
                    'payment': 'merchant_info',
                    'meta':    'platform_info'
                }[key]
                profile.setdefault(section, {}).update(data)

            # Parse any downloaded attachments
            if files:
                for fp in files:
                    print(f"[DEBUG] run: parsing downloaded file: {fp}")
                    try:
                        df = pd.read_excel(fp)

                        if key == 'dot':
                            row = df.iloc[0]
                            profile.setdefault('platform_info', {}).update({
                                "phone_number": row.get("Phone Number"),
                                "sim_holder_name": row.get("SIM Holder Name"),
                                "id_proof": row.get("ID Proof"),
                                "registered_address": row.get("Registered Address"),
                                "activation_date": str(row.get("Date of Activation")),
                                "service_provider": row.get("Service Provider"),
                                "sim_retailer": row.get("SIM Retailer")
                            })

                        elif key == 'payment':
                            row = df.iloc[0]
                            profile.setdefault('merchant_info', {}).update({
                                "upi_id": row.get("UPI ID"),
                                "merchant_name": row.get("Merchant Name"),
                                "bank": row.get("Bank"),
                                "account_holder": row.get("Account Holder"),
                                "registration_number": row.get("Registration No."),
                                "business_address": row.get("Business Address"),
                                "gstin": row.get("GSTIN")
                            })

                        elif key == 'bank':
                            clean_df = df[['Field', 'Value']].dropna()
                            bank_info = pd.Series(clean_df.Value.values, index=clean_df.Field).to_dict()
                            transactions = {
                                str(k.date() if isinstance(k, datetime) else k): v
                                for k, v in bank_info.items()
                                if isinstance(k, datetime)
                            }
                            bank_info_cleaned = {k: v for k, v in bank_info.items() if not isinstance(k, datetime)}
                            profile['account_info'] = {**bank_info_cleaned, "Recent Transactions": transactions}

                        elif key == 'meta':
                            row = df.iloc[0]
                            profile.setdefault('platform_info', {}).update({
                                "instagram_handles": row.get("Instagram Handles"),
                                "facebook_profiles": row.get("Facebook Pages / Profiles")
                            })

                    except Exception as e:
                        print(f"[ERROR] Failed to parse attachment for {key}: {e}")
            # Save updated profile after processing
            save_profile(profile)

            # Special follow‑up email for DOT
            if key == 'dot' and body:
                data = parse_body(key, body)
                ce = data.get('culprit_email', '<not found>')
                cp = data.get('culprit_phone', '<not found>')
                send_email(
                    "Culprit Contact Info from DOT",
                    f"Email: {ce}\nPhone: {cp}"
                )

            replied[key] = True

        # 2) Periodic threaded reminders
        now = datetime.now()
        if now >= next_reminder:
            for key, done in replied.items():
                if not done:
                    subject, tpl = TARGETS[key]
                    orig_msg_id = profile.get(f"message_id_{key}")
                    threaded_subject = f"Re: {subject}"
                    reminder_body = render(tpl, profile) + "\n\n**Reminder: Awaiting your reply**"
                    send_email(threaded_subject, reminder_body, in_reply_to=orig_msg_id)
                    print(f"[DEBUG] run: sent threaded reminder for {key} at {now.isoformat()}")
            next_reminder += timedelta(seconds=REMINDER_INTERVAL)

        # 3) Wait before next poll
        time.sleep(RETRY_INTERVAL)

    # Send final reminders for unreplied emails
    for key,done in replied.items():
        if not done:
            subject,tpl = TARGETS[key]
            send_email(subject+" (Final Reminder)", render(tpl,profile)+"\n\n**Final Reminder: Awaiting your reply**")

    print(f"[DEBUG] Final status: {replied}")

if __name__ == '__main__':
    run()