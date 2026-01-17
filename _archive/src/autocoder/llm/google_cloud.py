"""
Google Cloud Platform integrations for AutoCoder.
Includes Vertex AI, Cloud Code, and other GCP services.
"""

import os
import logging
from typing import List, Optional, Dict, Any
import asyncio

from .base import LLMProvider, Message, LLMResponse

logger = logging.getLogger(__name__)


class VertexAIProvider(LLMProvider):
    """
    Google Cloud Vertex AI provider for advanced AI models.
    Supports PaLM 2, Gemini Pro, and Codey models.
    """
    
    def __init__(
        self,
        project_id: Optional[str] = None,
        location: str = "us-central1",
        credentials_path: Optional[str] = None
    ):
        self.project_id = project_id or os.getenv("GOOGLE_CLOUD_PROJECT")
        self.location = location
        self.credentials_path = credentials_path or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        self.client = None
        
        if not self.project_id:
            logger.warning("Google Cloud project ID not set. Vertex AI will not be available.")
    
    async def initialize(self):
        """Initialize Vertex AI client."""
        try:
            from google.cloud import aiplatform
            
            aiplatform.init(
                project=self.project_id,
                location=self.location,
                credentials=self.credentials_path
            )
            
            self.client = aiplatform
            logger.info(f"Initialized Vertex AI for project {self.project_id}")
            
        except ImportError:
            logger.error("google-cloud-aiplatform not installed. Run: pip install google-cloud-aiplatform")
        except Exception as e:
            logger.error(f"Failed to initialize Vertex AI: {e}")
    
    async def generate(
        self,
        messages: List[Message],
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ) -> LLMResponse:
        """Generate response using Vertex AI."""
        
        if not self.client:
            await self.initialize()
        
        if not self.client:
            raise RuntimeError("Vertex AI client not initialized")
        
        try:
            from vertexai.preview.generative_models import GenerativeModel
            
            # Convert messages to Vertex AI format
            prompt = self._format_messages(messages)
            
            # Initialize model
            model_instance = GenerativeModel(model)
            
            # Generate response
            response = await asyncio.to_thread(
                model_instance.generate_content,
                prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                }
            )
            
            content = response.text
            
            return LLMResponse(
                content=content,
                model=model,
                provider="vertex_ai",
                usage={
                    "prompt_tokens": len(prompt.split()),
                    "completion_tokens": len(content.split()),
                    "total_tokens": len(prompt.split()) + len(content.split())
                }
            )
            
        except Exception as e:
            logger.error(f"Vertex AI generation failed: {e}")
            raise
    
    async def stream_generate(
        self,
        messages: List[Message],
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs
    ):
        """Stream response from Vertex AI."""
        
        if not self.client:
            await self.initialize()
        
        try:
            from vertexai.preview.generative_models import GenerativeModel
            
            prompt = self._format_messages(messages)
            model_instance = GenerativeModel(model)
            
            response_stream = model_instance.generate_content(
                prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                },
                stream=True
            )
            
            for chunk in response_stream:
                if chunk.text:
                    yield chunk.text
                    
        except Exception as e:
            logger.error(f"Vertex AI streaming failed: {e}")
            raise
    
    def _format_messages(self, messages: List[Message]) -> str:
        """Format messages for Vertex AI."""
        formatted = []
        for msg in messages:
            if msg.role == "system":
                formatted.append(f"Instructions: {msg.content}")
            elif msg.role == "user":
                formatted.append(f"User: {msg.content}")
            elif msg.role == "assistant":
                formatted.append(f"Assistant: {msg.content}")
        
        return "\n\n".join(formatted)
    
    async def health_check(self) -> bool:
        """Check if Vertex AI is accessible."""
        try:
            if not self.client:
                await self.initialize()
            
            return self.client is not None and self.project_id is not None
            
        except Exception as e:
            logger.error(f"Vertex AI health check failed: {e}")
            return False


class CodeyProvider(LLMProvider):
    """
    Google Cloud Codey models for code generation.
    Specialized models for coding tasks.
    """
    
    def __init__(
        self,
        project_id: Optional[str] = None,
        location: str = "us-central1"
    ):
        self.project_id = project_id or os.getenv("GOOGLE_CLOUD_PROJECT")
        self.location = location
        self.client = None
    
    async def initialize(self):
        """Initialize Codey client."""
        try:
            from google.cloud import aiplatform
            
            aiplatform.init(
                project=self.project_id,
                location=self.location
            )
            
            self.client = aiplatform
            logger.info("Initialized Codey models")
            
        except Exception as e:
            logger.error(f"Failed to initialize Codey: {e}")
    
    async def generate(
        self,
        messages: List[Message],
        model: str = "code-bison",
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs
    ) -> LLMResponse:
        """Generate code using Codey models."""
        
        if not self.client:
            await self.initialize()
        
        try:
            from vertexai.preview.language_models import CodeGenerationModel
            
            # Get the last user message as the prompt
            prompt = next((m.content for m in reversed(messages) if m.role == "user"), "")
            
            # Initialize model
            model_instance = CodeGenerationModel.from_pretrained(model)
            
            # Generate code
            response = await asyncio.to_thread(
                model_instance.predict,
                prefix=prompt,
                temperature=temperature,
                max_output_tokens=max_tokens
            )
            
            content = response.text
            
            return LLMResponse(
                content=content,
                model=model,
                provider="codey",
                usage={
                    "prompt_tokens": len(prompt.split()),
                    "completion_tokens": len(content.split()),
                    "total_tokens": len(prompt.split()) + len(content.split())
                }
            )
            
        except Exception as e:
            logger.error(f"Codey generation failed: {e}")
            raise
    
    async def stream_generate(
        self,
        messages: List[Message],
        model: str = "code-bison",
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs
    ):
        """Stream code generation."""
        # Codey doesn't support streaming, so we'll yield the complete response
        response = await self.generate(messages, model, temperature, max_tokens, **kwargs)
        yield response.content
    
    async def health_check(self) -> bool:
        """Check if Codey is accessible."""
        try:
            if not self.client:
                await self.initialize()
            
            return self.client is not None
            
        except Exception as e:
            logger.error(f"Codey health check failed: {e}")
            return False


class CloudCodeIntegration:
    """
    Integration with Google Cloud Code for enhanced development capabilities.
    """
    
    def __init__(self):
        self.gcloud_path = self._find_gcloud_cli()
    
    def _find_gcloud_cli(self) -> Optional[str]:
        """Find gcloud CLI installation."""
        import shutil
        return shutil.which("gcloud")
    
    async def is_authenticated(self) -> bool:
        """Check if gcloud is authenticated."""
        if not self.gcloud_path:
            return False
        
        try:
            import subprocess
            result = subprocess.run(
                [self.gcloud_path, "auth", "list", "--format=json"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                import json
                accounts = json.loads(result.stdout)
                return len(accounts) > 0
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to check gcloud auth: {e}")
            return False
    
    async def get_active_project(self) -> Optional[str]:
        """Get the active GCP project."""
        if not self.gcloud_path:
            return None
        
        try:
            import subprocess
            result = subprocess.run(
                [self.gcloud_path, "config", "get-value", "project"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                return result.stdout.strip()
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get active project: {e}")
            return None
    
    async def list_available_models(self) -> List[Dict[str, Any]]:
        """List available AI models in GCP."""
        models = [
            {
                "name": "gemini-pro",
                "provider": "vertex_ai",
                "description": "Google's most capable AI model",
                "capabilities": ["text", "code", "reasoning"]
            },
            {
                "name": "gemini-pro-vision",
                "provider": "vertex_ai",
                "description": "Multimodal model with vision capabilities",
                "capabilities": ["text", "image", "code"]
            },
            {
                "name": "code-bison",
                "provider": "codey",
                "description": "Specialized code generation model",
                "capabilities": ["code"]
            },
            {
                "name": "codechat-bison",
                "provider": "codey",
                "description": "Conversational code assistant",
                "capabilities": ["code", "chat"]
            },
            {
                "name": "code-gecko",
                "provider": "codey",
                "description": "Fast code completion model",
                "capabilities": ["code", "completion"]
            }
        ]
        
        return models
    
    async def deploy_to_cloud_run(
        self,
        code_path: str,
        service_name: str,
        region: str = "us-central1"
    ) -> Dict[str, Any]:
        """Deploy generated code to Google Cloud Run."""
        if not self.gcloud_path:
            raise RuntimeError("gcloud CLI not found")
        
        try:
            import subprocess
            
            # Build and deploy
            result = subprocess.run(
                [
                    self.gcloud_path, "run", "deploy", service_name,
                    "--source", code_path,
                    "--region", region,
                    "--allow-unauthenticated"
                ],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                return {
                    "status": "success",
                    "service": service_name,
                    "region": region,
                    "output": result.stdout
                }
            else:
                return {
                    "status": "failed",
                    "error": result.stderr
                }
                
        except Exception as e:
            logger.error(f"Cloud Run deployment failed: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
