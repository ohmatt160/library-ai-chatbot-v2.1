import json, os
import re
from typing import Dict, Optional, List
from datetime import datetime


class ResponseGenerator:
    def __init__(self, templates_file: str = 'app/data/response_templates.json'):
        print("Loading response templates from: ", templates_file)

        self.templates = self._get_default_templates()
        if os.path.exists(templates_file):
            try:
                content = self._read_file_with_encoding(templates_file)
                if content:
                    data = json.loads(content)
                    if isinstance(data, dict):
                        self.templates.update(data)
                    elif isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict) and 'id' in item and 'response' in item:
                                self.templates[item['id']] = item
            except Exception as e:
                print("Error loading templates: ", e)

    def _get_default_templates(self) -> Dict:
        return {
            'greeting': {
                'response': "Hello! I'm your library assistant. How can I help you today?",
                'type': "text"
            },
            'farewell': {
                'response': "Goodbye! Have a great day!",
                'type': "text"
            },
            'help': {
                'response': "I can help you find books, check library hours, and answer questions about borrowing policies.",
                'type': "text"
            },
            'error': {
                'response': "I'm sorry, I didn't understand that. Could you please rephrase your question?",
                'type': "text"
            }
        }

    def generate_response(self, intent: str, context: Dict = None) -> Dict:
        template = self.templates.get(intent, self.templates.get('error'))
        
        if not template:
            return {
                'response': "I'm sorry, I didn't understand that. Could you please rephrase your question?",
                'type': "text",
                'metadata': {}
            }

        response_text = template.get('response', "I'm sorry, I didn't understand that.")
        response_type = template.get('type', "text")
        metadata = template.get('metadata', {})

        # Add context-aware modifications
        if context:
            if 'user_name' in context:
                response_text = response_text.replace("{name}", context['user_name'])
            if 'time_of_day' in context:
                greetings = {
                    'morning': "Good morning",
                    'afternoon': "Good afternoon",
                    'evening': "Good evening"
                }
                greeting = greetings.get(context['time_of_day'], "Hello")
                response_text = f"{greeting}! {response_text.lstrip("").lstrip("")}"

        return {
            'response': response_text,
            'type': response_type,
            'metadata': metadata
        }

    def _read_file_with_encoding(self, file_path: str) -> Optional[str]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    return f.read()
            except:
                return None
        except:
            return None
