"""
Translation Service
Handles translation between English and Indian languages for better accessibility.
"""

import logging
from typing import Dict, Optional, List
import httpx
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

class TranslationService:
    """Translation service for Indian languages"""
    
    def __init__(self, cache_manager=None):
        self.cache_manager = cache_manager
        self.translator = GoogleTranslator()
        
        # Supported Indian languages
        self.supported_languages = {
            "hi": "Hindi",
            "te": "Telugu", 
            "ta": "Tamil",
            "bn": "Bengali",
            "gu": "Gujarati",
            "kn": "Kannada",
            "ml": "Malayalam",
            "mr": "Marathi",
            "pa": "Punjabi",
            "or": "Odia",
            "as": "Assamese",
            "ne": "Nepali",
            "ur": "Urdu",
            "en": "English"
        }
        
        # Common phrases for voice assistant
        self.common_phrases = {
            "hi": {
                "greeting": "नमस्ते! मैं आपकी आवाज सहायक हूं।",
                "help": "मैं आपकी कैसे मदद कर सकता हूं?",
                "weather": "मौसम की जानकारी",
                "government_scheme": "सरकारी योजनाएं",
                "sorry": "माफ करें, मैं समझ नहीं पाया।"
            },
            "te": {
                "greeting": "నమస్కారం! నేను మీ వాయిస్ అసిస్టెంట్.",
                "help": "నేను మీకు ఎలా సహాయం చేయగలను?",
                "weather": "వాతావరణ సమాచారం",
                "government_scheme": "ప్రభుత్వ పథకాలు",
                "sorry": "క్షమించండి, నేను అర్థం చేసుకోలేకపోయాను."
            },
            "ta": {
                "greeting": "வணக்கம்! நான் உங்கள் குரல் உதவியாளர்.",
                "help": "நான் உங்களுக்கு எப்படி உதவ முடியும்?",
                "weather": "வானிலை தகவல்",
                "government_scheme": "அரசு திட்டங்கள்",
                "sorry": "மன்னிக்கவும், எனக்கு புரியவில்லை."
            }
        }
    
    async def translate(self, text: str, target_language: str = "hi", source_language: str = "en") -> str:
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_language: Target language code
            source_language: Source language code
            
        Returns:
            Translated text
        """
        try:
            # Return original text if target is English or same as source
            if target_language == "en" or target_language == source_language:
                return text
            
            # Check if language is supported
            if target_language not in self.supported_languages:
                logger.warning(f"Unsupported language: {target_language}")
                return text
            
            # Check cache first
            cache_key = f"translation:{hash(text)}:{source_language}:{target_language}"
            cached_translation = await self.cache_manager.get(cache_key)
            
            if cached_translation:
                logger.info("Returning cached translation")
                return cached_translation
            
            # Perform translation
            translated_text = await self._perform_translation(text, target_language, source_language)
            
            # Cache the translation
            await self.cache_manager.set(cache_key, translated_text, ttl=86400)  # 24 hours
            
            return translated_text
            
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return text  # Return original text on failure
    
    async def _perform_translation(self, text: str, target_language: str, source_language: str) -> str:
        """Perform the actual translation"""
        try:
            # Use deep-translator
            if source_language == "auto":
                translated_text = self.translator.translate(text, target=target_language)
            else:
                translated_text = self.translator.translate(text, source=source_language, target=target_language)
            
            return translated_text
            
        except Exception as e:
            logger.error(f"Google Translate failed: {e}")
            
            # Fallback to common phrases
            return self._get_fallback_translation(text, target_language)
    
    def _get_fallback_translation(self, text: str, target_language: str) -> str:
        """Provide fallback translations for common phrases"""
        text_lower = text.lower()
        
        # Check for common phrases
        if target_language in self.common_phrases:
            phrases = self.common_phrases[target_language]
            
            if "hello" in text_lower or "hi" in text_lower:
                return phrases.get("greeting", text)
            elif "help" in text_lower:
                return phrases.get("help", text)
            elif "weather" in text_lower:
                return phrases.get("weather", text)
            elif "scheme" in text_lower or "government" in text_lower:
                return phrases.get("government_scheme", text)
            elif "sorry" in text_lower or "don't understand" in text_lower:
                return phrases.get("sorry", text)
        
        return text  # Return original if no fallback found
    
    async def detect_language(self, text: str) -> str:
        """
        Detect the language of input text
        
        Args:
            text: Text to analyze
            
        Returns:
            Detected language code
        """
        try:
            result = self.translator.detect(text)
            return result.lang
            
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return "en"  # Default to English
    
    async def translate_batch(self, texts: List[str], target_language: str, source_language: str = "en") -> List[str]:
        """
        Translate multiple texts efficiently
        
        Args:
            texts: List of texts to translate
            target_language: Target language code
            source_language: Source language code
            
        Returns:
            List of translated texts
        """
        try:
            # Check cache for each text
            translated_texts = []
            uncached_texts = []
            uncached_indices = []
            
            for i, text in enumerate(texts):
                cache_key = f"translation:{hash(text)}:{source_language}:{target_language}"
                cached_translation = await self.cache_manager.get(cache_key)
                
                if cached_translation:
                    translated_texts.append(cached_translation)
                else:
                    translated_texts.append(None)
                    uncached_texts.append(text)
                    uncached_indices.append(i)
            
            # Translate uncached texts
            if uncached_texts:
                for i, text in enumerate(uncached_texts):
                    translated = await self._perform_translation(text, target_language, source_language)
                    translated_texts[uncached_indices[i]] = translated
                    
                    # Cache the translation
                    cache_key = f"translation:{hash(text)}:{source_language}:{target_language}"
                    await self.cache_manager.set(cache_key, translated, ttl=86400)
            
            return translated_texts
            
        except Exception as e:
            logger.error(f"Batch translation failed: {e}")
            return texts  # Return original texts on failure
    
    def get_supported_languages(self) -> Dict[str, str]:
        """Get list of supported languages"""
        return self.supported_languages.copy()
    
    def is_language_supported(self, language_code: str) -> bool:
        """Check if language is supported"""
        return language_code in self.supported_languages
    
    async def get_language_name(self, language_code: str) -> str:
        """Get human-readable language name"""
        return self.supported_languages.get(language_code, "Unknown")
