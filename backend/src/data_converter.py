import csv
import re
import pandas as pd
from typing import List, Dict, Any
from pathlib import Path


class ChatDataConverter:
    """Handles conversion of WhatsApp chat exports to structured formats."""
    
    def __init__(self):
        self.pattern = re.compile(r"^(\d{2}/\d{2}/\d{4}, \d{2}:\d{2}) - (\+\d{10,}): (.+)$")
    
    def convert_chat_to_csv(self, input_file: str, output_file: str) -> bool:
        """Convert WhatsApp chat export to CSV format."""
        try:
            messages = []
            current = {"timestamp": "", "mobile_number": "", "message": ""}
            
            with open(input_file, 'r', encoding='utf-8') as infile:
                for line in infile:
                    line = line.strip()
                    match = self.pattern.match(line)
                    if match:
                        # Save previous message if exists
                        if current["timestamp"]:
                            messages.append(current)
                        
                        # Start a new message
                        timestamp, mobile_number, message = match.groups()
                        current = {
                            "timestamp": timestamp,
                            "mobile_number": mobile_number,
                            "message": message
                        }
                    else:
                        # Continuation of the current message
                        current["message"] += " " + line
                
                # Append the last message
                if current["timestamp"]:
                    messages.append(current)
            
            # Write to CSV
            with open(output_file, 'w', newline='', encoding='utf-8') as outfile:
                writer = csv.writer(outfile)
                writer.writerow(['timestamp', 'mobile_number', 'message'])
                
                for msg in messages:
                    writer.writerow([msg["timestamp"], msg["mobile_number"], msg["message"]])
            
            print(f"Successfully converted {len(messages)} messages to {output_file}")
            return True
            
        except Exception as e:
            print(f"Error converting chat data: {e}")
            return False
