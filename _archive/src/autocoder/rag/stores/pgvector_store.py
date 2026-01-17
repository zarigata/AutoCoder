from typing import List, Dict, Any, Optional
import structlog

logger = structlog.get_logger()


class PgVectorStore:
    def __init__(self):
        self.pool = None
        self.table_name = "documents"

    async def initialize(self) -> None:
        logger.info("Initializing pgvector store")
        
        try:
            import asyncpg
            from autocoder.core.config import settings
            
            self.pool = await asyncpg.create_pool(
                settings.database_url.replace("postgresql+asyncpg://", "postgresql://"),
                min_size=5,
                max_size=20
            )

            async with self.pool.acquire() as conn:
                await conn.execute('CREATE EXTENSION IF NOT EXISTS vector')
                
                await conn.execute(f'''
                    CREATE TABLE IF NOT EXISTS {self.table_name} (
                        id SERIAL PRIMARY KEY,
                        text TEXT NOT NULL,
                        embedding vector(384),
                        metadata JSONB,
                        created_at TIMESTAMP DEFAULT NOW()
                    )
                ''')
                
                await conn.execute(f'''
                    CREATE INDEX IF NOT EXISTS {self.table_name}_embedding_idx 
                    ON {self.table_name} USING ivfflat (embedding vector_cosine_ops)
                ''')

            logger.info("pgvector store initialized")

        except Exception as e:
            logger.error(f"Failed to initialize pgvector: {e}")
            raise

    async def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        if not self.pool:
            raise RuntimeError("pgvector not initialized")

        async with self.pool.acquire() as conn:
            for i, (text, embedding) in enumerate(zip(texts, embeddings)):
                meta = metadata[i] if metadata and i < len(metadata) else {}
                
                await conn.execute(
                    f'INSERT INTO {self.table_name} (text, embedding, metadata) VALUES ($1, $2, $3)',
                    text,
                    embedding,
                    meta
                )

        logger.info(f"Added {len(texts)} documents to pgvector")

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        if not self.pool:
            raise RuntimeError("pgvector not initialized")

        async with self.pool.acquire() as conn:
            query = f'''
                SELECT text, metadata, 1 - (embedding <=> $1) as similarity
                FROM {self.table_name}
                WHERE 1 - (embedding <=> $1) >= $2
                ORDER BY embedding <=> $1
                LIMIT $3
            '''
            
            rows = await conn.fetch(query, query_embedding, similarity_threshold, top_k)

            results = []
            for row in rows:
                doc_metadata = dict(row['metadata']) if row['metadata'] else {}
                
                if filters:
                    if not all(doc_metadata.get(k) == v for k, v in filters.items()):
                        continue

                results.append({
                    "text": row['text'],
                    "similarity": float(row['similarity']),
                    "metadata": doc_metadata
                })

            return results

    async def clear(self) -> None:
        if not self.pool:
            return

        async with self.pool.acquire() as conn:
            await conn.execute(f'TRUNCATE TABLE {self.table_name}')

        logger.info("pgvector store cleared")

    async def get_stats(self) -> Dict[str, Any]:
        if not self.pool:
            return {"document_count": 0}

        async with self.pool.acquire() as conn:
            count = await conn.fetchval(f'SELECT COUNT(*) FROM {self.table_name}')

        return {
            "document_count": count,
            "table_name": self.table_name
        }

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()
