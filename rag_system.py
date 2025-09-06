from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.document_loaders import DirectoryLoader, TextLoader
from langchain.schema import Document
import os
import logging
from typing import List, Dict, Optional
import json
from datetime import datetime

class RAGKnowledgeBase:
    """Retrieval-Augmented Generation knowledge base for email responses"""
    
    def __init__(self, openai_api_key: str, knowledge_base_path: str = "data/knowledge_base"):
        self.openai_api_key = openai_api_key
        self.knowledge_base_path = knowledge_base_path
        self.logger = logging.getLogger(__name__)
        
        try:
            self.embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
        except Exception as e:
            self.logger.error(f"Error initializing OpenAI embeddings: {e}")
            # Fallback to sentence transformers
            from langchain.embeddings import SentenceTransformerEmbeddings
            self.embeddings = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")
        
        self.vectorstore = None
        self.qa_chain = None
        self._setup_knowledge_base()
    
    def _setup_knowledge_base(self):
        """Initialize and populate the knowledge base"""
        try:
            # Ensure knowledge base directory exists
            os.makedirs(self.knowledge_base_path, exist_ok=True)
            
            # Load documents from knowledge base directory
            documents = self._load_documents()
            
            if not documents:
                self.logger.warning("No documents found in knowledge base. Creating default content.")
                self._create_default_knowledge_base()
                documents = self._load_documents()
            
            if documents:
                # Split documents into chunks
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    length_function=len,
                    separators=["\n\n", "\n", ". ", " ", ""]
                )
                chunks = text_splitter.split_documents(documents)
                
                self.logger.info(f"Processing {len(chunks)} document chunks")
                
                # Create vector store
                persist_directory = "./chroma_db"
                os.makedirs(persist_directory, exist_ok=True)
                
                self.vectorstore = Chroma.from_documents(
                    documents=chunks,
                    embedding=self.embeddings,
                    persist_directory=persist_directory
                )
                
                self.vectorstore.persist()
                self.logger.info("Knowledge base initialized successfully")
                
                # Setup QA chain
                self._setup_qa_chain()
            else:
                self.logger.error("Failed to load any documents for knowledge base")
        
        except Exception as e:
            self.logger.error(f"Error setting up knowledge base: {e}")
    
    def _load_documents(self) -> List[Document]:
        """Load documents from the knowledge base directory"""
        documents = []
        
        try:
            # Load text files
            if os.path.exists(self.knowledge_base_path):
                for filename in os.listdir(self.knowledge_base_path):
                    if filename.endswith('.txt'):
                        filepath = os.path.join(self.knowledge_base_path, filename)
                        try:
                            with open(filepath, 'r', encoding='utf-8') as f:
                                content = f.read()
                                if content.strip():
                                    doc = Document(
                                        page_content=content,
                                        metadata={"source": filename, "type": "knowledge_base"}
                                    )
                                    documents.append(doc)
                        except Exception as e:
                            self.logger.error(f"Error loading {filepath}: {e}")
            
            self.logger.info(f"Loaded {len(documents)} documents from knowledge base")
            return documents
        
        except Exception as e:
            self.logger.error(f"Error loading documents: {e}")
            return []
    
    def _create_default_knowledge_base(self):
        """Create default knowledge base content"""
        try:
            default_content = {
                "faq.txt": """
Frequently Asked Questions

Q: How do I reset my password?
A: You can reset your password by clicking the "Forgot Password" link on the login page. Enter your email address and we'll send you a reset link within 5 minutes. If you don't receive it, check your spam folder or contact support.

Q: How do I contact support?
A: You can reach our support team by email at support@company.com or through our 24/7 chat system on our website. For urgent issues, please call our hotline at 1-800-SUPPORT.

Q: What are your business hours?
A: Our customer support is available 24/7. Our office hours are Monday-Friday 9 AM to 6 PM EST.

Q: How do I update my account information?
A: Log into your account and go to Settings > Profile to update your personal information, or Settings > Billing to update payment methods.

Q: Is my data secure?
A: Yes, we use industry-standard encryption and security measures to protect your data. We are SOC2 compliant and follow GDPR guidelines.
""",
                
                "troubleshooting.txt": """
Common Troubleshooting Steps

Login Issues:
1. Check your internet connection
2. Clear browser cache and cookies
3. Try using an incognito/private window
4. Disable browser extensions temporarily
5. Try a different browser
6. Check if Caps Lock is on when entering password
7. Contact support if issues persist

Payment Problems:
1. Verify your payment method is valid and not expired
2. Check if your bank has blocked the transaction
3. Ensure billing address matches your card information
4. Try a different payment method
5. Contact our billing department for assistance

Technical Errors:
1. Refresh the page and try again
2. Check if the service is experiencing downtime (status.company.com)
3. Update your browser to the latest version
4. Disable ad blockers temporarily
5. Clear browser data and restart
6. Contact technical support with error details

Account Access Issues:
1. Verify you're using the correct email address
2. Check spam folder for verification emails
3. Try password reset if needed
4. Ensure account hasn't been suspended
5. Contact support for account restoration
""",
                
                "product_info.txt": """
Product Information

Our Products:
- Basic Plan: Perfect for individuals and small teams, includes core features and email support
- Professional Plan: Advanced features for growing businesses, includes priority support and integrations
- Enterprise Plan: Full-featured solution for large organizations, includes dedicated support and custom features

Features:
- Real-time collaboration tools
- Advanced analytics and reporting
- API access for integrations
- Mobile apps for iOS and Android
- Secure data storage with regular backups
- 24/7 customer support

Billing:
- Monthly and annual billing options available
- 30-day free trial for all plans
- No setup fees or hidden costs
- Secure payment processing
- Invoicing available for Enterprise customers

Support:
- Email support for all customers
- Live chat during business hours
- Phone support for Professional and Enterprise plans
- Comprehensive documentation and tutorials
- Community forum for user discussions
"""
            }
            
            for filename, content in default_content.items():
                filepath = os.path.join(self.knowledge_base_path, filename)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content.strip())
            
            self.logger.info("Created default knowledge base content")
        
        except Exception as e:
            self.logger.error(f"Error creating default knowledge base: {e}")
    
    def _setup_qa_chain(self):
        """Setup the question-answering chain"""
        try:
            llm = ChatOpenAI(
                openai_api_key=self.openai_api_key,
                model_name="gpt-4",
                temperature=0.3,
                max_tokens=500
            )
            
            prompt_template = PromptTemplate(
                template="""You are a helpful customer service assistant. Use the following context to answer the customer's question professionally and empathetically.

Context: {context}

Customer Question: {question}

Instructions:
- Provide a helpful, professional response
- Be empathetic and acknowledge customer concerns
- If the context doesn't contain relevant information, say so politely and offer to escalate
- Keep responses concise but complete
- End with a helpful next step if appropriate

Response:""",
                input_variables=["context", "question"]
            )
            
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(
                    search_type="similarity",
                    search_kwargs={"k": 3}
                ),
                chain_type_kwargs={"prompt": prompt_template},
                return_source_documents=True
            )
            
            self.logger.info("QA chain setup completed")
        
        except Exception as e:
            self.logger.error(f"Error setting up QA chain: {e}")
    
    def search_knowledge_base(self, query: str, k: int = 5) -> List[Dict]:
        """Search knowledge base for relevant information"""
        try:
            if not self.vectorstore:
                return []
            
            results = self.vectorstore.similarity_search_with_score(query, k=k)
            
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "relevance_score": float(score),
                    "source": doc.metadata.get("source", "unknown")
                })
            
            return formatted_results
        
        except Exception as e:
            self.logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def add_document(self, content: str, metadata: Dict = None):
        """Add new document to knowledge base"""
        try:
            if not content.strip():
                return
            
            doc = Document(
                page_content=content,
                metadata=metadata or {"source": "user_added", "timestamp": datetime.now().isoformat()}
            )
            
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200
            )
            chunks = text_splitter.split_documents([doc])
            
            if self.vectorstore:
                self.vectorstore.add_documents(chunks)
                self.vectorstore.persist()
                self.logger.info("Document added to knowledge base")
            else:
                self.logger.error("Vectorstore not initialized")
        
        except Exception as e:
            self.logger.error(f"Error adding document: {e}")
    
    def update_knowledge_base_from_conversations(self, conversations: List[Dict]):
        """Update knowledge base with successful conversation patterns"""
        try:
            for conv in conversations:
                if conv.get("rating", 0) >= 4:  # High-rated responses
                    content = f"Q: {conv.get('question', '')}\nA: {conv.get('response', '')}"
                    self.add_document(
                        content,
                        metadata={
                            "source": "conversation_learning",
                            "rating": conv.get("rating"),
                            "timestamp": datetime.now().isoformat()
                        }
                    )
        
        except Exception as e:
            self.logger.error(f"Error updating knowledge base from conversations: {e}")

class EmailResponseGenerator:
    """Generate contextual email responses using RAG"""
    
    def __init__(self, rag_system: RAGKnowledgeBase):
        self.rag_system = rag_system
        self.logger = logging.getLogger(__name__)
        
        try:
            self.llm = ChatOpenAI(
                openai_api_key=rag_system.openai_api_key,
                model_name="gpt-4",
                temperature=0.7,
                max_tokens=800
            )
        except Exception as e:
            self.logger.error(f"Error initializing LLM: {e}")
            # Fallback to GPT-3.5
            self.llm = ChatOpenAI(
                openai_api_key=rag_system.openai_api_key,
                model_name="gpt-3.5-turbo",
                temperature=0.7,
                max_tokens=800
            )
    
    def generate_response(self, email_data: Dict, sentiment: str, priority: str = "normal") -> Dict:
        """Generate contextual response based on email content and sentiment"""
        try:
            email_body = email_data.get("body", "")
            subject = email_data.get("subject", "")
            sender = email_data.get("sender", "")
            
            # Extract key information for context
            context_query = f"{subject} {email_body}"
            
            # Get relevant knowledge base information
            knowledge_context = self.rag_system.search_knowledge_base(context_query, k=3)
            context_text = "\n".join([item["content"] for item in knowledge_context[:3]])
            
            # Create sentiment and priority-aware prompt
            tone_instructions = self._get_tone_instructions(sentiment, priority)
            
            prompt = f"""
You are responding to a customer email. Here's the context:

Customer Email:
Subject: {subject}
From: {sender}
Body: {email_body}

Customer Sentiment: {sentiment}
Priority Level: {priority}

Relevant Knowledge Base Information:
{context_text}

Instructions:
{tone_instructions}
- Be professional and helpful
- Address the specific concerns mentioned in the email
- Use information from knowledge base when relevant
- Keep response concise but complete (200-400 words)
- Include a clear next step or call-to-action if appropriate
- Sign off professionally

Generate a professional email response:
"""
            
            response_text = self.llm.predict(prompt)
            
            # Calculate confidence based on context quality and response generation
            confidence = self._calculate_response_confidence(knowledge_context, response_text)
            
            return {
                "response": response_text.strip(),
                "context_used": knowledge_context,
                "sentiment_addressed": sentiment,
                "priority_level": priority,
                "confidence": confidence,
                "processing_time": datetime.now().isoformat(),
                "model_used": "gpt-4" if "gpt-4" in str(self.llm) else "gpt-3.5-turbo"
            }
        
        except Exception as e:
            self.logger.error(f"Error generating response: {e}")
            return self._generate_fallback_response(email_data, sentiment, str(e))
    
    def _get_tone_instructions(self, sentiment: str, priority: str) -> str:
        """Get appropriate tone instructions based on sentiment and priority"""
        instructions = []
        
        # Sentiment-based instructions
        if sentiment == "negative":
            instructions.extend([
                "- Acknowledge the customer's frustration or concern empathetically",
                "- Apologize sincerely if appropriate (avoid over-apologizing)",
                "- Focus on solutions and next steps",
                "- Use phrases like 'I understand your frustration' or 'I can see why this is concerning'"
            ])
        elif sentiment == "positive":
            instructions.extend([
                "- Maintain the positive tone and thank the customer",
                "- Be enthusiastic and helpful",
                "- Reinforce positive aspects of their experience"
            ])
        else:  # neutral
            instructions.extend([
                "- Be professional and straightforward",
                "- Focus on being informative and helpful"
            ])
        
        # Priority-based instructions
        if priority in ["urgent", "high"]:
            instructions.extend([
                "- Address this as a priority matter",
                "- Offer immediate next steps or escalation",
                "- Provide timeline for resolution"
            ])
        
        return "\n".join(instructions)
    
    def _calculate_response_confidence(self, context: List[Dict], response: str) -> float:
        """Calculate confidence score for the generated response"""
        try:
            confidence = 0.5  # Base confidence
            
            # Factor 1: Context relevance
            if context:
                avg_relevance = sum(item.get("relevance_score", 0) for item in context) / len(context)
                confidence += min(0.3, avg_relevance * 0.3)
            
            # Factor 2: Response length (not too short, not too long)
            response_length = len(response.split())
            if 50 <= response_length <= 300:
                confidence += 0.1
            elif response_length < 20:
                confidence -= 0.2
            
            # Factor 3: Professional language indicators
            professional_indicators = [
                "thank you", "appreciate", "understand", "help", "assist",
                "please", "regards", "sincerely", "apologize"
            ]
            response_lower = response.lower()
            professional_score = sum(1 for indicator in professional_indicators if indicator in response_lower)
            confidence += min(0.1, professional_score * 0.02)
            
            # Factor 4: Specific solution mentions
            solution_indicators = [
                "will", "can", "steps", "process", "solution", "resolve", "fix"
            ]
            solution_score = sum(1 for indicator in solution_indicators if indicator in response_lower)
            confidence += min(0.1, solution_score * 0.02)
            
            return min(0.95, max(0.2, confidence))
        
        except Exception as e:
            self.logger.error(f"Error calculating confidence: {e}")
            return 0.5
    
    def _generate_fallback_response(self, email_data: Dict, sentiment: str, error: str) -> Dict:
        """Generate a safe fallback response when main generation fails"""
        fallback_templates = {
            "negative": "Thank you for reaching out. I understand your concern and I sincerely apologize for any inconvenience. I'm escalating your issue to our support team who will contact you within 24 hours with a resolution. Your case number is #{case_id}.",
            "positive": "Thank you for your message! We appreciate your feedback. Our team will review your request and get back to you shortly. If you need immediate assistance, please don't hesitate to contact our support team.",
            "neutral": "Thank you for contacting us. We have received your message and our team will review it carefully. You can expect a response within 24-48 hours. If you need immediate assistance, please contact our support hotline."
        }
        
        template = fallback_templates.get(sentiment, fallback_templates["neutral"])
        case_id = f"CASE-{datetime.now().strftime('%Y%m%d')}-{hash(email_data.get('id', '')) % 10000:04d}"
        
        response = template.format(case_id=case_id)
        response += "\n\nBest regards,\nCustomer Support Team"
        
        return {
            "response": response,
            "context_used": [],
            "sentiment_addressed": sentiment,
            "confidence": 0.3,  # Low confidence for fallback
            "is_fallback": True,
            "error": error,
            "case_id": case_id
        }
    
    def generate_batch_responses(self, email_batch: List[Dict]) -> List[Dict]:
        """Generate responses for multiple emails"""
        responses = []
        for email_data in email_batch:
            sentiment = email_data.get("sentiment", "neutral")
            priority = email_data.get("priority", "normal")
            response = self.generate_response(email_data, sentiment, priority)
            responses.append(response)
        return responses
    
    def customize_response_template(self, template: str, variables: Dict) -> str:
        """Customize response templates with variables"""
        try:
            return template.format(**variables)
        except Exception as e:
            self.logger.error(f"Error customizing template: {e}")
            return template