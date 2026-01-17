from typing import List, Dict, Any, Optional
import structlog
from autocoder.core.config import settings

logger = structlog.get_logger()


class VectorStore:
    def __init__(self):
        self.store_type = settings.rag_vector_db
        self.store = None
        self._initialize_store()

    def _initialize_store(self) -> None:
        if self.store_type == "pgvector":
            from autocoder.rag.stores.pgvector_store import PgVectorStore
            self.store = PgVectorStore()
        elif self.store_type == "chromadb":
            from autocoder.rag.stores.chroma_store import ChromaStore
            self.store = ChromaStore()
        elif self.store_type == "faiss":
            from autocoder.rag.stores.faiss_store import FAISSStore
            self.store = FAISSStore()
        else:
            raise ValueError(f"Unsupported vector store: {self.store_type}")

        logger.info(f"Initialized vector store: {self.store_type}")

    async def initialize(self) -> None:
        await self.store.initialize()

    async def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        await self.store.add_documents(texts, embeddings, metadata)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        return await self.store.search(
            query_embedding,
            top_k=top_k,
            filters=filters,
            similarity_threshold=similarity_threshold
        )

    async def clear(self) -> None:
        await self.store.clear()

    async def get_stats(self) -> Dict[str, Any]:
        return await self.store.get_stats()
