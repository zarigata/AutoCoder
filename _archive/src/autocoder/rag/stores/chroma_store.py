from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
import structlog

logger = structlog.get_logger()


class ChromaStore:
    def __init__(self):
        self.client = None
        self.collection = None
        self.collection_name = "autocoder_docs"

    async def initialize(self) -> None:
        logger.info("Initializing ChromaDB store")
        
        self.client = chromadb.Client(Settings(
            chroma_db_impl="duckdb+parquet",
            persist_directory="./chroma_db"
        ))

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "AutoCoder documentation and code knowledge"}
        )

        logger.info("ChromaDB store initialized")

    async def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        if not self.collection:
            raise RuntimeError("ChromaDB not initialized")

        ids = [f"doc_{i}" for i in range(len(texts))]
        
        metadatas = metadata if metadata else [{}] * len(texts)

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        logger.info(f"Added {len(texts)} documents to ChromaDB")

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        if not self.collection:
            raise RuntimeError("ChromaDB not initialized")

        where = filters if filters else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where
        )

        documents = []
        for i, doc in enumerate(results['documents'][0]):
            distance = results['distances'][0][i]
            similarity = 1 - distance
            
            if similarity >= similarity_threshold:
                documents.append({
                    "text": doc,
                    "similarity": similarity,
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {}
                })

        return documents

    async def clear(self) -> None:
        if self.client and self.collection:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(self.collection_name)
            logger.info("ChromaDB collection cleared")

    async def get_stats(self) -> Dict[str, Any]:
        if not self.collection:
            return {"document_count": 0}

        count = self.collection.count()
        
        return {
            "document_count": count,
            "collection_name": self.collection_name
        }
