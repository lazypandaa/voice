"""
Core Logic Service for Voice Assistant
Handles intent recognition, orchestrates other services, and manages conversation flow.
"""

import asyncio
import logging
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

import redis
import asyncpg
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from services.intent_classifier import IntentClassifier
from services.rag_service import RAGService
from services.weather_service import WeatherService
from services.translation_service import TranslationService
from utils.cache_manager import CacheManager
from utils.database_manager import DatabaseManager
from utils.sqlite_manager import SQLiteManager
from utils.logger import setup_logger

# Initialize logger
logger = setup_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Voice Assistant Core Service",
    description="Core logic service for rural India voice assistant",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global service instances
intent_classifier: Optional[IntentClassifier] = None
rag_service: Optional[RAGService] = None
weather_service: Optional[WeatherService] = None
translation_service: Optional[TranslationService] = None
cache_manager: Optional[CacheManager] = None
db_manager: Optional[DatabaseManager] = None

# Pydantic models
class UserQuery(BaseModel):
    text: str = Field(..., description="Transcribed text from user")
    user_id: str = Field(..., description="Unique user identifier")
    session_id: str = Field(..., description="Session identifier")
    language: str = Field(default="en", description="User's preferred language")
    location: Optional[Dict[str, float]] = Field(None, description="User's location coordinates")

class AssistantResponse(BaseModel):
    text: str = Field(..., description="Response text")
    audio_url: Optional[str] = Field(None, description="URL to generated audio")
    intent: str = Field(..., description="Detected intent")
    confidence: float = Field(..., description="Confidence score")
    cached: bool = Field(default=False, description="Whether response was cached")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class HealthCheck(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime

@app.on_event("startup")
async def startup_event():
    """Initialize all services on startup"""
    global intent_classifier, rag_service, weather_service, translation_service, cache_manager, db_manager
    
    try:
        logger.info("Initializing core service...")
        
        # Initialize cache manager
        cache_manager = CacheManager(
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379")
        )
        await cache_manager.initialize()
        
        # Initialize database manager (use SQLite for local development)
        database_url = os.getenv("DATABASE_URL", "sqlite:///./voice_assistant.db")
        if database_url.startswith("sqlite://"):
            db_manager = SQLiteManager(database_url)
        else:
            db_manager = DatabaseManager(database_url)
        await db_manager.initialize()
        
        # Initialize services
        intent_classifier = IntentClassifier()
        rag_service = RAGService(
            vector_db_url=os.getenv("VECTOR_DB_URL", "http://localhost:8001"),
            cache_manager=cache_manager
        )
        weather_service = WeatherService(
            api_key=os.getenv("WEATHER_API_KEY"),
            cache_manager=cache_manager
        )
        translation_service = TranslationService(
            cache_manager=cache_manager
        )
        
        logger.info("Core service initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize core service: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    if cache_manager:
        await cache_manager.close()
    if db_manager:
        await db_manager.close()
    logger.info("Core service shutdown complete")

@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint"""
    services_status = {}
    
    # Check cache
    try:
        await cache_manager.ping()
        services_status["cache"] = "healthy"
    except Exception as e:
        services_status["cache"] = f"unhealthy: {str(e)}"
    
    # Check database
    try:
        await db_manager.ping()
        services_status["database"] = "healthy"
    except Exception as e:
        services_status["database"] = f"unhealthy: {str(e)}"
    
    # Check vector database
    try:
        await rag_service.ping()
        services_status["vector_db"] = "healthy"
    except Exception as e:
        services_status["vector_db"] = f"unhealthy: {str(e)}"
    
    overall_status = "healthy" if all("healthy" in status for status in services_status.values()) else "degraded"
    
    return HealthCheck(
        status=overall_status,
        services=services_status,
        timestamp=datetime.utcnow()
    )

@app.post("/process-query", response_model=AssistantResponse)
async def process_query(
    query: UserQuery,
    background_tasks: BackgroundTasks
):
    """
    Main endpoint for processing user queries
    """
    try:
        logger.info(f"Processing query from user {query.user_id}: {query.text[:100]}...")
        
        # Check cache first
        cache_key = f"query:{hash(query.text)}:{query.language}"
        cached_response = await cache_manager.get(cache_key)
        
        if cached_response:
            logger.info("Returning cached response")
            return AssistantResponse(
                text=cached_response["text"],
                audio_url=cached_response.get("audio_url"),
                intent=cached_response["intent"],
                confidence=cached_response["confidence"],
                cached=True
            )
        
        # Classify intent
        intent_result = await intent_classifier.classify(query.text, query.language)
        intent = intent_result["intent"]
        confidence = intent_result["confidence"]
        
        # Process based on intent
        response_text = await _process_intent(intent, query, confidence)
        
        # Translate if needed
        if query.language != "en":
            response_text = await translation_service.translate(
                response_text, 
                target_language=query.language
            )
        
        # Store conversation in database
        background_tasks.add_task(
            _store_conversation,
            query.user_id,
            query.session_id,
            query.text,
            response_text,
            intent,
            confidence
        )
        
        # Cache the response
        response_data = {
            "text": response_text,
            "intent": intent,
            "confidence": confidence
        }
        await cache_manager.set(cache_key, response_data, ttl=300)  # 5 minutes
        
        return AssistantResponse(
            text=response_text,
            intent=intent,
            confidence=confidence,
            cached=False
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def _process_intent(intent: str, query: UserQuery, confidence: float) -> str:
    """Process query based on detected intent"""
    
    if intent == "government_scheme":
        return await rag_service.get_scheme_info(query.text, query.language)
    
    elif intent == "weather":
        if not query.location:
            return "I need your location to provide weather information. Please enable location services."
        return await weather_service.get_weather(
            query.location["lat"], 
            query.location["lon"], 
            query.language
        )
    
    elif intent == "general_question":
        return await rag_service.get_general_info(query.text, query.language)
    
    elif intent == "greeting":
        return "Hello! I'm your voice assistant. How can I help you today?"
    
    elif intent == "help":
        return "I can help you with government schemes, weather information, and general questions. What would you like to know?"
    
    else:
        return "I'm not sure how to help with that. Could you please rephrase your question?"

async def _store_conversation(
    user_id: str,
    session_id: str,
    user_text: str,
    assistant_text: str,
    intent: str,
    confidence: float
):
    """Store conversation in database"""
    try:
        await db_manager.store_conversation(
            user_id=user_id,
            session_id=session_id,
            user_text=user_text,
            assistant_text=assistant_text,
            intent=intent,
            confidence=confidence
        )
    except Exception as e:
        logger.error(f"Failed to store conversation: {e}")

@app.get("/user/{user_id}/history")
async def get_user_history(user_id: str, limit: int = 10):
    """Get user's conversation history"""
    try:
        history = await db_manager.get_user_history(user_id, limit)
        return {"user_id": user_id, "history": history}
    except Exception as e:
        logger.error(f"Failed to get user history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("ENVIRONMENT") == "development"
    )
