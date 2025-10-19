"""
Database Manager
Handles PostgreSQL database operations for user data and conversation history.
"""

import logging
from typing import Dict, List, Optional, Any
import asyncpg
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class DatabaseManager:
    """PostgreSQL database manager for voice assistant"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None
    
    async def initialize(self):
        """Initialize database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            
            # Create tables if they don't exist
            await self._create_tables()
            logger.info("Database manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database manager: {e}")
            raise
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Database manager closed")
    
    async def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            async with self.pool.acquire() as conn:
                # Users table
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id VARCHAR(255) PRIMARY KEY,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        language_preference VARCHAR(10) DEFAULT 'en',
                        location_data JSONB,
                        metadata JSONB DEFAULT '{}'
                    )
                """)
                
                # Conversations table
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id SERIAL PRIMARY KEY,
                        user_id VARCHAR(255) REFERENCES users(user_id),
                        session_id VARCHAR(255),
                        user_text TEXT NOT NULL,
                        assistant_text TEXT NOT NULL,
                        intent VARCHAR(100),
                        confidence FLOAT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        response_time_ms INTEGER,
                        language VARCHAR(10) DEFAULT 'en'
                    )
                """)
                
                # User feedback table
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS user_feedback (
                        id SERIAL PRIMARY KEY,
                        user_id VARCHAR(255) REFERENCES users(user_id),
                        conversation_id INTEGER REFERENCES conversations(id),
                        rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                        feedback_text TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # System metrics table
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS system_metrics (
                        id SERIAL PRIMARY KEY,
                        metric_name VARCHAR(100) NOT NULL,
                        metric_value FLOAT NOT NULL,
                        metric_unit VARCHAR(20),
                        tags JSONB DEFAULT '{}',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes for better performance
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_conversations_user_id 
                    ON conversations(user_id)
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_conversations_created_at 
                    ON conversations(created_at)
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_conversations_intent 
                    ON conversations(intent)
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_system_metrics_name_created 
                    ON system_metrics(metric_name, created_at)
                """)
                
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise
    
    async def create_or_update_user(
        self, 
        user_id: str, 
        language_preference: str = "en",
        location_data: Optional[Dict] = None,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Create or update user record
        
        Args:
            user_id: Unique user identifier
            language_preference: User's preferred language
            location_data: User's location information
            metadata: Additional user metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO users (user_id, language_preference, location_data, metadata, last_active)
                    VALUES ($1, $2, $3, $4, CURRENT_TIMESTAMP)
                    ON CONFLICT (user_id) 
                    DO UPDATE SET 
                        language_preference = EXCLUDED.language_preference,
                        location_data = EXCLUDED.location_data,
                        metadata = EXCLUDED.metadata,
                        last_active = CURRENT_TIMESTAMP
                """, user_id, language_preference, 
                    json.dumps(location_data) if location_data else None,
                    json.dumps(metadata) if metadata else '{}')
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to create/update user {user_id}: {e}")
            return False
    
    async def store_conversation(
        self,
        user_id: str,
        session_id: str,
        user_text: str,
        assistant_text: str,
        intent: str,
        confidence: float,
        response_time_ms: Optional[int] = None,
        language: str = "en"
    ) -> Optional[int]:
        """
        Store conversation in database
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            user_text: User's input text
            assistant_text: Assistant's response
            intent: Detected intent
            confidence: Confidence score
            response_time_ms: Response time in milliseconds
            language: Language used
            
        Returns:
            Conversation ID if successful, None otherwise
        """
        try:
            async with self.pool.acquire() as conn:
                result = await conn.fetchrow("""
                    INSERT INTO conversations 
                    (user_id, session_id, user_text, assistant_text, intent, confidence, response_time_ms, language)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    RETURNING id
                """, user_id, session_id, user_text, assistant_text, 
                    intent, confidence, response_time_ms, language)
                
                return result['id'] if result else None
                
        except Exception as e:
            logger.error(f"Failed to store conversation: {e}")
            return None
    
    async def get_user_history(
        self, 
        user_id: str, 
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get user's conversation history
        
        Args:
            user_id: User identifier
            limit: Number of conversations to retrieve
            offset: Number of conversations to skip
            
        Returns:
            List of conversation records
        """
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT id, session_id, user_text, assistant_text, intent, 
                           confidence, created_at, response_time_ms, language
                    FROM conversations 
                    WHERE user_id = $1 
                    ORDER BY created_at DESC 
                    LIMIT $2 OFFSET $3
                """, user_id, limit, offset)
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get user history for {user_id}: {e}")
            return []
    
    async def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """
        Get user statistics
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with user statistics
        """
        try:
            async with self.pool.acquire() as conn:
                # Get basic user info
                user_info = await conn.fetchrow("""
                    SELECT created_at, last_active, language_preference, location_data, metadata
                    FROM users WHERE user_id = $1
                """, user_id)
                
                if not user_info:
                    return {}
                
                # Get conversation stats
                stats = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) as total_conversations,
                        COUNT(DISTINCT session_id) as total_sessions,
                        AVG(confidence) as avg_confidence,
                        AVG(response_time_ms) as avg_response_time,
                        COUNT(DISTINCT intent) as unique_intents
                    FROM conversations 
                    WHERE user_id = $1
                """, user_id)
                
                # Get intent distribution
                intent_stats = await conn.fetch("""
                    SELECT intent, COUNT(*) as count
                    FROM conversations 
                    WHERE user_id = $1 
                    GROUP BY intent 
                    ORDER BY count DESC
                """, user_id)
                
                return {
                    "user_info": dict(user_info),
                    "conversation_stats": dict(stats) if stats else {},
                    "intent_distribution": [dict(row) for row in intent_stats]
                }
                
        except Exception as e:
            logger.error(f"Failed to get user stats for {user_id}: {e}")
            return {}
    
    async def store_feedback(
        self,
        user_id: str,
        conversation_id: int,
        rating: int,
        feedback_text: Optional[str] = None
    ) -> bool:
        """
        Store user feedback
        
        Args:
            user_id: User identifier
            conversation_id: Conversation ID
            rating: Rating from 1-5
            feedback_text: Optional feedback text
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO user_feedback (user_id, conversation_id, rating, feedback_text)
                    VALUES ($1, $2, $3, $4)
                """, user_id, conversation_id, rating, feedback_text)
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to store feedback: {e}")
            return False
    
    async def store_metric(
        self,
        metric_name: str,
        metric_value: float,
        metric_unit: Optional[str] = None,
        tags: Optional[Dict] = None
    ) -> bool:
        """
        Store system metric
        
        Args:
            metric_name: Name of the metric
            metric_value: Metric value
            metric_unit: Unit of measurement
            tags: Additional tags
            
        Returns:
            True if successful, False otherwise
        """
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO system_metrics (metric_name, metric_value, metric_unit, tags)
                    VALUES ($1, $2, $3, $4)
                """, metric_name, metric_value, metric_unit, 
                    json.dumps(tags) if tags else '{}')
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to store metric {metric_name}: {e}")
            return False
    
    async def get_system_metrics(
        self,
        metric_name: Optional[str] = None,
        hours: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Get system metrics
        
        Args:
            metric_name: Specific metric name (optional)
            hours: Number of hours to look back
            
        Returns:
            List of metric records
        """
        try:
            async with self.pool.acquire() as conn:
                if metric_name:
                    rows = await conn.fetch("""
                        SELECT metric_name, metric_value, metric_unit, tags, created_at
                        FROM system_metrics 
                        WHERE metric_name = $1 
                        AND created_at >= NOW() - INTERVAL '%s hours'
                        ORDER BY created_at DESC
                    """, metric_name, hours)
                else:
                    rows = await conn.fetch("""
                        SELECT metric_name, metric_value, metric_unit, tags, created_at
                        FROM system_metrics 
                        WHERE created_at >= NOW() - INTERVAL '%s hours'
                        ORDER BY created_at DESC
                    """, hours)
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            return []
    
    async def ping(self) -> bool:
        """Test database connection"""
        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                return True
        except Exception:
            return False
