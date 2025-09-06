from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch
from typing import Dict, List, Optional
import logging
import re
from textblob import TextBlob
import nltk
from collections import Counter

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('vader_lexicon', quiet=True)
except:
    pass

class SentimentAnalyzer:
    """Advanced sentiment analysis using multiple models and techniques"""
    
    def __init__(self, model_name: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"):
        self.model_name = model_name
        self.logger = logging.getLogger(__name__)
        self.classifier = None
        self._load_model()
    
    def _load_model(self):
        """Load the sentiment analysis model"""
        try:
            self.classifier = pipeline(
                "sentiment-analysis", 
                model=self.model_name,
                tokenizer=self.model_name,
                device=0 if torch.cuda.is_available() else -1,
                return_all_scores=True
            )
            self.logger.info(f"Loaded sentiment model: {self.model_name}")
        except Exception as e:
            self.logger.error(f"Error loading sentiment model: {e}")
            # Fallback to a simpler model
            try:
                self.classifier = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
                self.logger.info("Loaded fallback sentiment model")
            except Exception as e2:
                self.logger.error(f"Error loading fallback model: {e2}")
    
    def analyze_sentiment(self, text: str) -> Dict:
        """Analyze sentiment of email text using multiple approaches"""
        if not text or not text.strip():
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "scores": {"positive": 0.33, "neutral": 0.34, "negative": 0.33},
                "method": "default"
            }
        
        # Clean and preprocess text
        cleaned_text = self._preprocess_text(text)
        
        results = {}
        
        # Method 1: Transformer model
        if self.classifier:
            results["transformer"] = self._analyze_with_transformer(cleaned_text)
        
        # Method 2: TextBlob (rule-based)
        results["textblob"] = self._analyze_with_textblob(cleaned_text)
        
        # Method 3: VADER sentiment (if available)
        results["vader"] = self._analyze_with_vader(cleaned_text)
        
        # Method 4: Keyword-based analysis
        results["keywords"] = self._analyze_with_keywords(cleaned_text)
        
        # Combine results using ensemble approach
        final_result = self._ensemble_sentiment(results, text)
        
        return final_result
    
    def _preprocess_text(self, text: str) -> str:
        """Clean and prepare text for sentiment analysis"""
        try:
            # Remove email headers and signatures
            text = re.sub(r'From:.*?\n', '', text, flags=re.IGNORECASE)
            text = re.sub(r'To:.*?\n', '', text, flags=re.IGNORECASE)
            text = re.sub(r'Subject:.*?\n', '', text, flags=re.IGNORECASE)
            text = re.sub(r'Date:.*?\n', '', text, flags=re.IGNORECASE)
            
            # Remove URLs and email addresses
            text = re.sub(r'http\S+', '', text)
            text = re.sub(r'\S+@\S+', '', text)
            
            # Remove excessive whitespace
            text = re.sub(r'\s+', ' ', text)
            
            # Remove common email signatures
            signature_patterns = [
                r'Best regards.*',
                r'Kind regards.*',
                r'Thank you.*',
                r'Sincerely.*',
                r'Thanks.*'
            ]
            
            for pattern in signature_patterns:
                text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
            
            # Truncate if too long (model limitations)
            if len(text) > 500:
                text = text[:500]
            
            return text.strip()
        
        except Exception as e:
            self.logger.error(f"Error preprocessing text: {e}")
            return text[:500] if text else ""
    
    def _analyze_with_transformer(self, text: str) -> Dict:
        """Analyze sentiment using transformer model"""
        try:
            if not self.classifier:
                return {"sentiment": "neutral", "confidence": 0.5, "scores": {}}
            
            result = self.classifier(text)
            
            if isinstance(result, list) and len(result) > 0:
                if isinstance(result[0], list):
                    # All scores returned
                    scores = {item['label'].lower(): item['score'] for item in result[0]}
                    best_score = max(result[0], key=lambda x: x['score'])
                    sentiment = best_score['label'].lower()
                    confidence = best_score['score']
                else:
                    # Single result
                    sentiment = result[0]['label'].lower()
                    confidence = result[0]['score']
                    scores = {sentiment: confidence}
            else:
                return {"sentiment": "neutral", "confidence": 0.5, "scores": {}}
            
            # Normalize sentiment labels
            sentiment_mapping = {
                "label_0": "negative",
                "label_1": "neutral",
                "label_2": "positive",
                "negative": "negative",
                "neutral": "neutral",
                "positive": "positive",
                "neg": "negative",
                "pos": "positive"
            }
            
            sentiment = sentiment_mapping.get(sentiment, sentiment)
            
            return {
                "sentiment": sentiment,
                "confidence": confidence,
                "scores": scores,
                "raw_result": result
            }
        
        except Exception as e:
            self.logger.error(f"Error in transformer sentiment analysis: {e}")
            return {"sentiment": "neutral", "confidence": 0.5, "scores": {}}
    
    def _analyze_with_textblob(self, text: str) -> Dict:
        """Analyze sentiment using TextBlob"""
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 to 1
            subjectivity = blob.sentiment.subjectivity  # 0 to 1
            
            # Convert polarity to sentiment
            if polarity > 0.1:
                sentiment = "positive"
                confidence = min(0.9, 0.5 + polarity / 2)
            elif polarity < -0.1:
                sentiment = "negative"
                confidence = min(0.9, 0.5 + abs(polarity) / 2)
            else:
                sentiment = "neutral"
                confidence = 0.5 + (1 - subjectivity) * 0.3
            
            return {
                "sentiment": sentiment,
                "confidence": confidence,
                "polarity": polarity,
                "subjectivity": subjectivity
            }
        
        except Exception as e:
            self.logger.error(f"Error in TextBlob sentiment analysis: {e}")
            return {"sentiment": "neutral", "confidence": 0.5}
    
    def _analyze_with_vader(self, text: str) -> Dict:
        """Analyze sentiment using VADER"""
        try:
            from nltk.sentiment.vader import SentimentIntensityAnalyzer
            
            analyzer = SentimentIntensityAnalyzer()
            scores = analyzer.polarity_scores(text)
            
            # Determine sentiment based on compound score
            compound = scores['compound']
            
            if compound >= 0.05:
                sentiment = "positive"
                confidence = min(0.9, 0.5 + compound / 2)
            elif compound <= -0.05:
                sentiment = "negative"
                confidence = min(0.9, 0.5 + abs(compound) / 2)
            else:
                sentiment = "neutral"
                confidence = 0.5
            
            return {
                "sentiment": sentiment,
                "confidence": confidence,
                "scores": scores
            }
        
        except Exception as e:
            self.logger.error(f"Error in VADER sentiment analysis: {e}")
            return {"sentiment": "neutral", "confidence": 0.5}
    
    def _analyze_with_keywords(self, text: str) -> Dict:
        """Simple keyword-based sentiment analysis"""
        try:
            positive_keywords = [
                'thank', 'thanks', 'grateful', 'appreciate', 'excellent', 'great',
                'good', 'wonderful', 'amazing', 'fantastic', 'perfect', 'love',
                'helpful', 'satisfied', 'happy', 'pleased', 'impressed'
            ]
            
            negative_keywords = [
                'hate', 'terrible', 'horrible', 'awful', 'bad', 'worst', 'angry',
                'frustrated', 'disappointed', 'disgusted', 'unacceptable',
                'ridiculous', 'pathetic', 'useless', 'broken', 'failed'
            ]
            
            text_lower = text.lower()
            positive_count = sum(1 for word in positive_keywords if word in text_lower)
            negative_count = sum(1 for word in negative_keywords if word in text_lower)
            
            total_sentiment_words = positive_count + negative_count
            
            if total_sentiment_words == 0:
                return {"sentiment": "neutral", "confidence": 0.5}
            
            positive_ratio = positive_count / total_sentiment_words
            negative_ratio = negative_count / total_sentiment_words
            
            if positive_ratio > 0.6:
                sentiment = "positive"
                confidence = min(0.8, 0.5 + positive_ratio * 0.3)
            elif negative_ratio > 0.6:
                sentiment = "negative"
                confidence = min(0.8, 0.5 + negative_ratio * 0.3)
            else:
                sentiment = "neutral"
                confidence = 0.5
            
            return {
                "sentiment": sentiment,
                "confidence": confidence,
                "positive_count": positive_count,
                "negative_count": negative_count
            }
        
        except Exception as e:
            self.logger.error(f"Error in keyword sentiment analysis: {e}")
            return {"sentiment": "neutral", "confidence": 0.5}
    
    def _ensemble_sentiment(self, results: Dict, original_text: str) -> Dict:
        """Combine multiple sentiment analysis results"""
        try:
            sentiments = []
            confidences = []
            weights = {
                "transformer": 0.4,
                "vader": 0.3,
                "textblob": 0.2,
                "keywords": 0.1
            }
            
            weighted_scores = {"positive": 0, "negative": 0, "neutral": 0}
            
            for method, result in results.items():
                if "sentiment" in result:
                    sentiment = result["sentiment"]
                    confidence = result.get("confidence", 0.5)
                    weight = weights.get(method, 0.1)
                    
                    sentiments.append(sentiment)
                    confidences.append(confidence)
                    
                    # Add weighted score
                    weighted_scores[sentiment] += weight * confidence
            
            # Determine final sentiment
            if not sentiments:
                return {
                    "sentiment": "neutral",
                    "confidence": 0.5,
                    "method": "default",
                    "analysis_methods": []
                }
            
            # Get sentiment with highest weighted score
            final_sentiment = max(weighted_scores, key=weighted_scores.get)
            final_confidence = weighted_scores[final_sentiment]
            
            # Apply text-specific adjustments
            final_confidence = self._adjust_confidence(original_text, final_sentiment, final_confidence)
            
            # Count method agreement
            sentiment_counts = Counter(sentiments)
            most_common_sentiment, count = sentiment_counts.most_common(1)[0]
            agreement_ratio = count / len(sentiments)
            
            # If high agreement, use most common sentiment
            if agreement_ratio >= 0.75 and count >= 2:
                final_sentiment = most_common_sentiment
                final_confidence = min(0.9, final_confidence + 0.1 * agreement_ratio)
            
            return {
                "sentiment": final_sentiment,
                "confidence": round(final_confidence, 3),
                "weighted_scores": weighted_scores,
                "method_results": results,
                "agreement_ratio": agreement_ratio,
                "analysis_methods": list(results.keys())
            }
        
        except Exception as e:
            self.logger.error(f"Error in ensemble sentiment analysis: {e}")
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "method": "fallback",
                "error": str(e)
            }
    
    def _adjust_confidence(self, text: str, sentiment: str, confidence: float) -> float:
        """Adjust confidence based on text characteristics"""
        try:
            text_lower = text.lower()
            
            # Strong negative indicators
            strong_negative = ['extremely', 'absolutely', 'completely', 'totally', 'utterly']
            if sentiment == "negative" and any(word in text_lower for word in strong_negative):
                confidence = min(0.95, confidence + 0.1)
            
            # Strong positive indicators
            strong_positive = ['absolutely', 'extremely', 'incredibly', 'amazingly']
            if sentiment == "positive" and any(word in text_lower for word in strong_positive):
                confidence = min(0.95, confidence + 0.1)
            
            # Uncertainty indicators
            uncertainty = ['maybe', 'perhaps', 'possibly', 'might', 'could be']
            if any(word in text_lower for word in uncertainty):
                confidence = max(0.3, confidence - 0.15)
            
            # Sarcasm indicators (difficult to detect, lower confidence)
            sarcasm_indicators = ['yeah right', 'sure', 'of course', 'obviously']
            if any(phrase in text_lower for phrase in sarcasm_indicators):
                confidence = max(0.4, confidence - 0.2)
            
            # Very short text (less reliable)
            if len(text.split()) < 5:
                confidence = max(0.4, confidence - 0.1)
            
            return confidence
        
        except Exception as e:
            self.logger.error(f"Error adjusting confidence: {e}")
            return confidence
    
    def batch_analyze(self, texts: List[str]) -> List[Dict]:
        """Analyze sentiment for multiple texts"""
        results = []
        for text in texts:
            result = self.analyze_sentiment(text)
            results.append(result)
        return results
    
    def get_emotion_scores(self, text: str) -> Dict:
        """Get detailed emotion scores if available"""
        try:
            # This would require a specialized emotion model
            # For now, we'll derive basic emotions from sentiment
            sentiment_result = self.analyze_sentiment(text)
            sentiment = sentiment_result["sentiment"]
            confidence = sentiment_result["confidence"]
            
            # Basic emotion mapping
            emotions = {
                "joy": 0.1,
                "anger": 0.1,
                "sadness": 0.1,
                "fear": 0.1,
                "surprise": 0.1,
                "disgust": 0.1
            }
            
            if sentiment == "positive":
                emotions["joy"] = confidence
            elif sentiment == "negative":
                # Try to distinguish between anger, sadness, etc.
                text_lower = text.lower()
                if any(word in text_lower for word in ["angry", "furious", "mad", "outraged"]):
                    emotions["anger"] = confidence
                elif any(word in text_lower for word in ["sad", "disappointed", "upset"]):
                    emotions["sadness"] = confidence
                else:
                    emotions["anger"] = confidence * 0.6
                    emotions["sadness"] = confidence * 0.4
            
            return emotions
        
        except Exception as e:
            self.logger.error(f"Error getting emotion scores: {e}")
            return {"joy": 0.2, "anger": 0.2, "sadness": 0.2, "fear": 0.2, "surprise": 0.1, "disgust": 0.1}

# Multi-model sentiment analyzer for comparison
class MultiModelSentimentAnalyzer:
    """Compare multiple sentiment analysis models"""
    
    def __init__(self):
        self.models = {
            "roberta": "cardiffnlp/twitter-roberta-base-sentiment-latest",
            "distilbert": "distilbert-base-uncased-finetuned-sst-2-english",
            "vader": None  # Rule-based
        }
        self.classifiers = {}
        self.logger = logging.getLogger(__name__)
        self._load_models()
    
    def _load_models(self):
        """Load all available models"""
        for name, model_path in self.models.items():
            if model_path:
                try:
                    self.classifiers[name] = pipeline("sentiment-analysis", model=model_path)
                    self.logger.info(f"Loaded {name} model")
                except Exception as e:
                    self.logger.error(f"Failed to load {name} model: {e}")
    
    def compare_models(self, text: str) -> Dict:
        """Compare sentiment analysis across multiple models"""
        results = {}
        
        for name, classifier in self.classifiers.items():
            try:
                result = classifier(text)[0]
                results[name] = {
                    "sentiment": result['label'].lower(),
                    "confidence": result['score']
                }
            except Exception as e:
                self.logger.error(f"Error with {name} model: {e}")
                continue
        
        # Add rule-based methods
        try:
            vader_analyzer = SentimentAnalyzer()
            results["ensemble"] = vader_analyzer.analyze_sentiment(text)
        except Exception as e:
            self.logger.error(f"Error with ensemble method: {e}")
        
        return results