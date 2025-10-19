"""
Audio Processing Service
Handles audio upload, transcription using Whisper API, and audio format conversion.
"""

import asyncio
import logging
import os
import tempfile
from typing import Optional, Dict, Any
from datetime import datetime

import aiofiles
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import openai
from openai import AsyncOpenAI

from utils.logger import setup_logger, log_async_function_call
from utils.audio_processor import AudioProcessor

# Initialize logger
logger = setup_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Audio Processing Service",
    description="Audio transcription and processing for voice assistant",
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
audio_processor: Optional[AudioProcessor] = None
openai_client: Optional[AsyncOpenAI] = None

# Pydantic models
class TranscriptionRequest(BaseModel):
    language: Optional[str] = None
    model: str = "whisper-1"
    response_format: str = "json"

class TranscriptionResponse(BaseModel):
    text: str
    language: Optional[str] = None
    confidence: Optional[float] = None
    duration: Optional[float] = None
    processing_time_ms: int

class HealthCheck(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global audio_processor, openai_client
    
    try:
        logger.info("Initializing audio processing service...")
        
        # Initialize OpenAI client
        openai_client = AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Initialize audio processor
        audio_processor = AudioProcessor()
        
        logger.info("Audio processing service initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize audio service: {e}")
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
    
    # Check audio processor
    try:
        await audio_processor.test()
        services_status["audio_processor"] = "healthy"
    except Exception as e:
        services_status["audio_processor"] = f"unhealthy: {str(e)}"
    
    overall_status = "healthy" if all("healthy" in status for status in services_status.values()) else "degraded"
    
    return HealthCheck(
        status=overall_status,
        services=services_status,
        timestamp=datetime.utcnow()
    )

@app.post("/transcribe", response_model=TranscriptionResponse)
@log_async_function_call
async def transcribe_audio(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
    model: str = Form("whisper-1")
):
    """
    Transcribe audio file to text using OpenAI Whisper
    
    Args:
        file: Audio file to transcribe
        language: Language hint (optional)
        model: Whisper model to use
        
    Returns:
        Transcription result with text and metadata
    """
    start_time = datetime.utcnow()
    
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Check file size (25MB limit for Whisper)
        file_size = 0
        content = await file.read()
        file_size = len(content)
        
        if file_size > 25 * 1024 * 1024:  # 25MB
            raise HTTPException(
                status_code=413, 
                detail="File too large. Maximum size is 25MB."
            )
        
        if file_size == 0:
            raise HTTPException(status_code=400, detail="Empty file")
        
        logger.info(f"Processing audio file: {file.filename}, size: {file_size} bytes")
        
        # Process audio file
        processed_audio = await audio_processor.process_audio(content, file.filename)
        
        # Transcribe using OpenAI Whisper
        transcription_result = await _transcribe_with_whisper(
            processed_audio, 
            language, 
            model
        )
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        return TranscriptionResponse(
            text=transcription_result["text"],
            language=transcription_result.get("language"),
            confidence=transcription_result.get("confidence"),
            duration=transcription_result.get("duration"),
            processing_time_ms=int(processing_time)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

@app.post("/transcribe-url")
@log_async_function_call
async def transcribe_audio_url(
    request: Dict[str, str]
):
    """
    Transcribe audio from URL
    
    Args:
        request: Dict containing 'url' and optional 'language'
        
    Returns:
        Transcription result
    """
    try:
        url = request.get("url")
        language = request.get("language")
        model = request.get("model", "whisper-1")
        
        if not url:
            raise HTTPException(status_code=400, detail="URL is required")
        
        # Download and process audio from URL
        audio_content = await audio_processor.download_audio_from_url(url)
        
        # Transcribe
        transcription_result = await _transcribe_with_whisper(
            audio_content, 
            language, 
            model
        )
        
        return TranscriptionResponse(
            text=transcription_result["text"],
            language=transcription_result.get("language"),
            confidence=transcription_result.get("confidence"),
            duration=transcription_result.get("duration"),
            processing_time_ms=0  # Not calculated for URL transcription
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"URL transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"URL transcription failed: {str(e)}")

@app.get("/supported-formats")
async def get_supported_formats():
    """Get list of supported audio formats"""
    return {
        "supported_formats": [
            "mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm"
        ],
        "max_file_size_mb": 25,
        "recommended_formats": ["mp3", "wav", "m4a"]
    }

async def _transcribe_with_whisper(
    audio_content: bytes, 
    language: Optional[str], 
    model: str
) -> Dict[str, Any]:
    """
    Transcribe audio using OpenAI Whisper API
    
    Args:
        audio_content: Audio file content
        language: Language hint
        model: Whisper model
        
    Returns:
        Transcription result
    """
    try:
        # Create temporary file for Whisper API
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_file.write(audio_content)
            temp_file_path = temp_file.name
        
        try:
            # Prepare transcription parameters
            transcription_params = {
                "model": model,
                "response_format": "verbose_json"
            }
            
            if language:
                transcription_params["language"] = language
            
            # Call Whisper API
            with open(temp_file_path, "rb") as audio_file:
                response = await openai_client.audio.transcriptions.create(
                    file=audio_file,
                    **transcription_params
                )
            
            # Extract results
            result = {
                "text": response.text,
                "language": getattr(response, 'language', language),
                "duration": getattr(response, 'duration', None)
            }
            
            # Calculate confidence (Whisper doesn't provide this directly)
            # We can estimate based on text length and language detection
            if result["text"]:
                result["confidence"] = min(0.95, 0.7 + (len(result["text"]) / 1000) * 0.25)
            else:
                result["confidence"] = 0.0
            
            logger.info(f"Transcription completed: {len(result['text'])} characters")
            return result
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(f"Failed to delete temp file {temp_file_path}: {e}")
                
    except Exception as e:
        logger.error(f"Whisper API call failed: {e}")
        raise Exception(f"Transcription failed: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8001)),
        reload=os.getenv("ENVIRONMENT") == "development"
    )
