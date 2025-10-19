"""
Audio Processing Utilities
Handles audio format conversion, validation, and preprocessing.
"""

import logging
import tempfile
import os
from typing import Optional, Tuple
import aiofiles
import httpx
from pydub import AudioSegment
from pydub.utils import which

logger = logging.getLogger(__name__)

class AudioProcessor:
    """Audio processing utilities for voice assistant"""
    
    def __init__(self):
        self.supported_formats = {
            'mp3', 'mp4', 'mpeg', 'mpga', 'm4a', 'wav', 'webm', 'ogg', 'flac'
        }
        
        # Audio quality settings
        self.target_sample_rate = 16000  # Whisper works best at 16kHz
        self.target_channels = 1  # Mono audio
        self.max_duration_seconds = 300  # 5 minutes max
        
        # Check if ffmpeg is available
        self.ffmpeg_available = which("ffmpeg") is not None
        if not self.ffmpeg_available:
            logger.warning("FFmpeg not found. Some audio formats may not be supported.")
    
    async def process_audio(self, audio_content: bytes, filename: str) -> bytes:
        """
        Process audio content for optimal transcription
        
        Args:
            audio_content: Raw audio bytes
            filename: Original filename for format detection
            
        Returns:
            Processed audio bytes
        """
        try:
            # Detect format from filename
            file_format = self._detect_format(filename)
            
            if not file_format:
                raise ValueError(f"Unsupported audio format: {filename}")
            
            # Load audio
            audio = await self._load_audio(audio_content, file_format)
            
            # Validate audio
            self._validate_audio(audio)
            
            # Process audio for optimal transcription
            processed_audio = self._optimize_for_transcription(audio)
            
            # Export as WAV
            wav_content = self._export_as_wav(processed_audio)
            
            logger.info(f"Audio processed: {len(audio_content)} -> {len(wav_content)} bytes")
            return wav_content
            
        except Exception as e:
            logger.error(f"Audio processing failed: {e}")
            raise
    
    async def download_audio_from_url(self, url: str) -> bytes:
        """
        Download audio from URL
        
        Args:
            url: Audio file URL
            
        Returns:
            Audio content bytes
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                
                # Check content type
                content_type = response.headers.get('content-type', '')
                if not any(fmt in content_type.lower() for fmt in self.supported_formats):
                    logger.warning(f"Unexpected content type: {content_type}")
                
                return response.content
                
        except Exception as e:
            logger.error(f"Failed to download audio from URL: {e}")
            raise
    
    def _detect_format(self, filename: str) -> Optional[str]:
        """Detect audio format from filename"""
        if not filename:
            return None
        
        # Extract extension
        ext = filename.lower().split('.')[-1]
        
        # Map extensions to formats
        format_map = {
            'mp3': 'mp3',
            'mp4': 'mp4',
            'm4a': 'mp4',
            'wav': 'wav',
            'webm': 'webm',
            'ogg': 'ogg',
            'flac': 'flac'
        }
        
        return format_map.get(ext)
    
    async def _load_audio(self, content: bytes, format: str) -> AudioSegment:
        """Load audio from bytes"""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as temp_file:
                temp_file.write(content)
                temp_file_path = temp_file.name
            
            try:
                # Load with pydub
                audio = AudioSegment.from_file(temp_file_path, format=format)
                return audio
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_file_path)
                except Exception as e:
                    logger.warning(f"Failed to delete temp file: {e}")
                    
        except Exception as e:
            logger.error(f"Failed to load audio: {e}")
            raise
    
    def _validate_audio(self, audio: AudioSegment) -> None:
        """Validate audio properties"""
        # Check duration
        duration_seconds = len(audio) / 1000.0
        if duration_seconds > self.max_duration_seconds:
            raise ValueError(f"Audio too long: {duration_seconds:.1f}s > {self.max_duration_seconds}s")
        
        if duration_seconds < 0.1:
            raise ValueError("Audio too short")
        
        # Check if audio is silent
        if audio.dBFS < -50:  # Very quiet
            logger.warning("Audio appears to be very quiet")
        
        logger.info(f"Audio validated: {duration_seconds:.1f}s, {audio.frame_rate}Hz, {audio.channels} channels")
    
    def _optimize_for_transcription(self, audio: AudioSegment) -> AudioSegment:
        """Optimize audio for speech recognition"""
        try:
            # Convert to mono if stereo
            if audio.channels > 1:
                audio = audio.set_channels(1)
                logger.info("Converted to mono")
            
            # Resample to target sample rate
            if audio.frame_rate != self.target_sample_rate:
                audio = audio.set_frame_rate(self.target_sample_rate)
                logger.info(f"Resampled to {self.target_sample_rate}Hz")
            
            # Normalize volume
            audio = audio.normalize()
            
            # Apply noise reduction (simple high-pass filter)
            audio = audio.high_pass_filter(80)  # Remove low-frequency noise
            
            # Apply slight compression to even out volume
            audio = audio.compress_dynamic_range()
            
            logger.info("Audio optimized for transcription")
            return audio
            
        except Exception as e:
            logger.error(f"Audio optimization failed: {e}")
            # Return original audio if optimization fails
            return audio
    
    def _export_as_wav(self, audio: AudioSegment) -> bytes:
        """Export audio as WAV bytes"""
        try:
            # Export to bytes
            wav_bytes = audio.export(format="wav").read()
            return wav_bytes
            
        except Exception as e:
            logger.error(f"WAV export failed: {e}")
            raise
    
    async def test(self) -> bool:
        """Test audio processor functionality"""
        try:
            # Create a simple test audio
            test_audio = AudioSegment.silent(duration=1000)  # 1 second of silence
            
            # Test processing pipeline
            wav_content = self._export_as_wav(test_audio)
            
            # Verify output
            if len(wav_content) > 0:
                logger.info("Audio processor test passed")
                return True
            else:
                logger.error("Audio processor test failed: empty output")
                return False
                
        except Exception as e:
            logger.error(f"Audio processor test failed: {e}")
            return False
    
    def get_audio_info(self, audio_content: bytes, filename: str) -> dict:
        """Get audio file information"""
        try:
            format = self._detect_format(filename)
            if not format:
                return {"error": "Unsupported format"}
            
            # Load audio to get info
            audio = self._load_audio(audio_content, format)
            
            return {
                "format": format,
                "duration_seconds": len(audio) / 1000.0,
                "sample_rate": audio.frame_rate,
                "channels": audio.channels,
                "bit_depth": audio.sample_width * 8,
                "file_size_bytes": len(audio_content)
            }
            
        except Exception as e:
            logger.error(f"Failed to get audio info: {e}")
            return {"error": str(e)}
