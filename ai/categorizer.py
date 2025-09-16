import openai
import os
from typing import Dict, Tuple
from enum import Enum

class EmailCategory(Enum):
    QUESTION = "question"
    REFUND = "refund"
    OTHER = "other"

class ImportanceLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class EmailCategorizer:
    def __init__(self):
        openai.api_key = os.getenv("OPENAI_API_KEY")
    
    def categorize_email(self, subject: str, body: str) -> Tuple[EmailCategory, ImportanceLevel]:
        """Categorize email using OpenAI"""
        prompt = f"""
        Analyze the following email and categorize it into one of these categories:
        1. QUESTION - Customer asking for help, information, or support
        2. REFUND - Customer requesting a refund or return
        3. OTHER - Everything else (complaints, spam, nonsense, etc.)
        
        Also assess the importance level:
        - HIGH: Urgent issues, angry customers, payment problems
        - MEDIUM: Regular questions, standard refund requests
        - LOW: General inquiries, thank you messages
        
        Email Subject: {subject}
        Email Body: {body}
        
        Respond with only: CATEGORY,IMPORTANCE
        Example: QUESTION,HIGH
        """
        
        try:
            response = openai.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an email categorization assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=50,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip().split(',')
            category = EmailCategory(result[0].lower())
            importance = ImportanceLevel(result[1].lower())
            
            return category, importance
            
        except Exception as e:
            print(f"Error categorizing email: {e}")
            return EmailCategory.OTHER, ImportanceLevel.MEDIUM

