"""
Intent Classification Service
Uses OpenAI's GPT models to classify user intents with high accuracy.
"""

import logging
import json
from typing import Dict, List, Optional
import openai
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

class IntentClassifier:
    """Classifies user intents using OpenAI's GPT models"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncOpenAI(api_key=api_key)
        self.intents = [
            "government_scheme",
            "weather", 
            "general_question",
            "greeting",
            "help",
            "agriculture",
            "health",
            "education",
            "employment",
            "financial_services"
        ]
        
        self.intent_examples = {
            "government_scheme": [
                "What government schemes are available for farmers?",
                "Tell me about PM Kisan scheme",
                "How to apply for Ayushman Bharat?",
                "What are the benefits of MGNREGA?"
            ],
            "weather": [
                "What's the weather today?",
                "Will it rain tomorrow?",
                "Temperature in my area",
                "Weather forecast for this week"
            ],
            "general_question": [
                "What is the capital of India?",
                "How to grow rice?",
                "What are the symptoms of fever?",
                "Tell me about solar energy"
            ],
            "greeting": [
                "Hello",
                "Hi",
                "Good morning",
                "Namaste"
            ],
            "help": [
                "Help",
                "What can you do?",
                "How to use this?",
                "Show me options"
            ],
            "agriculture": [
                "Best time to plant wheat",
                "How to control pests in rice",
                "Soil testing methods",
                "Irrigation techniques"
            ],
            "health": [
                "Symptoms of diabetes",
                "How to prevent malaria",
                "Vaccination schedule",
                "First aid for snake bite"
            ],
            "education": [
                "How to apply for scholarship",
                "Online learning resources",
                "Adult literacy programs",
                "Skill development courses"
            ],
            "employment": [
                "Job opportunities",
                "Skill training programs",
                "Government job notifications",
                "Self-employment schemes"
            ],
            "financial_services": [
                "How to open bank account",
                "Loan schemes for farmers",
                "Insurance for crops",
                "Digital payment methods"
            ]
        }
    
    async def classify(self, text: str, language: str = "en") -> Dict[str, any]:
        """
        Classify the intent of user text
        
        Args:
            text: User's input text
            language: User's language preference
            
        Returns:
            Dict with intent, confidence, and reasoning
        """
        try:
            # Create examples for few-shot learning
            examples = self._create_examples()
            
            system_prompt = f"""
            You are an intent classification system for a voice assistant serving rural India.
            Your task is to classify user queries into one of these intents: {', '.join(self.intents)}
            
            Consider the context of rural India and common needs:
            - Government schemes and benefits
            - Weather and agriculture
            - Health and education
            - Employment and financial services
            
            Return your response as a JSON object with:
            - intent: the classified intent
            - confidence: confidence score (0.0 to 1.0)
            - reasoning: brief explanation of your classification
            
            Examples:
            {examples}
            """
            
            user_prompt = f"Classify this query: '{text}'"
            
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Validate result
            if result["intent"] not in self.intents:
                logger.warning(f"Invalid intent returned: {result['intent']}")
                result["intent"] = "general_question"
                result["confidence"] = 0.5
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse intent classification response: {e}")
            return {
                "intent": "general_question",
                "confidence": 0.3,
                "reasoning": "Failed to parse response"
            }
        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            return {
                "intent": "general_question", 
                "confidence": 0.3,
                "reasoning": f"Classification error: {str(e)}"
            }
    
    def _create_examples(self) -> str:
        """Create few-shot examples for intent classification"""
        examples = []
        
        for intent, texts in self.intent_examples.items():
            for text in texts[:2]:  # Use first 2 examples
                examples.append(f"Query: '{text}' -> Intent: {intent}")
        
        return "\n".join(examples)
    
    async def get_intent_suggestions(self, current_intent: str) -> List[str]:
        """Get related intents for better user experience"""
        related_intents = {
            "government_scheme": ["agriculture", "financial_services", "employment"],
            "weather": ["agriculture"],
            "agriculture": ["government_scheme", "weather", "financial_services"],
            "health": ["government_scheme"],
            "education": ["government_scheme", "employment"],
            "employment": ["government_scheme", "education", "financial_services"],
            "financial_services": ["government_scheme", "agriculture", "employment"]
        }
        
        return related_intents.get(current_intent, [])
