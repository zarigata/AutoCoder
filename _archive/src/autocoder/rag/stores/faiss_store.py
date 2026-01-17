from typing import List, Dict, Any, Optional
import numpy as np
import faiss
import pickle
import os
import structlog

logger = structlog.get_logger()


class FAISSStore:
    def __init__(self):
        self.index = None
        self.documents: List[str] = []
        self.metadata: List[Dict[str, Any]] = []
        self.dimension = 384
        self.index_file = "./faiss_index.bin"
        self.data_file = "./faiss_data.pkl"

    async def initialize(self) -> None:
        logger.info("Initializing FAISS store")

        if os.path.exists(self.index_file) and os.path.exists(self.data_file):
            self._load_index()
        else:
            self.index = faiss.IndexFlatL2(self.dimension)
            self.documents = []
            self.metadata = []

        logger.info("FAISS store initialized")

    async def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        if self.index is None:
            raise RuntimeError("FAISS not initialized")

        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        self.index.add(embeddings_array)
        self.documents.extend(texts)
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{}] * len(texts))

        self._save_index()

        logger.info(f"Added {len(texts)} documents to FAISS")

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        if self.index is None:
            raise RuntimeError("FAISS not initialized")

        query_array = np.array([query_embedding], dtype=np.float32)
        
        distances, indices = self.index.search(query_array, top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.documents):
                distance = distances[0][i]
                similarity = 1 / (1 + distance)
                
                if similarity >= similarity_threshold:
                    doc_metadata = self.metadata[idx] if idx < len(self.metadata) else {}
                    
                    if filters:
                        if not all(doc_metadata.get(k) == v for k, v in filters.items()):
                            continue

                    results.append({
                        "text": self.documents[idx],
                        "similarity": float(similarity),
                        "metadata": doc_metadata
                    })

        return results

    async def clear(self) -> None:
        self.index = faiss.IndexFlatL2(self.dimension)
        self.documents = []
        self.metadata = []
        
        if os.path.exists(self.index_file):
            os.remove(self.index_file)
        if os.path.exists(self.data_file):
            os.remove(self.data_file)

        logger.info("FAISS store cleared")

    async def get_stats(self) -> Dict[str, Any]:
        return {
            "document_count": len(self.documents),
            "index_size": self.index.ntotal if self.index else 0
        }

    def _save_index(self) -> None:
        if self.index:
            faiss.write_index(self.index, self.index_file)
        
        with open(self.data_file, 'wb') as f:
            pickle.dump({
                'documents': self.documents,
                'metadata': self.metadata
            }, f)

    def _load_index(self) -> None:
        self.index = faiss.read_index(self.index_file)
        
        with open(self.data_file, 'rb') as f:
            data = pickle.load(f)
            self.documents = data['documents']
            self.metadata = data['metadata']

        logger.info(f"Loaded FAISS index with {len(self.documents)} documents")
