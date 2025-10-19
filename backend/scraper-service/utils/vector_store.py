"""
Vector Store Manager
Handles operations with the ChromaDB vector database for semantic search.
"""

import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
import httpx

logger = logging.getLogger(__name__)

class VectorStore:
    """Vector database manager for semantic search"""
    
    def __init__(self, vector_db_url: str):
        self.vector_db_url = vector_db_url
        self.client: Optional[chromadb.ClientAPI] = None
        self.collection_name = "government_schemes"
    
    async def initialize(self):
        """Initialize connection to vector database"""
        try:
            # For remote ChromaDB server
            if self.vector_db_url.startswith("http"):
                self.client = chromadb.HttpClient(host=self.vector_db_url.replace("http://", "").split(":")[0])
            else:
                # For local ChromaDB
                self.client = chromadb.Client(Settings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=self.vector_db_url
                ))
            
            # Create or get collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Connected to existing collection: {self.collection_name}")
            except Exception:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Government schemes and programs"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
    
    async def add_documents(
        self, 
        collection_name: str,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str]
    ):
        """Add documents to the vector database"""
        try:
            if not self.client:
                await self.initialize()
            
            # Get or create collection
            try:
                collection = self.client.get_collection(name=collection_name)
            except Exception:
                collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"description": "Government schemes and programs"}
                )
            
            # Add documents in batches to avoid memory issues
            batch_size = 100
            for i in range(0, len(documents), batch_size):
                batch_docs = documents[i:i + batch_size]
                batch_metadatas = metadatas[i:i + batch_size]
                batch_ids = ids[i:i + batch_size]
                
                collection.add(
                    documents=batch_docs,
                    metadatas=batch_metadatas,
                    ids=batch_ids
                )
                
                logger.info(f"Added batch {i//batch_size + 1} of documents to vector database")
            
            logger.info(f"Successfully added {len(documents)} documents to collection {collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to add documents to vector database: {e}")
            raise
    
    async def search_documents(
        self,
        query: str,
        collection_name: str = None,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in the vector database"""
        try:
            if not self.client:
                await self.initialize()
            
            collection_name = collection_name or self.collection_name
            
            # Get collection
            try:
                collection = self.client.get_collection(name=collection_name)
            except Exception:
                logger.warning(f"Collection {collection_name} not found")
                return []
            
            # Perform search
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_metadata
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else 0,
                        'id': results['ids'][0][i] if results['ids'] else None
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Failed to search vector database: {e}")
            return []
    
    async def update_document(
        self,
        collection_name: str,
        document_id: str,
        document: str,
        metadata: Dict[str, Any]
    ):
        """Update a document in the vector database"""
        try:
            if not self.client:
                await self.initialize()
            
            collection = self.client.get_collection(name=collection_name)
            
            collection.update(
                ids=[document_id],
                documents=[document],
                metadatas=[metadata]
            )
            
            logger.info(f"Updated document {document_id} in collection {collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to update document in vector database: {e}")
            raise
    
    async def delete_document(self, collection_name: str, document_id: str):
        """Delete a document from the vector database"""
        try:
            if not self.client:
                await self.initialize()
            
            collection = self.client.get_collection(name=collection_name)
            collection.delete(ids=[document_id])
            
            logger.info(f"Deleted document {document_id} from collection {collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to delete document from vector database: {e}")
            raise
    
    async def get_collection_stats(self, collection_name: str = None) -> Dict[str, Any]:
        """Get statistics about a collection"""
        try:
            if not self.client:
                await self.initialize()
            
            collection_name = collection_name or self.collection_name
            
            try:
                collection = self.client.get_collection(name=collection_name)
                count = collection.count()
                
                return {
                    "collection_name": collection_name,
                    "document_count": count,
                    "status": "active"
                }
            except Exception:
                return {
                    "collection_name": collection_name,
                    "document_count": 0,
                    "status": "not_found"
                }
                
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"error": str(e)}
    
    async def health_check(self) -> bool:
        """Check if the vector database is healthy"""
        try:
            if self.vector_db_url.startswith("http"):
                # Check HTTP endpoint
                async with httpx.AsyncClient() as client:
                    response = await client.get(f"{self.vector_db_url}/api/v1/heartbeat", timeout=5.0)
                    return response.status_code == 200
            else:
                # Check local client
                if not self.client:
                    await self.initialize()
                return self.client is not None
                
        except Exception as e:
            logger.error(f"Vector database health check failed: {e}")
            return False
