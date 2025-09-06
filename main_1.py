from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import List, Dict, Optional
import asyncio
import os
import logging
from datetime import datetime, timedelta

# Import our modules
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from email_processing.gmail_client import GmailClient
from email_processing.email_filter import EmailFilter
from email_processing.priority_queue import EmailPriorityQueue
from ai_models.sentiment_analyzer import SentimentAnalyzer
from ai_models.rag_system import RAGKnowledgeBase, EmailResponseGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Email Assistant API",
    version="1.0.0",
    description="Intelligent email management system with AI-powered responses"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class EmailResponse(BaseModel):
    id: str
    subject: str
    sender: str
    date: str
    body: str
    sentiment: str
    sentiment_confidence: float
    priority: str
    contact_info: Dict
    ai_response: Optional[str] = None
    ai_confidence: Optional[float] = None
    category: Optional[str] = None
    keywords: Optional[List[str]] = None

class DashboardStats(BaseModel):
    total_emails: int
    emails_today: int
    pending_emails: int
    resolved_emails: int
    sentiment_breakdown: Dict[str, int]
    priority_breakdown: Dict[str, int]
    avg_response_time: float
    success_rate: float

class SendResponseRequest(BaseModel):
    response_text: str
    recipient: EmailStr

class ProcessingStatus(BaseModel):
    status: str
    processed_count: int
    total_count: int
    current_task: Optional[str] = None
    estimated_completion: Optional[str] = None

# Global instances
try:
    gmail_client = GmailClient(
        username=os.getenv("EMAIL_USERNAME"),
        password=os.getenv("EMAIL_PASSWORD")
    )
    email_filter = EmailFilter()
    priority_queue = EmailPriorityQueue(persistence_file="email_queue.json")
    sentiment_analyzer = SentimentAnalyzer()
    rag_system = RAGKnowledgeBase(openai_api_key=os.getenv("OPENAI_API_KEY"))
    response_generator = EmailResponseGenerator(rag_system)
    
    logger.info("All services initialized successfully")
except Exception as e:
    logger.error(f"Error initializing services: {e}")
    raise

# Global state for processing status
processing_status = {
    "is_processing": False,
    "processed_count": 0,
    "total_count": 0,
    "current_task": None,
    "start_time": None
}

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting AI Email Assistant API")
    
    # Start background email processing
    asyncio.create_task(periodic_email_processing())

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down AI Email Assistant API")
    
    # Cleanup connections
    if gmail_client:
        gmail_client.disconnect()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/api/emails", response_model=List[EmailResponse])
async def get_emails():
    """Get all processed emails with AI analysis"""
    try:
        logger.info("Fetching emails...")
        
        # Get emails from queue
        pending_tasks = priority_queue.get_tasks_by_status("pending")
        completed_tasks = priority_queue.get_tasks_by_status("completed")
        
        processed_emails = []
        
        # Process recent emails if queue is empty
        if not pending_tasks and not completed_tasks:
            await process_new_emails()
            completed_tasks = priority_queue.get_tasks_by_status("completed")
        
        # Convert tasks to email responses
        all_tasks = pending_tasks + completed_tasks[-20:]  # Last 20 completed
        
        for task in all_tasks:
            email_data = task.email_data
            
            # Get or generate AI analysis
            if "ai_analysis" not in email_data:
                ai_analysis = await analyze_email(email_data)
                email_data["ai_analysis"] = ai_analysis
            else:
                ai_analysis = email_data["ai_analysis"]
            
            processed_email = EmailResponse(
                id=email_data.get("id", task.task_id),
                subject=email_data.get("subject", ""),
                sender=email_data.get("sender", ""),
                date=email_data.get("date", ""),
                body=email_data.get("body", ""),
                sentiment=ai_analysis.get("sentiment", "neutral"),
                sentiment_confidence=ai_analysis.get("sentiment_confidence", 0.5),
                priority=task.priority,
                contact_info=ai_analysis.get("contact_info", {}),
                ai_response=ai_analysis.get("ai_response", {}).get("response"),
                ai_confidence=ai_analysis.get("ai_response", {}).get("confidence"),
                category=ai_analysis.get("category", "general"),
                keywords=ai_analysis.get("keywords", [])
            )
            processed_emails.append(processed_email)
        
        logger.info(f"Returning {len(processed_emails)} processed emails")
        return processed_emails
    
    except Exception as e:
        logger.error(f"Error fetching emails: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        # Get queue statistics
        queue_stats = priority_queue.get_queue_stats()
        
        # Calculate additional metrics
        today = datetime.now().date()
        
        # Count today's emails (mock data - implement actual database queries)
        emails_today = 0
        completed_tasks = priority_queue.get_tasks_by_status("completed")
        for task in completed_tasks:
            if task.timestamp.date() == today:
                emails_today += 1
        
        # Calculate sentiment breakdown
        sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
        for task in completed_tasks[-50:]:  # Last 50 completed
            ai_analysis = task.email_data.get("ai_analysis", {})
            sentiment = ai_analysis.get("sentiment", "neutral")
            sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
        
        stats = DashboardStats(
            total_emails=queue_stats.get("total_pending", 0) + queue_stats.get("total_completed", 0),
            emails_today=emails_today,
            pending_emails=queue_stats.get("total_pending", 0),
            resolved_emails=queue_stats.get("total_completed", 0),
            sentiment_breakdown=sentiment_counts,
            priority_breakdown=queue_stats.get("priority_breakdown", {}),
            avg_response_time=queue_stats.get("avg_processing_time", 0),
            success_rate=queue_stats.get("success_rate", 0)
        )
        
        return stats
    
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/emails/{email_id}/respond")
async def send_response(email_id: str, request: SendResponseRequest):
    """Send email response"""
    try:
        # Find the email task
        task = priority_queue.get_task_by_id(email_id)
        if not task:
            raise HTTPException(status_code=404, detail="Email not found")
        
        # Here you would implement actual email sending
        # For now, we'll just mark as completed
        logger.info(f"Sending response to {request.recipient}: {request.response_text[:100]}...")
        
        # Mark task as completed
        priority_queue.complete_task(
            email_id,
            {
                "response_sent": True,
                "response_text": request.response_text,
                "sent_at": datetime.now().isoformat()
            }
        )
        
        return {
            "status": "sent",
            "email_id": email_id,
            "sent_at": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error sending response: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/emails/process")
async def trigger_email_processing(background_tasks: BackgroundTasks):
    """Trigger background email processing"""
    if processing_status["is_processing"]:
        return {
            "status": "already_processing",
            "message": "Email processing is already in progress"
        }
    
    background_tasks.add_task(process_new_emails)
    return {
        "status": "started",
        "message": "Email processing started in background"
    }

@app.get("/api/processing-status", response_model=ProcessingStatus)
async def get_processing_status():
    """Get current processing status"""
    return ProcessingStatus(
        status="processing" if processing_status["is_processing"] else "idle",
        processed_count=processing_status["processed_count"],
        total_count=processing_status["total_count"],
        current_task=processing_status["current_task"],
        estimated_completion=_calculate_estimated_completion()
    )

@app.post("/api/knowledge-base/add")
async def add_knowledge_base_content(content: str, metadata: Optional[Dict] = None):
    """Add content to knowledge base"""
    try:
        rag_system.add_document(content, metadata)
        return {"status": "added", "message": "Content added to knowledge base"}
    except Exception as e:
        logger.error(f"Error adding to knowledge base: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/knowledge-base/search")
async def search_knowledge_base(query: str, k: int = 5):
    """Search knowledge base"""
    try:
        results = rag_system.search_knowledge_base(query, k)
        return {"results": results}
    except Exception as e:
        logger.error(f"Error searching knowledge base: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Background tasks
async def process_new_emails():
    """Main email processing workflow"""
    if processing_status["is_processing"]:
        return
    
    processing_status["is_processing"] = True
    processing_status["start_time"] = datetime.now()
    processing_status["processed_count"] = 0
    
    try:
        logger.info("Starting email processing...")
        processing_status["current_task"] = "Fetching emails"
        
        # Fetch new emails
        raw_emails = gmail_client.fetch_support_emails(limit=20)
        processing_status["total_count"] = len(raw_emails)
        
        logger.info(f"Fetched {len(raw_emails)} raw emails")
        
        for i, email_data in enumerate(raw_emails):
            processing_status["current_task"] = f"Processing email {i+1}/{len(raw_emails)}"
            
            if email_filter.is_support_email(email_data.get("subject", ""), email_data.get("body", "")):
                # Process with AI
                await process_single_email(email_data)
                processing_status["processed_count"] += 1
        
        logger.info(f"Processed {processing_status['processed_count']} emails")
    
    except Exception as e:
        logger.error(f"Error in email processing: {e}")
    
    finally:
        processing_status["is_processing"] = False
        processing_status["current_task"] = None

async def process_single_email(email_data: dict):
    """Process individual email through AI pipeline"""
    try:
        # Analyze email
        ai_analysis = await analyze_email(email_data)
        email_data["ai_analysis"] = ai_analysis
        
        # Add to priority queue
        priority = ai_analysis.get("priority", "normal")
        task_id = priority_queue.add_email(email_data, priority)
        
        logger.info(f"Processed email {email_data.get('id')} with priority {priority}")
        
    except Exception as e:
        logger.error(f"Error processing email {email_data.get('id')}: {e}")

async def analyze_email(email_data: dict) -> dict:
    """Comprehensive email analysis"""
    try:
        email_body = email_data.get("body", "")
        subject = email_data.get("subject", "")
        
        # Sentiment analysis
        sentiment_result = sentiment_analyzer.analyze_sentiment(email_body)
        
        # Priority determination
        priority = email_filter.extract_priority(subject, email_body)
        
        # Contact info extraction
        contact_info = email_filter.extract_contact_info(email_body)
        
        # Email categorization
        category = email_filter.categorize_email_type(subject, email_body)
        
        # Keyword extraction
        keywords = email_filter.extract_keywords(f"{subject} {email_body}")
        
        # Generate AI response
        ai_response = response_generator.generate_response(
            email_data,
            sentiment_result["sentiment"],
            priority
        )
        
        return {
            "sentiment": sentiment_result["sentiment"],
            "sentiment_confidence": sentiment_result["confidence"],
            "priority": priority,
            "contact_info": contact_info,
            "category": category,
            "keywords": keywords,
            "ai_response": ai_response,
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error analyzing email: {e}")
        return {
            "sentiment": "neutral",
            "sentiment_confidence": 0.5,
            "priority": "normal",
            "contact_info": {},
            "category": "general",
            "keywords": [],
            "ai_response": {"response": "Error generating response", "confidence": 0.1},
            "error": str(e)
        }

async def periodic_email_processing():
    """Periodic background email processing"""
    while True:
        try:
            await asyncio.sleep(300)  # 5 minutes
            if not processing_status["is_processing"]:
                await process_new_emails()
        except Exception as e:
            logger.error(f"Error in periodic processing: {e}")

def _calculate_estimated_completion() -> Optional[str]:
    """Calculate estimated completion time"""
    if not processing_status["is_processing"] or processing_status["total_count"] == 0:
        return None
    
    elapsed = datetime.now() - processing_status["start_time"]
    progress = processing_status["processed_count"] / processing_status["total_count"]
    
    if progress > 0:
        estimated_total_time = elapsed / progress
        remaining_time = estimated_total_time - elapsed
        completion_time = datetime.now() + remaining_time
        return completion_time.isoformat()
    
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        log_level="info"
    )