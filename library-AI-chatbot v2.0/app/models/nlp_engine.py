import json
import re

import spacy
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Tuple, Any
import joblib


class HybridNLPEngine:
    def __init__(self):
        print("Initializing Hybrid NLP Engine...")

        # Load spaCy
        try:
            # Try to load the blank model we created
            self.spacy_nlp = spacy.load("app/models/blank_en")
            print("spaCy blank model loaded")
        except:
            try:
                self.spacy_nlp = spacy.load("en_core_web_sm")
                print("spaCy model loaded")
            except:
                print("Could not load spaCy model, creating blank model")
                self.spacy_nlp = spacy.blank("en")

        # Load sentence transformer
        try:
            self.sentence_transformer = SentenceTransformer("all-MiniLM-L6-v2")
            print("Sentence transformer loaded")
        except:
            print("Could not load sentence transformer, using fallback")
            self.sentence_transformer = None

        # Load trained models
        try:
            self.tfidf_vectorizer = joblib.load("app/models/tfidf_vectorizer.pkl")
            self.intent_classifier = joblib.load("app/models/intent_classifier.pkl")
            # NER model is optional
            try:
                self.ner_model = joblib.load("app/models/ner_model.pkl")
            except:
                print("NER model not found, using spaCy for entity extraction")
                self.ner_model = None
            print("Trained models loaded")
        except Exception as e:
            print(f"Could not load trained models, using default: {e}")
            self.tfidf_vectorizer = None
            self.intent_classifier = None
            self.ner_model = None

        # Load knowledge base
        try:
            with open("app/data/knowledge_base.json", "r") as f:
                self.knowledge_base = json.load(f)
            print("Knowledge base loaded")
        except:
            print("Could not load knowledge base")
            self.knowledge_base = {}

    def process(self, text: str) -> Dict:
        """
        Process text using hybrid NLP approach
        """
        print(f"Processing: '{text}'")

        # Step 1: Rule-based processing
        rule_result = self._rule_based_processing(text)
        if rule_result['confidence'] > 0.8:
            return rule_result

        # Step 2: ML-based processing
        ml_result = self._ml_based_processing(text)
        if ml_result['confidence'] > 0.6:
            return ml_result

        # Step 3: Fallback to knowledge base
        kb_result = self._knowledge_base_lookup(text)
        if kb_result['match_found']:
            return kb_result

        # Step 4: Default response
        return {
            'intent': 'unknown',
            'confidence': 0.3,
            'entities': [],
            'response': "I'm not sure I understand. Could you rephrase that?",
            'processing_method': 'fallback'
        }

    def _rule_based_processing(self, text: str) -> Dict:
        """
        Rule-based intent detection
        """
        # Simple keyword matching
        text_lower = text.lower()
        
        # Greeting patterns
        greetings = ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']
        if any(greeting in text_lower for greeting in greetings):
            return {
                'intent': 'greeting',
                'confidence': 0.9,
                'entities': [],
                'response': "Hello! How can I help you today?",
                'processing_method': 'rule_based'
            }

        # Farewell patterns
        farewells = ['bye', 'goodbye', 'see you', 'talk to you later']
        if any(farewell in text_lower for farewell in farewells):
            return {
                'intent': 'farewell',
                'confidence': 0.9,
                'entities': [],
                'response': "Goodbye! Have a great day!",
                'processing_method': 'rule_based'
            }

        # Thank you patterns
        thanks = ['thank', 'thanks', 'appreciate']
        if any(thank in text_lower for thank in thanks):
            return {
                'intent': 'gratitude',
                'confidence': 0.9,
                'entities': [],
                'response': "You're welcome! Let me know if you need anything else.",
                'processing_method': 'rule_based'
            }

        return {
            'intent': 'unknown',
            'confidence': 0.2,
            'entities': [],
            'response': None,
            'processing_method': 'rule_based'
        }

    def _ml_based_processing(self, text: str) -> Dict:
        """
        ML-based intent detection using trained models
        """
        if not self.tfidf_vectorizer or not self.intent_classifier:
            return {
                'intent': 'unknown',
                'confidence': 0.0,
                'entities': [],
                'response': None,
                'processing_method': 'ml_fallback'
            }

        # Vectorize text
        text_vector = self.tfidf_vectorizer.transform([text])

        # Predict intent
        intent = self.intent_classifier.predict(text_vector)[0]
        confidence = self.intent_classifier.predict_proba(text_vector)[0].max()

        # Extract entities using NER
        doc = self.spacy_nlp(text)
        entities = []
        for ent in doc.ents:
            entities.append({
                'label': ent.label_,
                'text': ent.text,
                'start': ent.start_char,
                'end': ent.end_char
            })

        # Extract keywords
        keywords = [token.lemma_ for token in doc if token.is_alpha and not token.is_stop]

        # Generate response based on intent
        response = self._generate_response(intent, confidence, entities, keywords)

        return {
            'intent': intent,
            'confidence': confidence,
            'entities': entities,
            'keywords': keywords,
            'response': response,
            'processing_method': 'ml_based'
        }

    def _knowledge_base_lookup(self, text: str) -> Dict:
        """
        Knowledge base lookup for common questions
        """
        if not self.knowledge_base:
            return {
                'match_found': False,
                'category': None,
                'confidence': 0.0,
                'response': None,
                'processing_method': 'kb_fallback'
            }

        # Find best match in knowledge base
        best_match = None
        best_score = 0

        for category, patterns in self.knowledge_base.items():
            for pattern in patterns:
                # Simple similarity check
                if pattern.lower() in text.lower():
                    score = 0.5 + 0.5 * (len(pattern) / len(text))
                    if score > best_score:
                        best_score = score
                        best_match = category

        if best_match:
            # Generate response from knowledge base
            response = self._generate_kb_response(best_match)
            return {
                'match_found': True,
                'category': best_match,
                'confidence': best_score,
                'response': response,
                'processing_method': 'knowledge_base'
            }

        return {
            'match_found': False,
            'category': None,
            'confidence': 0.0,
            'response': None,
            'processing_method': 'kb_fallback'
        }

    def _generate_response(self, intent: str, confidence: float, entities: List[Dict], keywords: List[str]) -> str:
        """
        Generate response based on intent
        """
        # Common responses
        responses = {
            'greeting': "Hello! How can I help you today?",
            'farewell': "Goodbye! Have a great day!",
            'gratitude': "You're welcome! Let me know if you need anything else.",
            'book_search': "I can help you find books. What would you like to search for?",
            'library_hours': "The library is open from 8 AM to 8 PM, Monday through Friday.",
            'borrowing_info': "You can borrow books for 2 weeks. Overdue fees are $0.50 per day.",
            'research_help': "I'd be happy to help with your research! What topic are you working on?",
            'unknown': "I'm not sure I understand. Could you rephrase that?"
        }

        # Get base response
        base_response = responses.get(intent, responses['unknown'])

        # Add entity information if available
        if entities:
            entity_info = ', '.join([f"{ent['label']}: {ent['text']}" for ent in entities])
            base_response += f" (I found: {entity_info})"

        return base_response

    def _generate_kb_response(self, category: str) -> str:
        """
        Generate response from knowledge base
        """
        kb_responses = {
            'library_hours': "The library is open Monday-Friday 8 AM - 8 PM, Saturday 10 AM - 6 PM, Sunday 12 PM - 6 PM.",
            'borrowing_policies': "Books can be borrowed for 2 weeks with one renewal allowed. Overdue fees are $0.50 per day.",
            'computer_access': "We have 50 computers available for public use. No library card is required.",
            'printing_services': "Printing is $0.10 per page for black and white, $0.50 for color.",
            'wifi_access': "Free WiFi is available throughout the library. No password required.",
            'research_assistance': "Our librarians can help with research. Please visit the reference desk or schedule an appointment."
        }

        return kb_responses.get(category, "I found some information about that topic.")

    def find_kb_match(self, text: str) -> Dict:
        """
        Find match in knowledge base using semantic similarity
        """
        if not self.knowledge_base or not self.sentence_transformer:
            return {
                'match_found': False,
                'category': None,
                'confidence': 0.0,
                'response': None
            }

        # Embed the input text
        text_embedding = self.sentence_transformer.encode([text])[0]

        best_match = None
        best_score = 0

        for category, patterns in self.knowledge_base.items():
            for pattern in patterns:
                pattern_embedding = self.sentence_transformer.encode([pattern])[0]
                # Calculate cosine similarity
                score = np.dot(text_embedding, pattern_embedding) / (np.linalg.norm(text_embedding) * np.linalg.norm(pattern_embedding))
                if score > best_score:
                    best_score = score
                    best_match = category

        if best_score > 0.5:  # Threshold for match
            response = self._generate_kb_response(best_match)
            return {
                'match_found': True,
                'category': best_match,
                'confidence': best_score,
                'response': response
            }

        return {
            'match_found': False,
            'category': None,
            'confidence': 0.0,
            'response': None
        }