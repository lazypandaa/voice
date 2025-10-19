"""
TTS Processing Utilities
Handles audio file management and TTS optimization.
"""

import logging
import os
import tempfile
import uuid
from typing import Optional
from datetime import datetime, timedelta
import aiofiles
import asyncio

logger = logging.getLogger(__name__)

class TTSProcessor:
    """TTS processing utilities for voice assistant"""
    
    def __init__(self, audio_dir: str = "/tmp/tts_audio"):
        self.audio_dir = audio_dir
        self.max_file_age_hours = 24  # Clean up files older than 24 hours
        
        # Create audio directory if it doesn't exist
        os.makedirs(self.audio_dir, exist_ok=True)
        
        # Start cleanup task
        asyncio.create_task(self._periodic_cleanup())
    
    async def save_audio_file(self, audio_content: bytes) -> str:
        """
        Save audio content to file
        
        Args:
            audio_content: Audio bytes to save
            
        Returns:
            Filename of saved audio file
        """
        try:
            # Generate unique filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            unique_id = str(uuid.uuid4())[:8]
            filename = f"tts_{timestamp}_{unique_id}.mp3"
            
            file_path = os.path.join(self.audio_dir, filename)
            
            # Save audio content
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(audio_content)
            
            logger.info(f"Saved TTS audio file: {filename} ({len(audio_content)} bytes)")
            return filename
            
        except Exception as e:
            logger.error(f"Failed to save audio file: {e}")
            raise
    
    def get_audio_file_path(self, filename: str) -> str:
        """
        Get full path for audio file
        
        Args:
            filename: Audio filename
            
        Returns:
            Full file path
        """
        return os.path.join(self.audio_dir, filename)
    
    async def delete_audio_file(self, filename: str) -> bool:
        """
        Delete audio file
        
        Args:
            filename: Audio filename to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            file_path = self.get_audio_file_path(filename)
            
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted audio file: {filename}")
                return True
            else:
                logger.warning(f"Audio file not found: {filename}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to delete audio file {filename}: {e}")
            return False
    
    async def cleanup_old_files(self) -> int:
        """
        Clean up old audio files
        
        Returns:
            Number of files deleted
        """
        try:
            deleted_count = 0
            cutoff_time = datetime.utcnow() - timedelta(hours=self.max_file_age_hours)
            
            for filename in os.listdir(self.audio_dir):
                file_path = os.path.join(self.audio_dir, filename)
                
                if os.path.isfile(file_path):
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    if file_mtime < cutoff_time:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                            logger.debug(f"Cleaned up old audio file: {filename}")
                        except Exception as e:
                            logger.warning(f"Failed to delete old file {filename}: {e}")
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old audio files")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0
    
    async def _periodic_cleanup(self):
        """Periodic cleanup task"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                await self.cleanup_old_files()
            except Exception as e:
                logger.error(f"Periodic cleanup error: {e}")
    
    async def get_storage_stats(self) -> dict:
        """
        Get storage statistics
        
        Returns:
            Dictionary with storage stats
        """
        try:
            total_files = 0
            total_size = 0
            oldest_file = None
            newest_file = None
            
            for filename in os.listdir(self.audio_dir):
                file_path = os.path.join(self.audio_dir, filename)
                
                if os.path.isfile(file_path):
                    total_files += 1
                    file_size = os.path.getsize(file_path)
                    total_size += file_size
                    
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    if oldest_file is None or file_mtime < oldest_file:
                        oldest_file = file_mtime
                    
                    if newest_file is None or file_mtime > newest_file:
                        newest_file = file_mtime
            
            return {
                "total_files": total_files,
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "oldest_file": oldest_file.isoformat() if oldest_file else None,
                "newest_file": newest_file.isoformat() if newest_file else None,
                "audio_directory": self.audio_dir
            }
            
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            return {"error": str(e)}
    
    async def test(self) -> bool:
        """Test TTS processor functionality"""
        try:
            # Test directory access
            if not os.path.exists(self.audio_dir):
                logger.error("Audio directory does not exist")
                return False
            
            if not os.access(self.audio_dir, os.W_OK):
                logger.error("Audio directory is not writable")
                return False
            
            # Test file operations
            test_content = b"test audio content"
            test_filename = await self.save_audio_file(test_content)
            
            if not os.path.exists(self.get_audio_file_path(test_filename)):
                logger.error("Failed to create test file")
                return False
            
            # Clean up test file
            await self.delete_audio_file(test_filename)
            
            logger.info("TTS processor test passed")
            return True
            
        except Exception as e:
            logger.error(f"TTS processor test failed: {e}")
            return False
