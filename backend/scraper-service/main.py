"""
Government Data Scraper Service
Scrapes official government websites for scheme information and populates the vector database.
"""

import asyncio
import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

import aiohttp
import asyncpg
from bs4 import BeautifulSoup
import openai
from openai import AsyncOpenAI
import chromadb
from chromadb.config import Settings

from utils.logger import setup_logger
from utils.scraper import GovernmentScraper
from utils.vector_store import VectorStore

# Initialize logger
logger = setup_logger(__name__)

class GovernmentDataScraper:
    """Main scraper service for government data"""
    
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL")
        self.vector_db_url = os.getenv("VECTOR_DB_URL", "http://localhost:8000")
        self.openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Initialize components
        self.scraper = GovernmentScraper()
        self.vector_store = VectorStore(self.vector_db_url)
        
        # Government websites to scrape
        self.target_websites = [
            {
                "name": "India.gov.in",
                "url": "https://www.india.gov.in",
                "schemes_path": "/topics/social-development/schemes",
                "priority": 1
            },
            {
                "name": "Ministry of Agriculture",
                "url": "https://agriculture.gov.in",
                "schemes_path": "/schemes",
                "priority": 1
            },
            {
                "name": "Ministry of Health",
                "url": "https://www.mohfw.gov.in",
                "schemes_path": "/schemes",
                "priority": 1
            },
            {
                "name": "Ministry of Education",
                "url": "https://www.education.gov.in",
                "schemes_path": "/schemes",
                "priority": 2
            },
            {
                "name": "Ministry of Rural Development",
                "url": "https://rural.nic.in",
                "schemes_path": "/schemes",
                "priority": 1
            }
        ]
    
    async def run_scraping_job(self):
        """Main scraping job"""
        try:
            logger.info("Starting government data scraping job")
            
            # Initialize database connection
            conn = await asyncpg.connect(self.database_url)
            
            try:
                # Scrape all target websites
                all_schemes = []
                for website in self.target_websites:
                    logger.info(f"Scraping {website['name']}")
                    schemes = await self.scraper.scrape_website(website)
                    all_schemes.extend(schemes)
                    logger.info(f"Found {len(schemes)} schemes from {website['name']}")
                
                # Process and store schemes
                processed_schemes = await self._process_schemes(all_schemes)
                
                # Store in PostgreSQL
                await self._store_schemes_in_db(conn, processed_schemes)
                
                # Store in vector database
                await self._store_schemes_in_vector_db(processed_schemes)
                
                logger.info(f"Scraping job completed. Processed {len(processed_schemes)} schemes")
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"Scraping job failed: {e}")
            raise
    
    async def _process_schemes(self, schemes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process and clean scraped scheme data"""
        processed_schemes = []
        
        for scheme in schemes:
            try:
                # Clean and validate data
                processed_scheme = {
                    "scheme_name": self._clean_text(scheme.get("name", "")),
                    "description": self._clean_text(scheme.get("description", "")),
                    "eligibility": self._clean_text(scheme.get("eligibility", "")),
                    "benefits": self._clean_text(scheme.get("benefits", "")),
                    "application_process": self._clean_text(scheme.get("application_process", "")),
                    "official_website": scheme.get("url", ""),
                    "category": self._categorize_scheme(scheme),
                    "source": scheme.get("source", ""),
                    "last_updated": datetime.utcnow(),
                }
                
                # Generate embeddings for search
                processed_scheme["embedding_text"] = self._generate_embedding_text(processed_scheme)
                
                processed_schemes.append(processed_scheme)
                
            except Exception as e:
                logger.error(f"Failed to process scheme {scheme.get('name', 'Unknown')}: {e}")
                continue
        
        return processed_schemes
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace and normalize
        text = " ".join(text.split())
        
        # Remove HTML tags if any
        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text()
        
        # Limit length
        if len(text) > 5000:
            text = text[:5000] + "..."
        
        return text.strip()
    
    def _categorize_scheme(self, scheme: Dict[str, Any]) -> str:
        """Categorize scheme based on content"""
        name = scheme.get("name", "").lower()
        description = scheme.get("description", "").lower()
        text = f"{name} {description}"
        
        # Simple keyword-based categorization
        if any(word in text for word in ["farmer", "agriculture", "crop", "kisan", "fasal"]):
            return "agriculture"
        elif any(word in text for word in ["health", "medical", "hospital", "ayushman", "arogya"]):
            return "health"
        elif any(word in text for word in ["education", "school", "student", "poshan", "digital"]):
            return "education"
        elif any(word in text for word in ["employment", "job", "mgnrega", "skill", "training"]):
            return "employment"
        elif any(word in text for word in ["loan", "financial", "mudra", "jan dhan", "insurance"]):
            return "financial_services"
        elif any(word in text for word in ["women", "child", "beti", "matru"]):
            return "women_children"
        elif any(word in text for word in ["senior", "pension", "vaya", "elderly"]):
            return "senior_citizens"
        else:
            return "general"
    
    def _generate_embedding_text(self, scheme: Dict[str, Any]) -> str:
        """Generate text for embedding generation"""
        parts = [
            scheme.get("scheme_name", ""),
            scheme.get("description", ""),
            scheme.get("eligibility", ""),
            scheme.get("benefits", ""),
            scheme.get("application_process", ""),
        ]
        
        return " ".join(filter(None, parts))
    
    async def _store_schemes_in_db(self, conn: asyncpg.Connection, schemes: List[Dict[str, Any]]):
        """Store schemes in PostgreSQL database"""
        try:
            for scheme in schemes:
                # Check if scheme already exists
                existing = await conn.fetchrow(
                    "SELECT id FROM government_schemes WHERE scheme_name = $1",
                    scheme["scheme_name"]
                )
                
                if existing:
                    # Update existing scheme
                    await conn.execute("""
                        UPDATE government_schemes 
                        SET description = $2, eligibility_criteria = $3, benefits = $4,
                            application_process = $5, official_website = $6, category = $7,
                            last_updated = $8
                        WHERE id = $1
                    """, existing["id"], scheme["description"], scheme["eligibility"],
                        scheme["benefits"], scheme["application_process"], 
                        scheme["official_website"], scheme["category"], scheme["last_updated"])
                else:
                    # Insert new scheme
                    await conn.execute("""
                        INSERT INTO government_schemes 
                        (scheme_name, description, eligibility_criteria, benefits, 
                         application_process, official_website, category, last_updated)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """, scheme["scheme_name"], scheme["description"], scheme["eligibility"],
                        scheme["benefits"], scheme["application_process"], 
                        scheme["official_website"], scheme["category"], scheme["last_updated"])
            
            logger.info(f"Stored {len(schemes)} schemes in PostgreSQL")
            
        except Exception as e:
            logger.error(f"Failed to store schemes in database: {e}")
            raise
    
    async def _store_schemes_in_vector_db(self, schemes: List[Dict[str, Any]]):
        """Store schemes in vector database for semantic search"""
        try:
            # Initialize vector store
            await self.vector_store.initialize()
            
            # Prepare documents for vector storage
            documents = []
            metadatas = []
            ids = []
            
            for i, scheme in enumerate(schemes):
                # Split long documents into chunks
                chunks = self._chunk_text(scheme["embedding_text"], max_length=1000)
                
                for j, chunk in enumerate(chunks):
                    documents.append(chunk)
                    metadatas.append({
                        "scheme_name": scheme["scheme_name"],
                        "category": scheme["category"],
                        "source": scheme["source"],
                        "chunk_index": j,
                        "last_updated": scheme["last_updated"].isoformat()
                    })
                    ids.append(f"{scheme['scheme_name']}_{i}_{j}")
            
            # Store in vector database
            await self.vector_store.add_documents(
                collection_name="government_schemes",
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Stored {len(documents)} document chunks in vector database")
            
        except Exception as e:
            logger.error(f"Failed to store schemes in vector database: {e}")
            raise
    
    def _chunk_text(self, text: str, max_length: int = 1000) -> List[str]:
        """Split text into chunks for vector storage"""
        if len(text) <= max_length:
            return [text]
        
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 > max_length and current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_length = len(word)
            else:
                current_chunk.append(word)
                current_length += len(word) + 1
        
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks

async def main():
    """Main function to run the scraper"""
    scraper_service = GovernmentDataScraper()
    
    try:
        await scraper_service.run_scraping_job()
        logger.info("Scraping job completed successfully")
    except Exception as e:
        logger.error(f"Scraping job failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
