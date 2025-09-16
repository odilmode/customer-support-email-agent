from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class GmailAccount(Base):
    __tablename__ = "gmail_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    access_token = Column(Text)
    refresh_token = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, unique=True, index=True)
    customer_email = Column(String, index=True)
    amount = Column(String)  # Store as string to avoid decimal issues
    status = Column(String, default="completed")  # completed, refund_requested, refunded
    created_at = Column(DateTime, default=datetime.utcnow)
    refund_requested_at = Column(DateTime, nullable=True)

class UnhandledEmail(Base):
    __tablename__ = "unhandled_emails"
    
    id = Column(Integer, primary_key=True, index=True)
    gmail_account_id = Column(Integer, ForeignKey("gmail_accounts.id"))
    sender_email = Column(String, index=True)
    subject = Column(String)
    content = Column(Text)
    category = Column(String)  # question, other, nonsense
    importance = Column(String)  # low, medium, high
    created_at = Column(DateTime, default=datetime.utcnow)
    
    gmail_account = relationship("GmailAccount")

class RefundRequest(Base):
    __tablename__ = "refund_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    gmail_account_id = Column(Integer, ForeignKey("gmail_accounts.id"))
    sender_email = Column(String, index=True)
    order_id = Column(String, index=True)
    status = Column(String)  # not_found, invalid_response
    created_at = Column(DateTime, default=datetime.utcnow)
    
    gmail_account = relationship("GmailAccount")

class EmailThread(Base):
    __tablename__ = "email_threads"
    
    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(String, unique=True, index=True)
    gmail_account_id = Column(Integer, ForeignKey("gmail_accounts.id"))
    sender_email = Column(String, index=True)
    category = Column(String)
    status = Column(String)  # active, resolved
    last_message_at = Column(DateTime, default=datetime.utcnow)
    
    gmail_account = relationship("GmailAccount")

# Create all tables
Base.metadata.create_all(bind=engine)
