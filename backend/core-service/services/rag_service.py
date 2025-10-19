"""
RAG (Retrieval-Augmented Generation) Service
Provides accurate information about government schemes and general knowledge.
"""

import logging
import json
from typing import Dict, List, Optional, Any
import openai
from openai import AsyncOpenAI
import httpx

logger = logging.getLogger(__name__)

class RAGService:
    """Retrieval-Augmented Generation service for accurate information"""
    
    def __init__(self, vector_db_url: str, cache_manager):
        self.vector_db_url = vector_db_url
        self.cache_manager = cache_manager
        self.client = AsyncOpenAI()
        
        # Government scheme categories
        self.scheme_categories = {
            "agriculture": ["PM Kisan", "KCC", "PM Fasal Bima", "Soil Health Card"],
            "health": ["Ayushman Bharat", "PM Jan Arogya", "National Health Mission"],
            "education": ["PM Poshan", "Digital India", "Skill India"],
            "employment": ["MGNREGA", "PM Mudra", "Startup India"],
            "financial": ["Jan Dhan", "PM Jeevan Jyoti", "PM Suraksha Bima"],
            "women": ["PM Matru Vandana", "Beti Bachao Beti Padhao"],
            "senior_citizens": ["PM Vaya Vandana", "Atal Pension"]
        }
    
    async def get_scheme_info(self, query: str, language: str = "en") -> str:
        """
        Get information about government schemes using RAG
        
        Args:
            query: User's question about schemes
            language: User's preferred language
            
        Returns:
            Accurate information about the scheme
        """
        try:
            # Check cache first
            cache_key = f"scheme:{hash(query)}:{language}"
            cached_response = await self.cache_manager.get(cache_key)
            
            if cached_response:
                logger.info("Returning cached scheme information")
                return cached_response
            
            # Retrieve relevant documents from vector database
            relevant_docs = await self._retrieve_documents(query)
            
            if not relevant_docs:
                return self._get_fallback_scheme_info(query, language)
            
            # Generate response using retrieved context
            response = await self._generate_response(query, relevant_docs, language)
            
            # Cache the response
            await self.cache_manager.set(cache_key, response, ttl=3600)  # 1 hour
            
            return response
            
        except Exception as e:
            logger.error(f"RAG service error: {e}")
            return self._get_fallback_scheme_info(query, language)
    
    async def get_general_info(self, query: str, language: str = "en") -> str:
        """
        Get general information using RAG
        
        Args:
            query: User's general question
            language: User's preferred language
            
        Returns:
            Helpful information
        """
        try:
            # Check cache first
            cache_key = f"general:{hash(query)}:{language}"
            cached_response = await self.cache_manager.get(cache_key)
            
            if cached_response:
                return cached_response
            
            # Retrieve relevant documents
            relevant_docs = await self._retrieve_documents(query)
            
            # Generate response
            response = await self._generate_response(query, relevant_docs, language)
            
            # Cache the response
            await self.cache_manager.set(cache_key, response, ttl=1800)  # 30 minutes
            
            return response
            
        except Exception as e:
            logger.error(f"General info RAG error: {e}")
            return "I'm sorry, I couldn't find specific information about that. Could you please rephrase your question or ask about government schemes, weather, or agriculture?"
    
    async def _retrieve_documents(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents from vector database
        
        Args:
            query: Search query
            top_k: Number of documents to retrieve
            
        Returns:
            List of relevant documents
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.vector_db_url}/search",
                    json={
                        "query": query,
                        "top_k": top_k,
                        "filter": {"source": "government_schemes"}
                    },
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("documents", [])
                else:
                    logger.warning(f"Vector DB search failed: {response.status_code}")
                    return []
                    
        except Exception as e:
            logger.error(f"Document retrieval failed: {e}")
            return []
    
    async def _generate_response(
        self, 
        query: str, 
        documents: List[Dict[str, Any]], 
        language: str
    ) -> str:
        """
        Generate response using retrieved documents and GPT
        
        Args:
            query: Original user query
            documents: Retrieved relevant documents
            language: User's preferred language
            
        Returns:
            Generated response
        """
        try:
            # Prepare context from documents
            context = "\n\n".join([
                f"Document {i+1}:\n{doc.get('content', '')}"
                for i, doc in enumerate(documents)
            ])
            
            system_prompt = f"""
            You are a helpful voice assistant for rural India. Use the provided documents to answer the user's question accurately and concisely.
            
            Guidelines:
            - Only use information from the provided documents
            - If the documents don't contain the answer, say so clearly
            - Keep responses concise (under 150 words) for voice delivery
            - Use simple, clear language
            - Include specific details like eligibility, benefits, and application process
            - If mentioning schemes, include official names and key benefits
            
            Context documents:
            {context}
            """
            
            user_prompt = f"Question: {query}\n\nPlease provide a helpful answer based on the documents above."
            
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "I'm sorry, I couldn't generate a proper response. Please try asking your question differently."
    
    def _get_fallback_scheme_info(self, query: str, language: str) -> str:
        """
        Provide fallback information when RAG fails
        
        Args:
            query: User's query
            language: User's language
            
        Returns:
            Fallback response
        """
        query_lower = query.lower()
        
        # Check for specific schemes
        if "kisan" in query_lower or "farmer" in query_lower:
            return """
            PM Kisan is a government scheme that provides income support of ₹6,000 per year to small and marginal farmers. 
            The amount is transferred directly to farmers' bank accounts in three equal installments. 
            To apply, visit the PM Kisan portal or contact your local agriculture office.
            """
        
        elif "ayushman" in query_lower or "health" in query_lower:
            return """
            Ayushman Bharat provides health insurance coverage of up to ₹5 lakh per family per year for secondary and tertiary care hospitalization. 
            It covers over 10 crore families. To check eligibility and apply, visit the Ayushman Bharat website or call 14555.
            """
        
        elif "mgnrega" in query_lower or "employment" in query_lower:
            return """
            MGNREGA guarantees 100 days of wage employment per year to rural households. 
            Workers are entitled to minimum wages and unemployment allowance if work is not provided. 
            Contact your local Gram Panchayat to register and get a job card.
            """
        
        else:
            return """
            I can help you with information about various government schemes including:
            - PM Kisan (farmer income support)
            - Ayushman Bharat (health insurance)
            - MGNREGA (employment guarantee)
            - PM Mudra (micro loans)
            - And many more!
            
            Please ask about a specific scheme for detailed information.
            """
    
    async def ping(self) -> bool:
        """Check if vector database is accessible"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.vector_db_url}/health", timeout=5.0)
                return response.status_code == 200
        except Exception:
            return False
