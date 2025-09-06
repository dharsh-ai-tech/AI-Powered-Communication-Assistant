import re
from typing import List, Dict, Optional
from dataclasses import dataclass
import logging

@dataclass
class EmailFilterConfig:
    """Configuration for email filtering"""
    support_keywords: List[str] = None
    urgent_keywords: List[str] = None
    
    def __post_init__(self):
        if self.support_keywords is None:
            self.support_keywords = [
                "support", "query", "request", "help", "issue", 
                "problem", "assistance", "trouble", "error", "bug",
                "complaint", "concern", "urgent", "critical"
            ]
        
        if self.urgent_keywords is None:
            self.urgent_keywords = [
                "urgent", "immediately", "critical", "emergency", 
                "asap", "cannot access", "down", "broken", "stopped working",
                "not working", "system down", "outage", "critical issue",
                "production", "blocking", "severe", "major"
            ]

class EmailFilter:
    """Email filtering and classification system"""
    
    def __init__(self, config: EmailFilterConfig = None):
        self.config = config or EmailFilterConfig()
        self.logger = logging.getLogger(__name__)
    
    def is_support_email(self, subject: str, body: str) -> bool:
        """Check if email is support-related"""
        if not subject and not body:
            return False
        
        text = f"{subject} {body}".lower()
        
        # Check for support keywords
        for keyword in self.config.support_keywords:
            if keyword.lower() in text:
                return True
        
        return False
    
    def extract_priority(self, subject: str, body: str) -> str:
        """Determine email priority based on content"""
        text = f"{subject} {body}".lower()
        
        # Check for urgent keywords
        urgent_score = 0
        for keyword in self.config.urgent_keywords:
            if keyword.lower() in text:
                urgent_score += 1
        
        # Additional priority indicators
        if any(indicator in text for indicator in ["!", "!!!", "URGENT", "CRITICAL"]):
            urgent_score += 1
        
        # Check for time-sensitive phrases
        time_sensitive = [
            "today", "now", "immediate", "right away", 
            "as soon as possible", "deadline", "time sensitive"
        ]
        
        if any(phrase in text for phrase in time_sensitive):
            urgent_score += 1
        
        # Negative sentiment indicators
        negative_indicators = [
            "frustrated", "angry", "disappointed", "unacceptable",
            "terrible", "horrible", "worst", "awful"
        ]
        
        if any(indicator in text for indicator in negative_indicators):
            urgent_score += 1
        
        # Determine priority
        if urgent_score >= 2:
            return "urgent"
        elif urgent_score == 1:
            return "high"
        else:
            return "normal"
    
    def extract_contact_info(self, email_body: str) -> Dict:
        """Extract contact information from email"""
        contact_info = {
            "phone_numbers": [],
            "email_addresses": [],
            "urls": [],
            "customer_id": None,
            "account_number": None
        }
        
        try:
            # Phone number patterns
            phone_patterns = [
                r'\+?1?[-.\s]?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})',  # US format
                r'\+?([0-9]{1,4})[-.\s]?([0-9]{1,4})[-.\s]?([0-9]{1,4})[-.\s]?([0-9]{1,4})',  # International
                r'(\d{3}-\d{3}-\d{4})',  # XXX-XXX-XXXX
                r'(\(\d{3}\)\s*\d{3}-\d{4})'  # (XXX) XXX-XXXX
            ]
            
            for pattern in phone_patterns:
                matches = re.findall(pattern, email_body)
                for match in matches:
                    if isinstance(match, tuple):
                        phone = ''.join(match)
                    else:
                        phone = match
                    
                    # Basic validation - should have at least 10 digits
                    digits_only = re.sub(r'\D', '', phone)
                    if len(digits_only) >= 10:
                        contact_info["phone_numbers"].append(phone)
            
            # Email addresses
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, email_body)
            contact_info["email_addresses"] = list(set(emails))  # Remove duplicates
            
            # URLs
            url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
            urls = re.findall(url_pattern, email_body)
            contact_info["urls"] = list(set(urls))
            
            # Customer ID patterns
            customer_id_patterns = [
                r'customer\s*id[:\s]\s*([A-Z0-9]+)',
                r'account\s*id[:\s]\s*([A-Z0-9]+)',
                r'user\s*id[:\s]\s*([A-Z0-9]+)',
                r'id[:\s]\s*([A-Z0-9]{6,})'
            ]
            
            for pattern in customer_id_patterns:
                match = re.search(pattern, email_body, re.IGNORECASE)
                if match:
                    contact_info["customer_id"] = match.group(1)
                    break
            
            # Account number patterns
            account_patterns = [
                r'account\s*number[:\s]\s*([0-9]+)',
                r'account[:\s]\s*([0-9]{8,})',
                r'acct[:\s]\s*([0-9]+)'
            ]
            
            for pattern in account_patterns:
                match = re.search(pattern, email_body, re.IGNORECASE)
                if match:
                    contact_info["account_number"] = match.group(1)
                    break
        
        except Exception as e:
            self.logger.error(f"Error extracting contact info: {e}")
        
        return contact_info
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract key terms from email text"""
        try:
            # Simple keyword extraction
            # Remove common stop words
            stop_words = {
                'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
                'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
                'may', 'might', 'can', 'cannot', 'this', 'that', 'these', 'those'
            }
            
            # Clean text and extract words
            cleaned_text = re.sub(r'[^a-zA-Z\s]', ' ', text.lower())
            words = cleaned_text.split()
            
            # Filter words
            keywords = []
            for word in words:
                if (len(word) > 3 and 
                    word not in stop_words and 
                    word.isalpha()):
                    keywords.append(word)
            
            # Count frequency and return top keywords
            from collections import Counter
            word_counts = Counter(keywords)
            return [word for word, count in word_counts.most_common(max_keywords)]
        
        except Exception as e:
            self.logger.error(f"Error extracting keywords: {e}")
            return []
    
    def categorize_email_type(self, subject: str, body: str) -> str:
        """Categorize the type of support email"""
        text = f"{subject} {body}".lower()
        
        categories = {
            "technical_support": [
                "login", "password", "access", "error", "bug", "not working",
                "technical", "system", "software", "website", "app"
            ],
            "billing": [
                "billing", "payment", "invoice", "charge", "refund", "subscription",
                "account", "credit card", "pay"
            ],
            "product_inquiry": [
                "product", "feature", "how to", "tutorial", "guide", "information",
                "question", "inquiry"
            ],
            "complaint": [
                "complaint", "dissatisfied", "unhappy", "disappointed", "problem",
                "issue", "concern", "feedback"
            ],
            "general": []  # Default category
        }
        
        # Score each category
        category_scores = {}
        for category, keywords in categories.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                category_scores[category] = score
        
        if category_scores:
            return max(category_scores, key=category_scores.get)
        else:
            return "general"
    
    def extract_sentiment_indicators(self, text: str) -> Dict:
        """Extract basic sentiment indicators"""
        positive_words = [
            "thank", "thanks", "appreciate", "great", "excellent", "good",
            "helpful", "satisfied", "happy", "pleased", "wonderful"
        ]
        
        negative_words = [
            "frustrated", "angry", "disappointed", "terrible", "horrible",
            "awful", "bad", "worst", "unacceptable", "disgusted", "upset"
        ]
        
        text_lower = text.lower()
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        return {
            "positive_indicators": positive_count,
            "negative_indicators": negative_count,
            "sentiment_score": positive_count - negative_count
        }