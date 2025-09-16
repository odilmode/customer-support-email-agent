from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64
import json
from typing import List, Dict
import re

class GmailService:
    def __init__(self, access_token: str, client_id: str, client_secret: str, refresh_token: str = None):
        self.credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret
        )
        self.service = build('gmail', 'v1', credentials=self.credentials)
    
    def get_messages(self, query: str = "", max_results: int = 10) -> List[Dict]:
        """Get messages from Gmail"""
        try:
            results = self.service.users().messages().list(
                userId='me', 
                q=query, 
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            detailed_messages = []
            
            for message in messages:
                msg = self.service.users().messages().get(
                    userId='me', 
                    id=message['id'],
                    format='full'
                ).execute()
                detailed_messages.append(self.parse_message(msg))
            
            return detailed_messages
        except Exception as error:
            print(f'An error occurred: {error}')
            return []
    
    def parse_message(self, message: Dict) -> Dict:
        """Parse Gmail message to extract relevant information"""
        headers = message['payload'].get('headers', [])
        
        # Extract headers
        sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        date = next((h['value'] for h in headers if h['name'] == 'Date'), '')
        
        # Extract body
        body = self.extract_body(message['payload'])
        
        return {
            'id': message['id'],
            'thread_id': message['threadId'],
            'sender': sender,
            'subject': subject,
            'date': date,
            'body': body,
            'snippet': message.get('snippet', '')
        }
    
    def extract_body(self, payload: Dict) -> str:
        """Extract email body from message payload"""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body']['data']
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                    break
                elif part['mimeType'] == 'text/html':
                    data = part['body']['data']
                    html_body = base64.urlsafe_b64decode(data).decode('utf-8')
                    # Simple HTML to text conversion
                    body = re.sub('<[^<]+?>', '', html_body)
                    break
        elif payload['body'].get('data'):
            data = payload['body']['data']
            body = base64.urlsafe_b64decode(data).decode('utf-8')
        
        return body.strip()
    
    def send_reply(self, thread_id: str, to_email: str, subject: str, body: str):
        """Send a reply email"""
        try:
            message = MIMEMultipart()
            message['to'] = to_email
            message['subject'] = f"Re: {subject}"
            message.attach(MIMEText(body, 'plain'))
            
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            send_message = {
                'raw': raw,
                'threadId': thread_id
            }
            
            result = self.service.users().messages().send(
                userId='me', 
                body=send_message
            ).execute()
            
            return result
        except Exception as error:
            print(f'An error occurred sending reply: {error}')
            return None
