"""
Text-to-Speech Service
Converts text responses to audio using OpenAI TTS API with support for Indian languages.
"""

import asyncio
import logging
import os
import tempfile
from typing import Optional, Dict, Any
from datetime import datetime

import aiofiles
from fastapi import FastAPI, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
import openai
from openai import AsyncOpenAI

from utils.logger import setup_logger, log_async_function_call
from utils.tts_processor import TTSProcessor

# Initialize logger
logger = setup_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Text-to-Speech Service",
    description="TTS service for voice assistant with Indian language support",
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
tts_processor: Optional[TTSProcessor] = None
openai_client: Optional[AsyncOpenAI] = None

# Pydantic models
class TTSRequest(BaseModel):
    text: str
    voice: str = "alloy"  # alloy, echo, fable, onyx, nova, shimmer
    model: str = "tts-1"
    speed: float = 1.0
    language: Optional[str] = None

class TTSResponse(BaseModel):
    audio_url: str
    duration_seconds: Optional[float] = None
    processing_time_ms: int
    voice_used: str
    model_used: str

class HealthCheck(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime

# Supported voices for different languages
VOICE_MAPPINGS = {
    "en": ["alloy", "echo", "fable", "onyx", "nova", "shimmer"],
    "hi": ["alloy", "echo"],  # Hindi works well with these voices
    "te": ["alloy", "echo"],  # Telugu
    "ta": ["alloy", "echo"],  # Tamil
    "bn": ["alloy", "echo"],  # Bengali
    "gu": ["alloy", "echo"],  # Gujarati
    "kn": ["alloy", "echo"],  # Kannada
    "ml": ["alloy", "echo"],  # Malayalam
    "mr": ["alloy", "echo"],  # Marathi
    "pa": ["alloy", "echo"],  # Punjabi
    "or": ["alloy", "echo"],  # Odia
    "as": ["alloy", "echo"],  # Assamese
    "ne": ["alloy", "echo"],  # Nepali
    "ur": ["alloy", "echo"]   # Urdu
}

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global tts_processor, openai_client
    
    try:
        logger.info("Initializing TTS service...")
        
        # Initialize OpenAI client
        openai_client = AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Initialize TTS processor
        tts_processor = TTSProcessor()
        
        logger.info("TTS service initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize TTS service: {e}")
        raise

@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint"""
    services_status = {}
    
    # Check OpenAI API
    try:
        # Simple test - list models
        models = await openai_client.models.list()
        services_status["openai"] = "healthy"
    except Exception as e:
        services_status["openai"] = f"unhealthy: {str(e)}"
    
    # Check TTS processor
    try:
        await tts_processor.test()
        services_status["tts_processor"] = "healthy"
    except Exception as e:
        services_status["tts_processor"] = f"unhealthy: {str(e)}"
    
    overall_status = "healthy" if all("healthy" in status for status in services_status.values()) else "degraded"
    
    return HealthCheck(
        status=overall_status,
        services=services_status,
        timestamp=datetime.utcnow()
    )

@app.post("/synthesize", response_model=TTSResponse)
@log_async_function_call
async def synthesize_speech(
    text: str = Form(...),
    voice: str = Form("alloy"),
    model: str = Form("tts-1"),
    speed: float = Form(1.0),
    language: Optional[str] = Form(None)
):
    """
    Convert text to speech using OpenAI TTS
    
    Args:
        text: Text to convert to speech
        voice: Voice to use
        model: TTS model to use
        speed: Speech speed (0.25 to 4.0)
        language: Language hint
        
    Returns:
        TTS response with audio URL
    """
    start_time = datetime.utcnow()
    
    try:
        # Validate inputs
        if not text or len(text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Text is required")
        
        if len(text) > 4096:  # OpenAI TTS limit
            raise HTTPException(status_code=400, detail="Text too long (max 4096 characters)")
        
        if speed < 0.25 or speed > 4.0:
            raise HTTPException(status_code=400, detail="Speed must be between 0.25 and 4.0")
        
        # Validate voice for language
        if language and language in VOICE_MAPPINGS:
            if voice not in VOICE_MAPPINGS[language]:
                # Use first available voice for the language
                voice = VOICE_MAPPINGS[language][0]
                logger.info(f"Changed voice to {voice} for language {language}")
        
        logger.info(f"Generating speech for {len(text)} characters with voice {voice}")
        
        # Generate speech
        audio_content = await _generate_speech(text, voice, model, speed)
        
        # Save audio file
        audio_filename = await tts_processor.save_audio_file(audio_content)
        audio_url = f"/audio/{audio_filename}"
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Estimate duration (rough calculation)
        duration_seconds = len(text) / 10.0 * speed  # Rough estimate
        
        return TTSResponse(
            audio_url=audio_url,
            duration_seconds=duration_seconds,
            processing_time_ms=int(processing_time),
            voice_used=voice,
            model_used=model
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {str(e)}")

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """Serve generated audio files"""
    try:
        file_path = tts_processor.get_audio_file_path(filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        return FileResponse(
            file_path,
            media_type="audio/mpeg",
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to serve audio file {filename}: {e}")
        raise HTTPException(status_code=500, detail="Failed to serve audio file")

@app.get("/voices")
async def get_available_voices():
    """Get available voices for different languages"""
    return {
        "voices": {
            "alloy": {"description": "Neutral, clear voice", "languages": ["en", "hi", "te", "ta", "bn", "gu", "kn", "ml", "mr", "pa", "or", "as", "ne", "ur"]},
            "echo": {"description": "Warm, friendly voice", "languages": ["en", "hi", "te", "ta", "bn", "gu", "kn", "ml", "mr", "pa", "or", "as", "ne", "ur"]},
            "fable": {"description": "Expressive, storytelling voice", "languages": ["en"]},
            "onyx": {"description": "Deep, authoritative voice", "languages": ["en"]},
            "nova": {"description": "Young, energetic voice", "languages": ["en"]},
            "shimmer": {"description": "Soft, gentle voice", "languages": ["en"]}
        },
        "language_mappings": VOICE_MAPPINGS,
        "models": ["tts-1", "tts-1-hd"],
        "speed_range": {"min": 0.25, "max": 4.0, "default": 1.0}
    }

@app.post("/batch-synthesize")
@log_async_function_call
async def batch_synthesize(request: Dict[str, Any]):
    """
    Synthesize multiple texts in batch
    
    Args:
        request: Dict containing 'texts' list and TTS parameters
        
    Returns:
        List of TTS responses
    """
    try:
        texts = request.get("texts", [])
        voice = request.get("voice", "alloy")
        model = request.get("model", "tts-1")
        speed = request.get("speed", 1.0)
        language = request.get("language")
        
        if not texts or not isinstance(texts, list):
            raise HTTPException(status_code=400, detail="Texts list is required")
        
        if len(texts) > 10:  # Limit batch size
            raise HTTPException(status_code=400, detail="Maximum 10 texts per batch")
        
        results = []
        
        # Process each text
        for i, text in enumerate(texts):
            try:
                audio_content = await _generate_speech(text, voice, model, speed)
                audio_filename = await tts_processor.save_audio_file(audio_content)
                
                results.append({
                    "index": i,
                    "text": text,
                    "audio_url": f"/audio/{audio_filename}",
                    "success": True
                })
                
            except Exception as e:
                logger.error(f"Batch TTS failed for text {i}: {e}")
                results.append({
                    "index": i,
                    "text": text,
                    "error": str(e),
                    "success": False
                })
        
        return {"results": results}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch TTS failed: {e}")
        raise HTTPException(status_code=500, detail=f"Batch TTS failed: {str(e)}")

async def _generate_speech(
    text: str, 
    voice: str, 
    model: str, 
    speed: float
) -> bytes:
    """
    Generate speech using OpenAI TTS API
    
    Args:
        text: Text to convert
        voice: Voice to use
        model: TTS model
        speed: Speech speed
        
    Returns:
        Audio content bytes
    """
    try:
        # Prepare TTS parameters
        tts_params = {
            "model": model,
            "voice": voice,
            "speed": speed,
            "response_format": "mp3"
        }
        
        # Call OpenAI TTS API
        response = await openai_client.audio.speech.create(
            input=text,
            **tts_params
        )
        
        # Get audio content
        audio_content = response.content
        
        logger.info(f"Generated {len(audio_content)} bytes of audio")
        return audio_content
        
    except Exception as e:
        logger.error(f"OpenAI TTS API call failed: {e}")
        raise Exception(f"TTS generation failed: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8002)),
        reload=os.getenv("ENVIRONMENT") == "development"
    )
