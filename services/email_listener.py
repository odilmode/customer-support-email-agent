import asyncio
import time
from database.models import *
from gmail.service import GmailService
from gmail.auth import GmailAuthManager
from agents.email_processor import EmailProcessor
from sqlalchemy.orm import Session
import os

class EmailListener:
    def __init__(self):
        self.auth_manager = GmailAuthManager()
        self.is_running = False
        self.processed_messages = set()  # Track processed message IDs
    
    async def start_listening(self):
        """Start listening for emails across all connected accounts"""
        self.is_running = True
        
        while self.is_running:
            try:
                db = SessionLocal()
                accounts = db.query(GmailAccount).filter_by(is_active=True).all()
                
                for account in accounts:
                    await self.check_account_emails(db, account)
                
                db.close()
                
                # Wait before next check (every 30 seconds)
                await asyncio.sleep(30)
                
            except Exception as e:
                print(f"Error in email listener: {e}")
                await asyncio.sleep(60)  # Wait longer on error
    
    async def check_account_emails(self, db: Session, account: GmailAccount):
        """Check emails for a specific account"""
        try:
            # Refresh token if needed
            if account.access_token:
                gmail_service = GmailService(
                    access_token=account.access_token,
                    client_id=os.getenv("GOOGLE_CLIENT_ID"),
                    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
                    refresh_token=account.refresh_token
                )
                
                # Get recent unread emails
                messages = gmail_service.get_messages("is:unread", max_results=10)
                processor = EmailProcessor(db)
                
                for message in messages:
                    message_id = message['id']
                    
                    # Skip if already processed
                    if message_id in self.processed_messages:
                        continue
                    
                    # Process the email
                    processor.process_email(gmail_service, account, message)
                    self.processed_messages.add(message_id)
                    
                    # Mark as read (optional)
                    # gmail_service.service.users().messages().modify(
                    #     userId='me', 
                    #     id=message_id,
                    #     body={'removeLabelIds': ['UNREAD']}
                    # ).execute()
                
        except Exception as e:
            print(f"Error checking emails for {account.email}: {e}")
    
    def stop_listening(self):
        """Stop the email listener"""
        self.is_running = False
