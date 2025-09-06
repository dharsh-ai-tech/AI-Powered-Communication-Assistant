import pytest
from src.email_processing.email_filter import EmailFilter, EmailFilterConfig
from src.ai_models.sentiment_analyzer import SentimentAnalyzer
from src.email_processing.priority_queue import EmailPriorityQueue

class TestEmailProcessing:
    """Test email processing functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.email_filter = EmailFilter()
        self.priority_queue = EmailPriorityQueue()
        
        # Mock email data
        self.sample_emails = [
            {
                "id": "1",
                "subject": "Support Request: Login Issues",
                "sender": "user@example.com",
                "body": "I'm having trouble logging into my account. This is urgent!",
                "date": "2025-09-06T10:00:00Z"
            },
            {
                "id": "2", 
                "subject": "Thank you for great service",
                "sender": "happy@example.com",
                "body": "Just wanted to say thanks for the excellent customer support!",
                "date": "2025-09-06T09:30:00Z"
            },
            {
                "id": "3",
                "subject": "Newsletter Update",
                "sender": "marketing@company.com",
                "body": "Check out our latest product updates and features.",
                "date": "2025-09-06T09:00:00Z"
            }
        ]
    
    def test_support_email_detection(self):
        """Test support email detection functionality"""
        # Test cases
        support_subjects = [
            "Support Request: Login Issues",
            "Help with password reset", 
            "Query about billing",
            "Technical issue with product",
            "Bug report - urgent"
        ]
        
        non_support_subjects = [
            "Monthly Newsletter",
            "Marketing Update",
            "Company News",
            "Weekly Digest"
        ]
        
        # Test support email detection
        for subject in support_subjects:
            assert self.email_filter.is_support_email(subject, "test body"), f"Failed to detect support email: {subject}"
        
        # Test non-support email detection
        for subject in non_support_subjects:
            assert not self.email_filter.is_support_email(subject, "test body"), f"Incorrectly detected as support email: {subject}"
    
    def test_priority_detection(self):
        """Test email priority detection"""
        urgent_texts = [
            "This is URGENT - cannot access my account immediately",
            "CRITICAL issue with the system down",
            "Emergency - production server not working",
            "Need immediate assistance with broken feature"
        ]
        
        normal_texts = [
            "I have a question about your product",
            "Could you please help me understand the pricing?",
            "General inquiry about features",
            "Thanks for the great service"
        ]
        
        # Test urgent priority detection
        for text in urgent_texts:
            priority = self.email_filter.extract_priority("", text)
            assert priority in ["urgent", "high"], f"Failed to detect urgent priority: {text}"
        
        # Test normal priority detection
        for text in normal_texts:
            priority = self.email_filter.extract_priority("", text)
            assert priority == "normal", f"Incorrectly detected high priority: {text}"
    
    def test_contact_info_extraction(self):
        """Test contact information extraction"""
        email_body = """
        Hi, I'm having issues with my account.
        My phone number is (555) 123-4567.
        You can also reach me at backup@email.com.
        My customer ID is CUST123456.
        Account number: 9876543210
        """
        
        contact_info = self.email_filter.extract_contact_info(email_body)
        
        # Verify phone number extraction
        assert len(contact_info["phone_numbers"]) > 0, "Failed to extract phone number"
        assert any("555" in phone for phone in contact_info["phone_numbers"]), "Phone number not correctly extracted"
        
        # Verify email extraction
        assert "backup@email.com" in contact_info["email_addresses"], "Failed to extract email address"
        
        # Verify customer ID extraction
        assert contact_info["customer_id"] is not None, "Failed to extract customer ID"
    
    def test_email_categorization(self):
        """Test email categorization"""
        test_cases = [
            ("Login issue with password", "I can't log into my account", "technical_support"),
            ("Billing question", "I have a question about my invoice", "billing"),
            ("How to use feature X", "Can you explain how to use this feature?", "product_inquiry"),
            ("Complaint about service", "I'm very disappointed with the service", "complaint")
        ]
        
        for subject, body, expected_category in test_cases:
            category = self.email_filter.categorize_email_type(subject, body)
            assert category == expected_category, f"Wrong category for '{subject}': expected {expected_category}, got {category}"
    
    def test_priority_queue_functionality(self):
        """Test priority queue operations"""
        # Add emails with different priorities
        urgent_task = self.priority_queue.add_email(self.sample_emails[0], "urgent")
        normal_task = self.priority_queue.add_email(self.sample_emails[1], "normal")
        
        # Verify task creation
        assert urgent_task is not None, "Failed to create urgent task"
        assert normal_task is not None, "Failed to create normal task"
        
        # Test priority ordering
        next_task = self.priority_queue.get_next_email()
        assert next_task is not None, "Failed to get next email"
        assert next_task.priority == 1, "Urgent email not prioritized correctly"  # 1 = urgent priority
        
        # Test queue stats
        stats = self.priority_queue.get_queue_stats()
        assert "total_pending" in stats, "Queue stats missing total_pending"
        assert "priority_breakdown" in stats, "Queue stats missing priority_breakdown"

class TestSentimentAnalysis:
    """Test sentiment analysis functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        try:
            self.sentiment_analyzer = SentimentAnalyzer()
        except Exception as e:
            pytest.skip(f"Sentiment analyzer not available: {e}")
    
    def test_basic_sentiment_detection(self):
        """Test basic sentiment analysis"""
        test_cases = [
            ("Thank you for the excellent service! Amazing work!", "positive"),
            ("I'm very frustrated and angry with this terrible service", "negative"),
            ("I have a question about your product features", "neutral")
        ]
        
        for text, expected_sentiment in test_cases:
            result = self.sentiment_analyzer.analyze_sentiment(text)
            assert result["sentiment"].lower() == expected_sentiment, \
                f"Wrong sentiment for '{text}': expected {expected_sentiment}, got {result['sentiment']}"
    
    def test_confidence_scores(self):
        """Test sentiment confidence scores"""
        text = "I absolutely love this amazing product!"
        result = self.sentiment_analyzer.analyze_sentiment(text)
        
        assert "confidence" in result, "Confidence score not returned"
        assert 0 <= result["confidence"] <= 1, "Confidence score not in valid range [0,1]"
    
    def test_empty_text_handling(self):
        """Test handling of empty or invalid text"""
        empty_texts = ["", "   ", None]
        
        for text in empty_texts:
            if text is None:
                continue
            result = self.sentiment_analyzer.analyze_sentiment(text)
            assert result["sentiment"] == "neutral", f"Empty text should return neutral sentiment"
            assert result["confidence"] >= 0, "Confidence should be non-negative for empty text"

class TestEmailFilter:
    """Test email filter configuration and functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        # Create custom filter configuration
        custom_config = EmailFilterConfig(
            support_keywords=["help", "support", "issue", "problem"],
            urgent_keywords=["urgent", "critical", "emergency", "asap"]
        )
        self.custom_filter = EmailFilter(custom_config)
        self.default_filter = EmailFilter()
    
    def test_custom_keywords(self):
        """Test custom keyword configuration"""
        # Test with custom keywords
        assert self.custom_filter.is_support_email("Need help", ""), "Custom filter should detect 'help' as support keyword"
        
        # Test priority detection with custom keywords
        priority = self.custom_filter.extract_priority("", "This is an emergency situation")
        assert priority == "urgent", "Custom filter should detect 'emergency' as urgent"
    
    def test_keyword_extraction(self):
        """Test keyword extraction functionality"""
        text = "I need help with login issues and password reset functionality"
        keywords = self.default_filter.extract_keywords(text)
        
        assert isinstance(keywords, list), "Keywords should be returned as a list"
        assert len(keywords) > 0, "Should extract some keywords from the text"
        assert any("help" in keyword or "login" in keyword for keyword in keywords), "Should extract relevant keywords"
    
    def test_sentiment_indicators(self):
        """Test sentiment indicator extraction"""
        positive_text = "Thank you so much for the excellent and wonderful service"
        negative_text = "I'm frustrated and angry about this terrible experience"
        
        positive_indicators = self.default_filter.extract_sentiment_indicators(positive_text)
        negative_indicators = self.default_filter.extract_sentiment_indicators(negative_text)
        
        assert positive_indicators["positive_indicators"] > 0, "Should detect positive indicators"
        assert negative_indicators["negative_indicators"] > 0, "Should detect negative indicators"
        assert positive_indicators["sentiment_score"] > 0, "Positive text should have positive score"
        assert negative_indicators["sentiment_score"] < 0, "Negative text should have negative score"

# Integration tests
class TestEmailProcessingIntegration:
    """Test integration between different components"""
    
    def setup_method(self):
        """Setup integration test fixtures"""
        self.email_filter = EmailFilter()
        self.priority_queue = EmailPriorityQueue()
        
        # Sample email for integration testing
        self.test_email = {
            "id": "integration_test_1",
            "subject": "URGENT: Cannot access my account - Need immediate help!",
            "sender": "customer@example.com",
            "body": "I'm extremely frustrated because I cannot log into my account. This is affecting my business operations. My phone is 555-123-4567.",
            "date": "2025-09-06T10:00:00Z"
        }
    
    def test_end_to_end_processing(self):
        """Test complete email processing workflow"""
        # Step 1: Check if email is support-related
        is_support = self.email_filter.is_support_email(
            self.test_email["subject"], 
            self.test_email["body"]
        )
        assert is_support, "Email should be detected as support email"
        
        # Step 2: Extract priority
        priority = self.email_filter.extract_priority(
            self.test_email["subject"],
            self.test_email["body"]
        )
        assert priority == "urgent", "Email should be classified as urgent"
        
        # Step 3: Extract contact info
        contact_info = self.email_filter.extract_contact_info(self.test_email["body"])
        assert len(contact_info["phone_numbers"]) > 0, "Should extract phone number"
        
        # Step 4: Add to priority queue
        task_id = self.priority_queue.add_email(self.test_email, priority)
        assert task_id is not None, "Should create task in priority queue"
        
        # Step 5: Verify queue stats
        stats = self.priority_queue.get_queue_stats()
        assert stats["total_pending"] > 0, "Queue should have pending emails"
        assert stats["priority_breakdown"]["urgent"] > 0, "Should have urgent emails in queue"
        
        # Step 6: Get next email for processing
        next_task = self.priority_queue.get_next_email()
        assert next_task is not None, "Should retrieve email from queue"
        assert next_task.email_id == self.test_email["id"], "Should get the correct email"

# Performance tests
class TestPerformance:
    """Test performance characteristics"""
    
    def test_bulk_email_processing(self):
        """Test processing multiple emails efficiently"""
        import time
        
        email_filter = EmailFilter()
        priority_queue = EmailPriorityQueue()
        
        # Generate test emails
        test_emails = []
        for i in range(100):
            test_emails.append({
                "id": f"perf_test_{i}",
                "subject": f"Test Email {i}",
                "sender": f"user{i}@example.com",
                "body": "This is a test email for performance testing purposes.",
                "date": f"2025-09-06T10:{i:02d}:00Z"
            })
        
        # Measure processing time
        start_time = time.time()
        
        for email in test_emails:
            if email_filter.is_support_email(email["subject"], email["body"]):
                priority = email_filter.extract_priority(email["subject"], email["body"])
                priority_queue.add_email(email, priority)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should process 100 emails in reasonable time (< 10 seconds)
        assert processing_time < 10.0, f"Processing took too long: {processing_time:.2f} seconds"
        
        # Verify results
        stats = priority_queue.get_queue_stats()
        assert stats["total_pending"] > 0, "Should have processed some emails"

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])