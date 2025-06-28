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

# ─── CONFIG ────────────────────────────────────────────────────────────────────
GMAIL_USER     = "aiandhrapolice@gmail.com"
GMAIL_PASS     = "tiwvmdauashsxfgz"
JSON_PATH      = "scammer_profile.json"

RETRY_INTERVAL = 300      # seconds between inbox checks
TIMEOUT        = 3600     # seconds total wait before reminders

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
1.	Account Holder’s Full Name

2.	Father’s Name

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
        "Request for Social Media Account Details and Login Metadata – Section 91 CrPC & 69(A) IT Act",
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
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_profile(profile):
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(profile, f, indent=4, ensure_ascii=False)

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
def send_email(subject: str, body: str):
    msg = EmailMessage()
    msg['From']    = GMAIL_USER
    msg['To']      = "bhuvan.maddala@gmail.com"
    msg['Subject'] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(GMAIL_USER, GMAIL_PASS)
        smtp.send_message(msg)

# ─── IMAP FETCH & ATTACHMENTS ──────────────────────────────────────────────────
def fetch_reply(since: datetime, original_subject: str):
    subj_ascii = original_subject.encode('ascii', 'ignore').decode('ascii')
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(GMAIL_USER, GMAIL_PASS)
    mail.select('INBOX')
    date_str = since.strftime('%d-%b-%Y')

    try:
        typ, data = mail.search(
            None,
            'SINCE', date_str,
            'HEADER', 'Subject', f"Re: {subj_ascii}"
        )
    except imaplib.IMAP4.error:
        return None, []

    for num in data[0].split():
        typ, msg_data = mail.fetch(num, '(RFC822)')
        msg = BytesParser(policy=policy.default).parsebytes(msg_data[0][1])

        body = "".join(
            part.get_content()
            for part in msg.walk()
            if part.get_content_type() == 'text/plain'
        )

        files = []
        for att in msg.iter_attachments():
            fn = att.get_filename() or ""
            if fn.lower().endswith('.xlsx'):
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
                tmp.write(att.get_content())
                tmp.close()
                files.append(tmp.name)

        return body, files

    return None, []

# ─── PARSERS ───────────────────────────────────────────────────────────────────
def parse_xlsx(path: str):
    df = pd.read_excel(path, engine='openpyxl')
    return df.to_dict(orient='records')

def parse_body(key: str, body: str):
    out = {}
    if key == 'dot':
        m_email = re.search(r"Email ID\s*:\s*([\w\.-]+@[\w\.-]+)", body)
        if m_email: out['culprit_email'] = m_email.group(1).strip()
        m_phone = re.search(r"Phone Number\s*:\s*(\+?\d[\d\s-]+)", body)
        if m_phone: out['culprit_phone'] = m_phone.group(1).strip()
    elif key == 'bank':
        m_name = re.search(r"Account Holder’s Full Name\s*:\s*(.+)", body)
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

    # Send all emails immediately
    for key, (subject, tpl) in TARGETS.items():
        if not profile.get(f"sent_to_{key}", False):
            send_email(subject, render(tpl, profile))
            mark_sent(profile, key)

    # Poll for replies up to TIMEOUT
    deadline = start_time + timedelta(seconds=TIMEOUT)
    while datetime.now() < deadline and not all(replied.values()):
        for key, (subject, _) in TARGETS.items():
            if replied[key]:
                continue
            body, files = fetch_reply(send_times[key], subject)
            if not body:
                continue

            data = parse_body(key, body)
            section = {
                'dot':     'platform_info',
                'bank':    'account_info',
                'payment': 'merchant_info',
                'meta':    'platform_info'
            }[key]
            profile[section].update(data)

            if files:
                records = []
                for fp in files:
                    records += parse_xlsx(fp)
                    os.unlink(fp)
                profile[f"{section}_attachments"] = records

            save_profile(profile)

            if key == 'dot':
                ce = data.get('culprit_email','<not found>')
                cp = data.get('culprit_phone','<not found>')
                send_email("Culprit Contact Info from DOT", f"Email: {ce}\nPhone: {cp}")

            replied[key] = True

        time.sleep(RETRY_INTERVAL)

    # Send reminders for any not replied
    for key, done in replied.items():
        if not done:
            subject, tpl = TARGETS[key]
            send_email(subject + " (Reminder)", render(tpl, profile) + "\n\n*Reminder: Awaiting your reply*")

if __name__ == "__main__":
    run()