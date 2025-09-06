#!/usr/bin/env python3
"""
AI-Powered Communication Assistant - Google Colab Setup Script
This script sets up the entire AI email assistant system in Google Colab
"""

import os
import subprocess
import sys
from getpass import getpass

def print_header():
    print("="*60)
    print("🤖 AI-Powered Communication Assistant - Colab Setup")
    print("="*60)
    print()

def install_system_packages():
    """Install system-level packages"""
    print("📦 Installing system packages...")
    
    # Install required system packages
    subprocess.run(["apt-get", "update", "-qq"], check=True)
    subprocess.run(["apt-get", "install", "-y", "-qq", "build-essential"], check=True)
    
    print("✅ System packages installed")

def install_python_packages():
    """Install Python dependencies"""
    print("🐍 Installing Python packages...")
    
    packages = [
        "openai==1.6.1",
        "transformers==4.37.0",
        "torch==2.1.0",
        "langchain==0.1.4",
        "langchain-openai==0.0.5",
        "chromadb==0.4.24",
        "fastapi==0.108.0",
        "uvicorn[standard]==0.25.0",
        "pandas==2.1.4",
        "numpy==1.24.3",
        "scikit-learn==1.3.2",
        "email-validator==2.1.0",
        "python-dotenv==1.0.0",
        "sentence-transformers==2.2.2",
        "nltk==3.8.1",
        "textblob==0.17.1",
        "pyngrok==6.0.0",
        "nest-asyncio==1.5.8"
    ]
    
    for package in packages:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", package], check=True)
    
    # Download required NLTK data
    import nltk
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('vader_lexicon', quiet=True)
    
    print("✅ Python packages installed")

def setup_environment():
    """Setup environment variables"""
    print("🔧 Setting up environment...")
    
    # Get user credentials
    print("\n📧 Please provide your email credentials:")
    email_username = input("Gmail address: ")
    email_password = getpass("Gmail app password (input hidden): ")
    
    print("\n🤖 Please provide your OpenAI API key:")
    openai_key = getpass("OpenAI API key (input hidden): ")
    
    # Set environment variables
    os.environ["EMAIL_USERNAME"] = email_username
    os.environ["EMAIL_PASSWORD"] = email_password
    os.environ["OPENAI_API_KEY"] = openai_key
    os.environ["DATABASE_URL"] = "sqlite:///./email_assistant.db"
    os.environ["API_HOST"] = "0.0.0.0"
    os.environ["API_PORT"] = "8000"
    
    print("✅ Environment configured")

def create_project_structure():
    """Create the project directory structure"""
    print("📁 Creating project structure...")
    
    # Create directories
    dirs = [
        "ai_email_assistant",
        "ai_email_assistant/backend",
        "ai_email_assistant/backend/src",
        "ai_email_assistant/backend/src/email_processing",
        "ai_email_assistant/backend/src/ai_models",
        "ai_email_assistant/backend/src/api",
        "ai_email_assistant/data",
        "ai_email_assistant/data/knowledge_base",
        "ai_email_assistant/logs"
    ]
    
    for dir_path in dirs:
        os.makedirs(dir_path, exist_ok=True)
    
    print("✅ Project structure created")

def create_source_files():
    """Create the main source files"""
    print("📝 Creating source files...")
    
    # Create the main FastAPI app
    fastapi_code = '''
import os
import sys
sys.path.append("/content/ai_email_assistant/backend/src")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Email Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class EmailResponse(BaseModel):
    id: str
    subject: str
    sender: str
    date: str
    body: str
    sentiment: str
    priority: str
    ai_response: str = ""

@app.get("/")
async def root():
    return {"message": "AI Email Assistant API is running!"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/emails", response_model=List[EmailResponse])
async def get_emails():
    # Demo data for Colab
    demo_emails = [
        EmailResponse(
            id="1",
            subject="Login Issue - Urgent Help Needed",
            sender="customer@example.com",
            date="2025-09-06T10:00:00Z",
            body="I can't log into my account and need immediate assistance!",
            sentiment="negative",
            priority="urgent",
            ai_response="I understand your frustration with the login issue. Let me help you resolve this immediately..."
        ),
        EmailResponse(
            id="2", 
            subject="Thank you for great service",
            sender="happy@example.com",
            date="2025-09-06T09:30:00Z",
            body="Just wanted to say thanks for the excellent customer support!",
            sentiment="positive",
            priority="normal",
            ai_response="Thank you so much for your kind words! We're delighted to hear about your positive experience..."
        )
    ]
    return demo_emails

@app.get("/api/dashboard/stats")
async def get_stats():
    return {
        "total_emails": 25,
        "emails_today": 8,
        "pending_emails": 5,
        "resolved_emails": 20,
        "sentiment_breakdown": {"positive": 10, "neutral": 8, "negative": 7},
        "priority_breakdown": {"urgent": 3, "high": 5, "normal": 15, "low": 2}
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''
    
    with open("/content/ai_email_assistant/backend/src/main.py", "w") as f:
        f.write(fastapi_code)
    
    # Create knowledge base files
    faq_content = '''
Frequently Asked Questions

Q: How do I reset my password?
A: Click the "Forgot Password" link and enter your email address.

Q: How do I contact support?
A: Email us at support@company.com or use live chat.

Q: What are your business hours?
A: We're available 24/7 via email, live chat Mon-Fri 9 AM - 6 PM EST.
'''
    
    with open("/content/ai_email_assistant/data/knowledge_base/faq.txt", "w") as f:
        f.write(faq_content)
    
    print("✅ Source files created")

def setup_ngrok():
    """Setup ngrok for public URL"""
    print("🌐 Setting up ngrok for public access...")
    
    try:
        from pyngrok import ngrok
        
        # Kill existing tunnels
        ngrok.kill()
        
        # Create tunnel
        tunnel = ngrok.connect(8000, "http")
        public_url = tunnel.public_url
        
        print(f"✅ Public URL created: {public_url}")
        print(f"📱 API accessible at: {public_url}/api/emails")
        print(f"📊 Dashboard stats: {public_url}/api/dashboard/stats")
        
        return public_url
        
    except Exception as e:
        print(f"⚠️ Error setting up ngrok: {e}")
        print("You can still access the API locally at http://localhost:8000")
        return "http://localhost:8000"

def start_server():
    """Start the FastAPI server"""
    print("🚀 Starting AI Email Assistant server...")
    
    import nest_asyncio
    nest_asyncio.apply()
    
    # Change to the project directory
    os.chdir("/content/ai_email_assistant/backend/src")
    
    # Start the server in background
    import threading
    import uvicorn
    
    def run_server():
        uvicorn.run("main:app", host="0.0.0.0", port=8000, log_level="info")
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Give server time to start
    import time
    time.sleep(5)
    
    print("✅ Server started successfully!")

def create_demo_dashboard():
    """Create a simple HTML dashboard"""
    dashboard_html = '''
<!DOCTYPE html>
<html>
<head>
    <title>AI Email Assistant Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; color: #1976d2; margin-bottom: 30px; }
        .card { background: white; padding: 20px; margin: 15px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .stats { display: flex; gap: 20px; flex-wrap: wrap; }
        .stat-card { flex: 1; min-width: 200px; text-align: center; }
        .stat-number { font-size: 2em; font-weight: bold; color: #1976d2; }
        .email-list { margin-top: 20px; }
        .email-item { padding: 15px; border-left: 4px solid #1976d2; margin: 10px 0; background: #f9f9f9; }
        .sentiment-positive { border-left-color: #4caf50; }
        .sentiment-negative { border-left-color: #f44336; }
        .sentiment-neutral { border-left-color: #ff9800; }
        .btn { background: #1976d2; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        .btn:hover { background: #1565c0; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 AI Email Assistant Dashboard</h1>
            <p>Intelligent email management with AI-powered responses</p>
        </div>
        
        <div class="card">
            <h3>📊 Statistics</h3>
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-number">25</div>
                    <div>Total Emails</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">8</div>
                    <div>Today</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">5</div>
                    <div>Pending</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">20</div>
                    <div>Resolved</div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h3>📧 Recent Emails</h3>
            <div class="email-list">
                <div class="email-item sentiment-negative">
                    <h4>Login Issue - Urgent Help Needed</h4>
                    <p><strong>From:</strong> customer@example.com</p>
                    <p><strong>Sentiment:</strong> Negative | <strong>Priority:</strong> Urgent</p>
                    <p>I can't log into my account and need immediate assistance!</p>
                    <button class="btn" onclick="showResponse('negative')">View AI Response</button>
                </div>
                <div class="email-item sentiment-positive">
                    <h4>Thank you for great service</h4>
                    <p><strong>From:</strong> happy@example.com</p>
                    <p><strong>Sentiment:</strong> Positive | <strong>Priority:</strong> Normal</p>
                    <p>Just wanted to say thanks for the excellent customer support!</p>
                    <button class="btn" onclick="showResponse('positive')">View AI Response</button>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h3>🔗 API Endpoints</h3>
            <p><strong>Base URL:</strong> <span id="api-url">Loading...</span></p>
            <ul>
                <li><code>GET /api/emails</code> - Get all emails with AI analysis</li>
                <li><code>GET /api/dashboard/stats</code> - Get dashboard statistics</li>
                <li><code>GET /health</code> - Health check</li>
            </ul>
            <button class="btn" onclick="testAPI()">Test API Connection</button>
        </div>
    </div>
    
    <script>
        function showResponse(sentiment) {
            if (sentiment === 'negative') {
                alert("AI Response: I understand your frustration with the login issue. Let me help you resolve this immediately. Please try resetting your password using the 'Forgot Password' link. If that doesn't work, I'll escalate this to our technical team right away.");
            } else {
                alert("AI Response: Thank you so much for your kind words! We're delighted to hear about your positive experience with our customer support. Your feedback means a lot to our team and motivates us to continue providing excellent service.");
            }
        }
        
        async function testAPI() {
            try {
                const response = await fetch('/health');
                const data = await response.json();
                alert('API Connection Successful!\\nStatus: ' + data.status + '\\nTime: ' + data.timestamp);
            } catch (error) {
                alert('API Connection Failed: ' + error.message);
            }
        }
        
        // Set API URL
        document.getElementById('api-url').textContent = window.location.origin;
    </script>
</body>
</html>
'''
    
    with open("/content/ai_email_assistant/dashboard.html", "w") as f:
        f.write(dashboard_html)
    
    print("✅ Demo dashboard created")

def main():
    """Main setup function"""
    print_header()
    
    try:
        install_system_packages()
        install_python_packages()
        setup_environment()
        create_project_structure()
        create_source_files()
        create_demo_dashboard()
        start_server()
        public_url = setup_ngrok()
        
        print("\n" + "="*60)
        print("🎉 AI Email Assistant Setup Complete!")
        print("="*60)
        print(f"🌐 Public URL: {public_url}")
        print(f"📱 API Endpoints: {public_url}/docs")
        print(f"📊 Dashboard: {public_url}/dashboard.html")
        print(f"💻 Local Dashboard: file:///content/ai_email_assistant/dashboard.html")
        print("\n📚 Next Steps:")
        print("1. Test the API endpoints using the interactive docs")
        print("2. Customize the knowledge base in data/knowledge_base/")
        print("3. Modify the source code for your specific needs")
        print("4. Add real email processing by updating credentials")
        print("\n⚠️ Note: This is a demo setup. For production use:")
        print("- Set up proper authentication and security")
        print("- Use a production database (PostgreSQL)")
        print("- Implement proper email sending capabilities")
        print("- Add monitoring and logging")
        
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        print("Please check the error message and try again.")

if __name__ == "__main__":
    main()
'''

# Run the setup
exec(open('/content/setup.py').read()) if '/content/setup.py' exists else main()