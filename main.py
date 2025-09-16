from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from database.models import *
from gmail.auth import GmailAuthManager
from services.email_listener import EmailListener
import asyncio
import uvicorn
import os

app = FastAPI(title="Customer Support Email Agent")

# Global email listener
email_listener = EmailListener()

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Initialize auth manager
auth_manager = GmailAuthManager()

@app.on_event("startup")
async def startup_event():
    """Start the email listener when the app starts"""
    asyncio.create_task(email_listener.start_listening())

@app.on_event("shutdown")
async def shutdown_event():
    """Stop the email listener when the app shuts down"""
    email_listener.stop_listening()

@app.get("/", response_class=HTMLResponse)
async def root():
    """Main page with simple UI"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Customer Support Email Agent</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .account { border: 1px solid #ddd; padding: 20px; margin: 10px 0; }
            button { padding: 10px 15px; margin: 5px; cursor: pointer; }
            .active { background-color: #4CAF50; color: white; }
            .inactive { background-color: #f44336; color: white; }
        </style>
    </head>
    <body>
        <h1>Customer Support Email Agent</h1>
        <div>
            <button onclick="connectGmail()">Connect Gmail Account</button>
            <button onclick="loadAccounts()">Refresh Accounts</button>
        </div>
        <div id="accounts"></div>
        
        <script>
            async function connectGmail() {
                const response = await fetch('/auth/gmail');
                const data = await response.json();
                window.location.href = data.auth_url;
            }
            
            async function loadAccounts() {
                const response = await fetch('/accounts');
                const accounts = await response.json();
                
                const accountsDiv = document.getElementById('accounts');
                accountsDiv.innerHTML = '<h2>Connected Accounts</h2>';
                
                accounts.forEach(account => {
                    const div = document.createElement('div');
                    div.className = 'account';
                    div.innerHTML = `
                        <h3>${account.email}</h3>
                        <p>Status: ${account.is_active ? 'Active' : 'Inactive'}</p>
                        <p>Connected: ${new Date(account.created_at).toLocaleDateString()}</p>
                        <button class="${account.is_active ? 'active' : 'inactive'}" 
                                onclick="toggleAccount(${account.id})">
                            ${account.is_active ? 'Disconnect' : 'Reconnect'}
                        </button>
                    `;
                    accountsDiv.appendChild(div);
                });
            }
            
            async function toggleAccount(accountId) {
                const response = await fetch(`/accounts/${accountId}/toggle`, {
                    method: 'POST'
                });
                if (response.ok) {
                    loadAccounts();
                }
            }
            
            // Load accounts on page load
            loadAccounts();
        </script>
    </body>
    </html>
    """

@app.get("/auth/gmail")
async def start_gmail_auth():
    """Start Gmail OAuth flow"""
    auth_url, flow = auth_manager.get_authorization_url()
    # Store flow in session (in production, use proper session management)
    return {"auth_url": auth_url}

@app.get("/auth/callback")
async def gmail_auth_callback(code: str, db: Session = Depends(get_db)):
    """Handle Gmail OAuth callback"""
    try:
        # Create a new flow for the callback
        auth_url, flow = auth_manager.get_authorization_url()
        tokens = auth_manager.exchange_code_for_tokens(code, flow)
        
        # Check if account already exists
        existing_account = db.query(GmailAccount).filter_by(email=tokens['email']).first()
        
        if existing_account:
            # Update tokens for existing account
            existing_account.access_token = tokens['access_token']
            existing_account.refresh_token = tokens['refresh_token']
            existing_account.is_active = True
        else:
            # Create new account
            new_account = GmailAccount(
                email=tokens['email'],
                access_token=tokens['access_token'],
                refresh_token=tokens['refresh_token'],
                is_active=True
            )
            db.add(new_account)
        
        db.commit()
        
        return RedirectResponse(url="/")
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Authentication failed: {str(e)}")

@app.get("/accounts")
async def get_accounts(db: Session = Depends(get_db)):
    """Get all connected Gmail accounts"""
    accounts = db.query(GmailAccount).all()
    return [
        {
            "id": acc.id,
            "email": acc.email,
            "is_active": acc.is_active,
            "created_at": acc.created_at
        }
        for acc in accounts
    ]

@app.post("/accounts/{account_id}/toggle")
async def toggle_account(account_id: int, db: Session = Depends(get_db)):
    """Toggle account active status"""
    account = db.query(GmailAccount).filter_by(id=account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    account.is_active = not account.is_active
    db.commit()
    
    return {"message": f"Account {'activated' if account.is_active else 'deactivated'}"}

@app.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get system statistics"""
    stats = {
        "total_accounts": db.query(GmailAccount).count(),
        "active_accounts": db.query(GmailAccount).filter_by(is_active=True).count(),
        "unhandled_emails": db.query(UnhandledEmail).count(),
        "high_priority_unhandled": db.query(UnhandledEmail).filter_by(importance="high").count(),
        "total_orders": db.query(Order).count(),
        "refund_requests": db.query(Order).filter_by(status="refund_requested").count(),
        "not_found_refunds": db.query(RefundRequest).filter_by(status="not_found").count()
    }
    return stats

@app.get("/unhandled-emails")
async def get_unhandled_emails(db: Session = Depends(get_db)):
    """Get unhandled emails for review"""
    emails = db.query(UnhandledEmail).order_by(UnhandledEmail.created_at.desc()).limit(50).all()
    return [
        {
            "id": email.id,
            "sender": email.sender_email,
            "subject": email.subject,
            "category": email.category,
            "importance": email.importance,
            "created_at": email.created_at
        }
        for email in emails
    ]
