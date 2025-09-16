from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import os
import json

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.modify'
]

class GmailAuthManager:
    def __init__(self):
        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        
    def get_authorization_url(self):
        """Get OAuth2 authorization URL for user consent"""
        flow = InstalledAppFlow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost:8000/auth/callback"]
                }
            },
            SCOPES
        )
        flow.redirect_uri = "http://localhost:8000/auth/callback"
        authorization_url, _ = flow.authorization_url(prompt='consent')
        return authorization_url, flow
    
    def exchange_code_for_tokens(self, authorization_code, flow):
        """Exchange authorization code for access tokens"""
        flow.fetch_token(code=authorization_code)
        credentials = flow.credentials
        
        return {
            'access_token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'email': self.get_user_email(credentials)
        }
    
    def get_user_email(self, credentials):
        """Get user email from Gmail API"""
        service = build('gmail', 'v1', credentials=credentials)
        profile = service.users().getProfile(userId='me').execute()
        return profile['emailAddress']
    
    def refresh_access_token(self, refresh_token):
        """Refresh access token using refresh token"""
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.client_id,
            client_secret=self.client_secret
        )
        credentials.refresh(Request())
        return credentials.token
