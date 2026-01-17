from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
import structlog
from autocoder.core.config import settings

logger = structlog.get_logger()


class EmbeddingGenerator:
    def __init__(self):
        self.model_name = settings.rag_embedding_model
        self.model: SentenceTransformer | None = None
        self._initialize_model()

    def _initialize_model(self) -> None:
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise

    async def generate_embedding(self, text: str) -> List[float]:
        if not self.model:
            raise RuntimeError("Embedding model not initialized")

        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not self.model:
            raise RuntimeError("Embedding model not initialized")

        logger.info(f"Generating embeddings for {len(texts)} texts")

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 100
        )

        return embeddings.tolist()

    def get_embedding_dimension(self) -> int:
        if not self.model:
            raise RuntimeError("Embedding model not initialized")
        
        return self.model.get_sentence_embedding_dimension()
