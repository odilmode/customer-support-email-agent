from database.models import *
from gmail.service import GmailService
from ai.categorizer import EmailCategorizer, EmailCategory, ImportanceLevel
from ai.rag import RAGSystem
import re
from typing import Optional, Dict
from sqlalchemy.orm import Session

class EmailProcessor:
    def __init__(self, db: Session):
        self.db = db
        self.categorizer = EmailCategorizer()
        self.rag = RAGSystem()
    
    def process_email(self, gmail_service: GmailService, gmail_account: GmailAccount, email: Dict):
        """Process incoming email based on category"""
        sender_email = self.extract_email(email['sender'])
        subject = email['subject']
        body = email['body']
        thread_id = email['thread_id']
        
        # Get or create email thread
        thread = self.db.query(EmailThread).filter_by(thread_id=thread_id).first()
        if not thread:
            category, importance = self.categorizer.categorize_email(subject, body)
            thread = EmailThread(
                thread_id=thread_id,
                gmail_account_id=gmail_account.id,
                sender_email=sender_email,
                category=category.value,
                status="active"
            )
            self.db.add(thread)
            self.db.commit()
        
        # Process based on category
        if thread.category == EmailCategory.QUESTION.value:
            self.process_question(gmail_service, gmail_account, email, thread)
        elif thread.category == EmailCategory.REFUND.value:
            self.process_refund_request(gmail_service, gmail_account, email, thread)
        else:
            self.process_other_email(gmail_account, email, thread)
    
    def process_question(self, gmail_service: GmailService, gmail_account: GmailAccount, email: Dict, thread: EmailThread):
        """Process question emails using RAG"""
        question = f"{email['subject']} {email['body']}"
        answer = self.rag.generate_answer(question)
        
        if answer:
            # Send answer back to customer
            gmail_service.send_reply(
                thread_id=email['thread_id'],
                to_email=self.extract_email(email['sender']),
                subject=email['subject'],
                body=answer
            )
            thread.status = "resolved"
        else:
            # Save as unhandled with high importance
            unhandled = UnhandledEmail(
                gmail_account_id=gmail_account.id,
                sender_email=self.extract_email(email['sender']),
                subject=email['subject'],
                content=email['body'],
                category=EmailCategory.QUESTION.value,
                importance=ImportanceLevel.HIGH.value
            )
            self.db.add(unhandled)
        
        self.db.commit()
    
    def process_refund_request(self, gmail_service: GmailService, gmail_account: GmailAccount, email: Dict, thread: EmailThread):
        """Process refund request emails"""
        sender_email = self.extract_email(email['sender'])
        body = email['body']
        
        # Extract order ID from email
        order_id = self.extract_order_id(body)
        
        if not order_id:
            # Ask for order ID
            reply = """
            Thank you for contacting us regarding your refund request. 
            To process your refund, please provide your order ID. 
            You can find this in your order confirmation email.
            """
            gmail_service.send_reply(
                thread_id=email['thread_id'],
                to_email=sender_email,
                subject=email['subject'],
                body=reply
            )
        else:
            # Check if order exists
            order = self.db.query(Order).filter_by(
                order_id=order_id,
                customer_email=sender_email
            ).first()
            
            if order:
                if order.status != "refund_requested":
                    # Mark order for refund
                    order.status = "refund_requested"
                    order.refund_requested_at = datetime.utcnow()
                    
                    reply = f"""
                    Thank you for your refund request for order {order_id}.
                    Your refund has been initiated and will be processed within 3 business days.
                    You will receive a confirmation email once the refund is complete.
                    """
                else:
                    reply = f"""
                    Your refund request for order {order_id} is already being processed.
                    It will be completed within 3 business days.
                    """
                
                gmail_service.send_reply(
                    thread_id=email['thread_id'],
                    to_email=sender_email,
                    subject=email['subject'],
                    body=reply
                )
                thread.status = "resolved"
            else:
                # Invalid order ID - check if this is a repeat
                existing_request = self.db.query(RefundRequest).filter_by(
                    sender_email=sender_email,
                    order_id=order_id
                ).first()
                
                if existing_request:
                    # Log repeat invalid request
                    new_request = RefundRequest(
                        gmail_account_id=gmail_account.id,
                        sender_email=sender_email,
                        order_id=order_id or "none_provided",
                        status="invalid_response"
                    )
                    self.db.add(new_request)
                else:
                    # First time invalid order ID
                    new_request = RefundRequest(
                        gmail_account_id=gmail_account.id,
                        sender_email=sender_email,
                        order_id=order_id,
                        status="not_found"
                    )
                    self.db.add(new_request)
                    
                    reply = f"""
                    We could not find order {order_id} associated with your email address.
                    Please double-check the order ID and try again. 
                    You can find your order ID in your confirmation email.
                    """
                    gmail_service.send_reply(
                        thread_id=email['thread_id'],
                        to_email=sender_email,
                        subject=email['subject'],
                        body=reply
                    )
        
        self.db.commit()
    
    def process_other_email(self, gmail_account: GmailAccount, email: Dict, thread: EmailThread):
        """Process other/nonsense emails"""
        _, importance = self.categorizer.categorize_email(email['subject'], email['body'])
        
        unhandled = UnhandledEmail(
            gmail_account_id=gmail_account.id,
            sender_email=self.extract_email(email['sender']),
            subject=email['subject'],
            content=email['body'],
            category=EmailCategory.OTHER.value,
            importance=importance.value
        )
        self.db.add(unhandled)
        self.db.commit()
        
        thread.status = "resolved"
        self.db.commit()
    
    def extract_email(self, sender_string: str) -> str:
        """Extract email address from sender string"""
        match = re.search(r'<(.+?)>', sender_string)
        if match:
            return match.group(1)
        elif '@' in sender_string:
            return sender_string.strip()
        return sender_string
    
    def extract_order_id(self, text: str) -> Optional[str]:
        """Extract order ID from email text"""
        # Common patterns for order IDs
        patterns = [
            r'order[:\s#]*([A-Z0-9]{6,})',
            r'order[:\s#]*(\d{6,})',
            r'#([A-Z0-9]{6,})',
            r'\b([A-Z]{2,3}\d{6,})\b',
            r'\b(\d{8,})\b'
        ]
        
        text_upper = text.upper()
        for pattern in patterns:
            match = re.search(pattern, text_upper)
            if match:
                return match.group(1)
        
        return None
