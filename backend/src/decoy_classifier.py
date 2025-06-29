from datetime import timedelta
from collections import defaultdict
from typing import Dict, List, Tuple, Set
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import PromptTemplate


class DecoyClassifier:
    """Classifies users as potential decoy agents based on message patterns."""
    
    def __init__(self, azure_endpoint: str, api_key: str, api_version: str, deployment_name: str):
        self.azure_openai = AzureChatOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version,
            azure_deployment=deployment_name,
            temperature=0,
            max_tokens=512
        )
        
        self.prompt_template = PromptTemplate.from_template(
            """You are analyzing a short cluster of messages from one user in a group chat.

            Definition:
            A decoy agent is someone who BOTH:
            1) Claims they personally GOT PAID or RECEIVED MONEY (not that they made a payment) WITHOUT having previously asked questions or expressed doubts in the chat, AND
            2) Indirectly supports or endorses the opportunity through positive statements about the process, person, or outcome,

            with these statements happening in the same message or within a short time window.

            Key distinction: 
            - Genuine users typically ask questions, express concerns, or show skepticism BEFORE claiming they got paid/received money
            - Decoy agents make unsolicited claims about getting paid/receiving payouts without any prior questioning or doubt in their message history
            - Users who mention they MADE A PAYMENT or PAID MONEY are likely genuine customers, NOT decoys

            Below is the cluster of messages:

            ------------------------
            {messages}
            ------------------------

            Analyze the user's message pattern:
            - Did they claim they GOT PAID/RECEIVED MONEY without prior questions/concerns? If yes, potential decoy.
            - Did they mention they MADE A PAYMENT/PAID MONEY? If yes, likely genuine customer, NOT decoy.

            If these messages show that the user claims they GOT PAID/RECEIVED MONEY WITHOUT prior questioning AND provides indirect support/endorsement, classify as 'decoy'.
            If not, classify as 'not_decoy'.

            Respond with just one word: decoy OR not_decoy.
            """
        )
    
    def classify_user_messages(self, user_messages: List[Tuple], mobile: str) -> str:
        """Classify a user's messages as decoy or not_decoy."""
        msg_list = sorted(user_messages, key=lambda x: x[0])  # sort by time
        decoy_votes = 0
        total_clusters = 0
        
        i = 0
        while i < len(msg_list):
            cluster = [msg_list[i]]
            j = i + 1
            
            # Add messages within 1 hour window
            while j < len(msg_list):
                delta = msg_list[j][0] - msg_list[j-1][0]
                if delta <= timedelta(hours=1):
                    cluster.append(msg_list[j])
                    j += 1
                else:
                    break
            
            # Format cluster text
            cluster_text = "\n".join([f"[{ts.strftime('%Y-%m-%d %H:%M')}] {msg}" for ts, msg in cluster])
            prompt = self.prompt_template.format(messages=cluster_text)
            
            try:
                response = self.azure_openai.invoke(prompt).content.strip().lower()
                first_word = response.split()[0]
                if "decoy" in first_word and "not" not in first_word:
                    decoy_votes += 1
            except Exception as e:
                print(f"Error classifying {mobile}: {e}")
            
            total_clusters += 1
            i = j
        
        if total_clusters > 0 and decoy_votes > 0:
            return "decoy"
        else:
            return "not_decoy"
    
    def classify_all_users(self, user_messages: Dict[str, List[Tuple]], admin_numbers: Set[str]) -> Dict[str, str]:
        """Classify all users in the chat."""
        results = {}
        total_users = len(user_messages)
        
        print(f"Classifying {total_users} users for decoy behavior...")
        
        for idx, (mobile, msg_list) in enumerate(user_messages.items()):
            if idx % 10 == 0:  # Progress indicator
                print(f"Progress: {idx+1}/{total_users}")
            
            if mobile in admin_numbers:
                results[mobile] = "admin"
                continue
            
            classification = self.classify_user_messages(msg_list, mobile)
            results[mobile] = classification
        
        # Count results
        decoy_count = sum(1 for v in results.values() if v == "decoy")
        admin_count = sum(1 for v in results.values() if v == "admin")
        
        print(f"Classification complete: {decoy_count} decoys, {admin_count} admins, {total_users - decoy_count - admin_count} regular users")
        return results
