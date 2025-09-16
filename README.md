# Customer Support Email Agent 🤖📧

An intelligent email agent that automatically categorizes and responds to customer support emails using AI and RAG (Retrieval-Augmented Generation).

## ✨ Features

- **🔗 Gmail Integration**: Connect multiple Gmail accounts via OAuth2
- **🤖 AI Email Categorization**: Automatically categorizes emails into Questions, Refunds, or Other
- **📚 RAG-based Q&A**: Intelligent question answering using knowledge base search
- **💰 Refund Processing**: Automated order lookup and refund request handling
- **🌐 Web Interface**: Simple dashboard to manage connected accounts
- **🗄️ PostgreSQL Storage**: Persistent data storage for emails, orders, and threads
- **🚫 No API Dependencies**: Works completely offline with local AI fallbacks
- **⚡ Real-time Processing**: Continuous email monitoring every 30 seconds

## 🏗️ Architecture

```
├── agents/           # Email processing logic
├── ai/              # AI categorization and RAG system  
├── database/        # PostgreSQL models and schemas
├── gmail/           # Gmail API integration and OAuth
├── services/        # Background email listener service
└── main.py         # FastAPI web application
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL
- Gmail account
- Google Cloud Console project (for Gmail API)

### 1. Clone & Setup

```bash
git clone https://github.com/yourusername/customer-support-email-agent.git
cd customer-support-email-agent
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/support_db
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
OPENAI_API_KEY=your_openai_api_key  # Optional - has local fallback
CHROMA_PERSIST_DIRECTORY=./chroma_db
```

### 3. Google Cloud Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials
5. Add redirect URI: `http://localhost:8000/auth/callback`

### 4. Database Setup

```bash
# Create PostgreSQL database
createdb support_db

# Initialize with sample data
python setup.py
```

### 5. Run Application

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Visit `http://localhost:8000` to access the web interface.

## 📧 Email Processing Flow

### Question Emails
- Uses RAG system to search knowledge base
- Generates contextual responses
- Falls back to "unhandled" if no good match found

### Refund Requests  
- Extracts order IDs using regex patterns
- Validates against order database
- Processes refunds or requests valid order ID
- Tracks repeat invalid requests

### Other Emails
- Categorizes as spam, thank you notes, etc.
- Assigns importance levels (Low/Medium/High)
- Stores for manual review

## 🧪 Testing

Send test emails to your connected Gmail account:

**Question Test:**
```
Subject: How do I track my order?
Body: I want to check the status of my recent purchase.
```

**Refund Test:**  
```
Subject: Refund request
Body: I need a refund for order ORD123456
```

## 📊 API Endpoints

- `GET /` - Web interface
- `GET /accounts` - List connected Gmail accounts  
- `POST /accounts/{id}/toggle` - Connect/disconnect account
- `GET /stats` - System statistics
- `GET /unhandled-emails` - View unhandled emails

## 🔧 Configuration

### Local-Only Mode (No OpenAI)
The system works completely offline using:
- Rule-based email categorization
- Template-based response generation
- Local sentence transformers for semantic search

### With OpenAI Integration
- Enhanced categorization accuracy
- More natural response generation
- Automatic fallback to local processing

## 📁 Database Schema

- `gmail_accounts` - Connected Gmail accounts
- `orders` - Sample orders for refund processing
- `email_threads` - Email conversation tracking
- `unhandled_emails` - Emails requiring manual review
- `refund_requests` - Refund processing logs

## 🚀 Deployment

### Docker (Recommended)
```bash
# Build image
docker build -t email-agent .

# Run with docker-compose
docker-compose up -d
```

### Manual Deployment
- Set up PostgreSQL database
- Configure environment variables
- Use a process manager (PM2, systemd)
- Set up reverse proxy (nginx)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- Check the [Issues](https://github.com/yourusername/customer-support-email-agent/issues) page
- Create a new issue for bugs or feature requests
- Email: your.email@example.com

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [ChromaDB](https://www.trychroma.com/) - Vector database
- [Sentence Transformers](https://www.sbert.net/) - Semantic search
- [Gmail API](https://developers.google.com/gmail/api) - Email integration
