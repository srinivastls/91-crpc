import smtplib
import imaplib
import email
import os
import time
import json
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional
import logging
import sqlite3
from dataclasses import dataclass
import threading
import schedule

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@dataclass
class EmailConfig:
    smtp_server: str
    smtp_port: int
    imap_server: str
    imap_port: int
    email: str
    password: str
    
@dataclass
class TrackedEmail:
    to_email: str
    subject: str
    message_id: str
    sent_time: datetime
    reply_deadline: datetime
    reminder_sent: bool = False
    reply_received: bool = False

class EmailTrackingSystem:
    def __init__(self, config: EmailConfig, db_path: str = "email_tracking.db"):
        self.config = config
        self.db_path = db_path
        self.setup_database()
        
    def setup_database(self):
        """Initialize SQLite database for tracking emails"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tracked_emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                to_email TEXT NOT NULL,
                subject TEXT NOT NULL,
                message_id TEXT UNIQUE NOT NULL,
                sent_time TEXT NOT NULL,
                reply_deadline TEXT NOT NULL,
                reminder_sent BOOLEAN DEFAULT FALSE,
                reply_received BOOLEAN DEFAULT FALSE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS email_attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                downloaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (message_id) REFERENCES tracked_emails (message_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def send_email(self, to_email: str, subject: str, body: str, 
                   reply_timeout_hours: int = 24, attachments: List[str] = None) -> str:
        """Send an email and add it to tracking system"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config.email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Generate unique message ID for tracking
            message_id = f"<{datetime.now().strftime('%Y%m%d%H%M%S')}.{hash(to_email + subject)}@tracking>"
            msg['Message-ID'] = message_id
            
            # Add body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add attachments if provided
            if attachments:
                for file_path in attachments:
                    if os.path.isfile(file_path):
                        with open(file_path, "rb") as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                            
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {os.path.basename(file_path)}'
                        )
                        msg.attach(part)
            
            # Send email
            with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
                server.starttls()
                server.login(self.config.email, self.config.password)
                server.send_message(msg)
            
            # Track the email
            self.add_tracked_email(
                to_email=to_email,
                subject=subject,
                message_id=message_id,
                reply_timeout_hours=reply_timeout_hours
            )
            
            logging.info(f"Email sent to {to_email} with subject: {subject}")
            return message_id
            
        except Exception as e:
            logging.error(f"Failed to send email: {str(e)}")
            raise
    
    def add_tracked_email(self, to_email: str, subject: str, message_id: str, 
                         reply_timeout_hours: int):
        """Add email to tracking database"""
        sent_time = datetime.now()
        reply_deadline = sent_time + timedelta(minutes=reply_timeout_hours)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO tracked_emails 
            (to_email, subject, message_id, sent_time, reply_deadline)
            VALUES (?, ?, ?, ?, ?)
        ''', (to_email, subject, message_id, sent_time.isoformat(), 
              reply_deadline.isoformat()))
        
        conn.commit()
        conn.close()
        
    def check_replies(self):
        """Check for replies to tracked emails"""
        try:
            # Connect to IMAP server
            with imaplib.IMAP4_SSL(self.config.imap_server, self.config.imap_port) as mail:
                mail.login(self.config.email, self.config.password)
                mail.select('INBOX')
                
                # Search for unread emails
                typ, data = mail.search(None, 'UNSEEN')
                
                for num in data[0].split():
                    typ, data = mail.fetch(num, '(RFC822)')
                    email_body = data[0][1]
                    email_message = email.message_from_bytes(email_body)
                    
                    # Check if this is a reply to a tracked email
                    self.process_reply(email_message)
                    
                    # Mark as read
                    mail.store(num, '+FLAGS', '\\Seen')
                    
        except Exception as e:
            logging.error(f"Error checking replies: {str(e)}")
    
    def process_reply(self, email_message):
        """Process a reply email and download attachments"""
        try:
            # Get email details
            from_email = email_message.get('From')
            subject = email_message.get('Subject', '')
            in_reply_to = email_message.get('In-Reply-To', '')
            references = email_message.get('References', '')
            
            # Find the original tracked email
            original_message_id = self.extract_original_message_id(in_reply_to, references)
            
            if original_message_id:
                # Mark as replied in database
                self.mark_reply_received(original_message_id)
                
                # Download attachments
                self.download_attachments(email_message, original_message_id)
                
                logging.info(f"Reply received from {from_email} for message {original_message_id}")
                
        except Exception as e:
            logging.error(f"Error processing reply: {str(e)}")
    
    def extract_original_message_id(self, in_reply_to: str, references: str) -> Optional[str]:
        """Extract original message ID from reply headers"""
        # Check In-Reply-To header first
        if in_reply_to and '@tracking>' in in_reply_to:
            return in_reply_to.strip('<>')
            
        # Check References header
        if references:
            for ref in references.split():
                if '@tracking>' in ref:
                    return ref.strip('<>')
                    
        return None
    
    def mark_reply_received(self, message_id: str):
        """Mark an email as replied in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        print(f"Marking reply received for message ID: {message_id}")
        cursor.execute('''
            UPDATE tracked_emails 
            SET reply_received = TRUE 
            WHERE message_id = ?
        ''', (message_id,))
        
        conn.commit()
        conn.close()
    
    def download_attachments(self, email_message, original_message_id: str):
        """Download attachments from reply email"""
        attachments_dir = "downloads"
        os.makedirs(attachments_dir, exist_ok=True)
        
        for part in email_message.walk():
            if part.get_content_disposition() == 'attachment':
                filename = part.get_filename()
                if filename:
                    # Create safe filename
                    safe_filename = "".join(c for c in filename if c.isalnum() or c in (' ', '.', '_')).rstrip()
                    file_path = os.path.join(attachments_dir, f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe_filename}")
                    
                    # Save attachment
                    with open(file_path, 'wb') as f:
                        f.write(part.get_payload(decode=True))
                    
                    # Record in database
                    self.record_attachment(original_message_id, filename, file_path)
                    
                    logging.info(f"Downloaded attachment: {filename} -> {file_path}")
    
    def record_attachment(self, message_id: str, filename: str, file_path: str):
        """Record downloaded attachment in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO email_attachments 
            (message_id, filename, file_path)
            VALUES (?, ?, ?)
        ''', (message_id, filename, file_path))
        
        conn.commit()
        conn.close()
    
    def send_reminder_emails(self):
        """Send reminder emails for overdue responses"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Find overdue emails that haven't received replies or reminders
        cursor.execute('''
            SELECT to_email, subject, message_id, sent_time, reply_deadline
            FROM tracked_emails
            WHERE reply_received = FALSE 
              AND reminder_sent = FALSE 
              AND datetime(reply_deadline) < datetime('now')
        ''')
        print("Checking for overdue emails...")
        overdue_emails = cursor.fetchall()
        print("Overdue emails found:", overdue_emails)
        for to_email, subject, message_id, sent_time, reply_deadline in overdue_emails:
            try:
                # Send reminder
                reminder_subject = f"Reminder: {subject}"
                reminder_body = f"""
This is a reminder regarding the email sent on {sent_time}.

Original Subject: {subject}

We haven't received a response yet. Please reply at your earliest convenience.

Thank you.
                """
                
                self.send_simple_email(to_email, reminder_subject, reminder_body)
                
                # Mark reminder as sent
                cursor.execute('''
                    UPDATE tracked_emails 
                    SET reminder_sent = TRUE 
                    WHERE message_id = ?
                ''', (message_id,))
                
                logging.info(f"Reminder sent to {to_email} for subject: {subject}")
                
            except Exception as e:
                logging.error(f"Failed to send reminder to {to_email}: {str(e)}")
        
        conn.commit()
        conn.close()
    
    def send_simple_email(self, to_email: str, subject: str, body: str):
        """Send a simple email without tracking"""
        msg = MIMEMultipart()
        msg['From'] = self.config.email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
            server.starttls()
            server.login(self.config.email, self.config.password)
            server.send_message(msg)
    
    def get_tracking_status(self) -> List[Dict]:
        """Get status of all tracked emails"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT to_email, subject, message_id, sent_time, reply_deadline,
                   reminder_sent, reply_received
            FROM tracked_emails
            ORDER BY sent_time DESC
        ''')
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'to_email': row[0],
                'subject': row[1],
                'message_id': row[2],
                'sent_time': row[3],
                'reply_deadline': row[4],
                'reminder_sent': row[5],
                'reply_received': row[6]
            })
        
        conn.close()
        return results
    
    def start_monitoring(self, check_interval_minutes: int = 1):
        """Start the monitoring system"""
        def monitor():
            while True:
                try:
                    self.check_replies()
                    self.send_reminder_emails()
                    time.sleep(check_interval_minutes * 60)
                except Exception as e:
                    logging.error(f"Error in monitoring loop: {str(e)}")
                    time.sleep(60)  # Wait 1 minute before retrying
        
        # Start monitoring in a separate thread
        monitor_thread = threading.Thread(target=monitor, daemon=True)
        monitor_thread.start()
        logging.info(f"Email monitoring started (checking every {check_interval_minutes} minutes)")
        
        return monitor_thread

# Example usage
if __name__ == "__main__":
    # Configuration
    config = EmailConfig(
        smtp_server="smtp.gmail.com",
        smtp_port=587,
        imap_server="imap.gmail.com",
        imap_port=993,
        email="aiandhrapolice@gmail.com",
        password="tiwvmdauashsxfgz"  # Use app password for Gmail
    )
    
    # Initialize system
    email_system = EmailTrackingSystem(config)
    
    # Send a tracked email
    message_id = email_system.send_email(
        to_email="lakshmisrinivas365@gmail.com",
        subject="Test Email with Tracking",
        body="This is a test email. Please reply to confirm receipt.",
        reply_timeout_hours=2  # Send reminder after 2 hours if no reply
    )
    
    # Start monitoring
    monitor_thread = email_system.start_monitoring(check_interval_minutes=1)
    
    # Keep the program running
    try:
        while True:
            # Print status every 30 seconds
            time.sleep(30)
            status = email_system.get_tracking_status()
            print(f"\nTracking Status ({len(status)} emails):")
            for email_status in status[:5]:  # Show last 5 emails
                print(f"  To: {email_status['to_email']}")
                print(f"  Subject: {email_status['subject']}")
                print(f"  Reply Received: {email_status['reply_received']}")
                print(f"  Reminder Sent: {email_status['reminder_sent']}")
                print("  ---")
    except KeyboardInterrupt:
        print("\nStopping email monitoring system...")