from typing import List
import aiofiles
import httpx
from bs4 import BeautifulSoup
import structlog

logger = structlog.get_logger()


class DocumentLoader:
    def __init__(self):
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def load_from_file(self, file_path: str) -> str:
        logger.info(f"Loading document from file: {file_path}")

        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            
            logger.info(f"Loaded {len(content)} characters from {file_path}")
            return content

        except Exception as e:
            logger.error(f"Failed to load file {file_path}: {e}")
            raise

    async def load_from_url(self, url: str) -> str:
        logger.info(f"Loading document from URL: {url}")

        try:
            response = await self.http_client.get(url)
            response.raise_for_status()

            content_type = response.headers.get('content-type', '')

            if 'text/html' in content_type:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                for script in soup(["script", "style"]):
                    script.decompose()
                
                text = soup.get_text()
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                content = '\n'.join(chunk for chunk in chunks if chunk)
            else:
                content = response.text

            logger.info(f"Loaded {len(content)} characters from {url}")
            return content

        except Exception as e:
            logger.error(f"Failed to load URL {url}: {e}")
            raise

    def chunk_document(
        self,
        document: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[str]:
        words = document.split()
        chunks = []

        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:
                chunks.append(chunk)

        logger.info(f"Split document into {len(chunks)} chunks")
        return chunks

    async def close(self) -> None:
        await self.http_client.aclose()
