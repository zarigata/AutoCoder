from typing import List, Dict, Any, Optional
import structlog
from autocoder.rag.embeddings import EmbeddingGenerator
from autocoder.rag.document_loader import DocumentLoader
from autocoder.rag.vector_store import VectorStore
from autocoder.core.config import settings

logger = structlog.get_logger()


class RAGEngine:
    def __init__(self):
        self.embedding_generator = EmbeddingGenerator()
        self.document_loader = DocumentLoader()
        self.vector_store = VectorStore()
        self.enabled = settings.rag_enabled

    async def initialize(self) -> None:
        if not self.enabled:
            logger.info("RAG is disabled")
            return

        logger.info("Initializing RAG engine")
        await self.vector_store.initialize()
        logger.info("RAG engine initialized")

    async def index_documents(
        self,
        documents: List[str],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        if not self.enabled:
            return 0

        logger.info(f"Indexing {len(documents)} documents")

        chunks = []
        chunk_metadata = []

        for i, doc in enumerate(documents):
            doc_chunks = self.document_loader.chunk_document(
                doc,
                chunk_size=settings.rag_chunk_size,
                overlap=settings.rag_chunk_overlap
            )
            
            chunks.extend(doc_chunks)
            
            meta = metadata[i] if metadata and i < len(metadata) else {}
            for j, chunk in enumerate(doc_chunks):
                chunk_metadata.append({
                    **meta,
                    "chunk_index": j,
                    "total_chunks": len(doc_chunks)
                })

        embeddings = await self.embedding_generator.generate_embeddings(chunks)

        await self.vector_store.add_documents(chunks, embeddings, chunk_metadata)

        logger.info(f"Indexed {len(chunks)} chunks from {len(documents)} documents")
        return len(chunks)

    async def index_from_urls(self, urls: List[str]) -> int:
        if not self.enabled:
            return 0

        logger.info(f"Loading documents from {len(urls)} URLs")

        documents = []
        metadata = []

        for url in urls:
            try:
                content = await self.document_loader.load_from_url(url)
                documents.append(content)
                metadata.append({"source": url, "type": "url"})
            except Exception as e:
                logger.error(f"Failed to load {url}: {e}")

        return await self.index_documents(documents, metadata)

    async def index_from_files(self, file_paths: List[str]) -> int:
        if not self.enabled:
            return 0

        logger.info(f"Loading documents from {len(file_paths)} files")

        documents = []
        metadata = []

        for file_path in file_paths:
            try:
                content = await self.document_loader.load_from_file(file_path)
                documents.append(content)
                metadata.append({"source": file_path, "type": "file"})
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")

        return await self.index_documents(documents, metadata)

    async def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []

        top_k = top_k or settings.rag_top_k

        logger.info(f"Searching for: {query[:100]}...", top_k=top_k)

        query_embedding = await self.embedding_generator.generate_embedding(query)

        results = await self.vector_store.search(
            query_embedding,
            top_k=top_k,
            filters=filters,
            similarity_threshold=settings.rag_similarity_threshold
        )

        logger.info(f"Found {len(results)} relevant documents")

        return results

    async def get_context_for_query(
        self,
        query: str,
        max_tokens: int = 2000
    ) -> str:
        results = await self.search(query)

        if not results:
            return ""

        context_parts = []
        total_tokens = 0

        for result in results:
            text = result["text"]
            tokens = len(text.split())
            
            if total_tokens + tokens > max_tokens:
                break

            context_parts.append(text)
            total_tokens += tokens

        context = "\n\n---\n\n".join(context_parts)
        
        logger.info(f"Generated context with {total_tokens} tokens from {len(context_parts)} chunks")

        return context

    async def clear_index(self) -> None:
        if not self.enabled:
            return

        logger.info("Clearing RAG index")
        await self.vector_store.clear()
        logger.info("RAG index cleared")

    async def get_stats(self) -> Dict[str, Any]:
        if not self.enabled:
            return {"enabled": False}

        stats = await self.vector_store.get_stats()
        
        return {
            "enabled": True,
            "vector_db": settings.rag_vector_db,
            "embedding_model": settings.rag_embedding_model,
            **stats
        }
