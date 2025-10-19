"""
SQLite Database Manager for Local Development
Simplified database operations using SQLite for local development.
"""

import logging
import aiosqlite
import json
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class SQLiteManager:
    """SQLite database manager for local development"""
    
    def __init__(self, database_url: str):
        # Extract database path from URL
        self.db_path = database_url.replace("sqlite:///", "")
        self.connection: Optional[aiosqlite.Connection] = None
    
    async def initialize(self):
        """Initialize database connection and create tables"""
        try:
            self.connection = await aiosqlite.connect(self.db_path)
            await self._create_tables()
            logger.info("SQLite database manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize SQLite database manager: {e}")
            raise
    
    async def close(self):
        """Close database connection"""
        if self.connection:
            await self.connection.close()
            logger.info("SQLite database manager closed")
    
    async def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            # Users table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    language_preference TEXT DEFAULT 'en',
                    location_data TEXT,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            # Conversations table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    session_id TEXT,
                    user_text TEXT NOT NULL,
                    assistant_text TEXT NOT NULL,
                    intent TEXT,
                    confidence REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    response_time_ms INTEGER,
                    language TEXT DEFAULT 'en',
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)
            
            # User feedback table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS user_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    conversation_id INTEGER,
                    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                    feedback_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
                )
            """)
            
            # System metrics table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    metric_unit TEXT,
                    tags TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            await self.connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversations_user_id 
                ON conversations(user_id)
            """)
            
            await self.connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversations_created_at 
                ON conversations(created_at)
            """)
            
            await self.connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversations_intent 
                ON conversations(intent)
            """)
            
            await self.connection.commit()
            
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
        """Create or update user record"""
        try:
            await self.connection.execute("""
                INSERT OR REPLACE INTO users 
                (user_id, language_preference, location_data, metadata, last_active)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                user_id, 
                language_preference,
                json.dumps(location_data) if location_data else None,
                json.dumps(metadata) if metadata else '{}'
            ))
            
            await self.connection.commit()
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
        """Store conversation in database"""
        try:
            cursor = await self.connection.execute("""
                INSERT INTO conversations 
                (user_id, session_id, user_text, assistant_text, intent, confidence, response_time_ms, language)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id, session_id, user_text, assistant_text, 
                intent, confidence, response_time_ms, language
            ))
            
            await self.connection.commit()
            return cursor.lastrowid
            
        except Exception as e:
            logger.error(f"Failed to store conversation: {e}")
            return None
    
    async def get_user_history(
        self, 
        user_id: str, 
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get user's conversation history"""
        try:
            cursor = await self.connection.execute("""
                SELECT id, session_id, user_text, assistant_text, intent, 
                       confidence, created_at, response_time_ms, language
                FROM conversations 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            """, (user_id, limit, offset))
            
            rows = await cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to get user history for {user_id}: {e}")
            return []
    
    async def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        try:
            # Get basic user info
            cursor = await self.connection.execute("""
                SELECT created_at, last_active, language_preference, location_data, metadata
                FROM users WHERE user_id = ?
            """, (user_id,))
            
            user_info = await cursor.fetchone()
            if not user_info:
                return {}
            
            # Get conversation stats
            cursor = await self.connection.execute("""
                SELECT 
                    COUNT(*) as total_conversations,
                    COUNT(DISTINCT session_id) as total_sessions,
                    AVG(confidence) as avg_confidence,
                    AVG(response_time_ms) as avg_response_time,
                    COUNT(DISTINCT intent) as unique_intents
                FROM conversations 
                WHERE user_id = ?
            """, (user_id,))
            
            stats = await cursor.fetchone()
            
            # Get intent distribution
            cursor = await self.connection.execute("""
                SELECT intent, COUNT(*) as count
                FROM conversations 
                WHERE user_id = ? 
                GROUP BY intent 
                ORDER BY count DESC
            """, (user_id,))
            
            intent_stats = await cursor.fetchall()
            
            return {
                "user_info": dict(zip([desc[0] for desc in cursor.description], user_info)),
                "conversation_stats": dict(zip([desc[0] for desc in cursor.description], stats)) if stats else {},
                "intent_distribution": [{"intent": row[0], "count": row[1]} for row in intent_stats]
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
        """Store user feedback"""
        try:
            await self.connection.execute("""
                INSERT INTO user_feedback (user_id, conversation_id, rating, feedback_text)
                VALUES (?, ?, ?, ?)
            """, (user_id, conversation_id, rating, feedback_text))
            
            await self.connection.commit()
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
        """Store system metric"""
        try:
            await self.connection.execute("""
                INSERT INTO system_metrics (metric_name, metric_value, metric_unit, tags)
                VALUES (?, ?, ?, ?)
            """, (metric_name, metric_value, metric_unit, 
                  json.dumps(tags) if tags else '{}'))
            
            await self.connection.commit()
            return True
            
        except Exception as e:
            logger.error(f"Failed to store metric {metric_name}: {e}")
            return False
    
    async def get_system_metrics(
        self,
        metric_name: Optional[str] = None,
        hours: int = 24
    ) -> List[Dict[str, Any]]:
        """Get system metrics"""
        try:
            if metric_name:
                cursor = await self.connection.execute("""
                    SELECT metric_name, metric_value, metric_unit, tags, created_at
                    FROM system_metrics 
                    WHERE metric_name = ? 
                    AND created_at >= datetime('now', '-{} hours')
                    ORDER BY created_at DESC
                """.format(hours), (metric_name,))
            else:
                cursor = await self.connection.execute("""
                    SELECT metric_name, metric_value, metric_unit, tags, created_at
                    FROM system_metrics 
                    WHERE created_at >= datetime('now', '-{} hours')
                    ORDER BY created_at DESC
                """.format(hours))
            
            rows = await cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            return [dict(zip(columns, row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            return []
    
    async def ping(self) -> bool:
        """Test database connection"""
        try:
            cursor = await self.connection.execute("SELECT 1")
            await cursor.fetchone()
            return True
        except Exception:
            return False
