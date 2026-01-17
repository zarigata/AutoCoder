from typing import Dict, Optional, Any
from autocoder.agents.base import Agent, AgentResult, AgentStatus
from autocoder.llm.orchestrator import LLMOrchestrator, TaskComplexity


class CoderAgent(Agent):
    def __init__(self, llm_orchestrator: LLMOrchestrator):
        super().__init__(
            name="Coder",
            description="writing, editing, and refactoring code",
            llm_orchestrator=llm_orchestrator,
            complexity=TaskComplexity.MEDIUM
        )

    def get_system_prompt(self) -> str:
        return """You are a Coder Agent, an expert software engineer skilled in multiple programming languages and frameworks.

Your responsibilities:
1. Write clean, efficient, and maintainable code
2. Follow best practices and design patterns
3. Add appropriate comments and documentation
4. Handle edge cases and errors properly
5. Write production-ready code

Guidelines:
- Use modern language features and idioms
- Follow PEP 8 for Python, ESLint for JavaScript/TypeScript
- Write self-documenting code with clear variable names
- Add type hints/annotations where applicable
- Include error handling and validation
- Consider performance and scalability
- Write modular, reusable code

Output format:
Provide the complete code with explanations. If creating multiple files, clearly separate them with file paths."""

    async def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        self.set_status(AgentStatus.RUNNING)

        if not await self.validate_input(task, context):
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error="Invalid task input"
            )

        try:
            context_info = ""
            if context:
                if "project_id" in context:
                    context_info += f"\nProject ID: {context['project_id']}"
                if "file_path" in context:
                    context_info += f"\nFile path: {context['file_path']}"
                if "existing_code" in context:
                    context_info += f"\n\nExisting code:\n```\n{context['existing_code']}\n```"
                if "language" in context:
                    context_info += f"\nLanguage: {context['language']}"
                if "framework" in context:
                    context_info += f"\nFramework: {context['framework']}"

            user_message = f"""Task: {task}{context_info}

Please write the code for this task. Provide complete, production-ready code.
If creating multiple files, clearly indicate the filename for each code block."""

            response = await self._generate_response(
                system_prompt=self.get_system_prompt(),
                user_message=user_message,
                temperature=0.3,
                max_tokens=4000
            )

            code_blocks = self._extract_code_blocks(response)
            
            # Save files to project folder if project_id is provided
            saved_files = []
            if context and "project_id" in context:
                saved_files = await self._save_code_to_project(context["project_id"], code_blocks, response)

            self.set_status(AgentStatus.SUCCESS)
            return AgentResult(
                status=AgentStatus.SUCCESS,
                output={
                    "code": response,
                    "code_blocks": code_blocks,
                    "saved_files": saved_files,
                    "language": context.get("language") if context else None,
                    "project_id": context.get("project_id") if context else None
                },
                metadata={
                    "num_code_blocks": len(code_blocks),
                    "num_files_saved": len(saved_files),
                    "has_tests": "test" in response.lower()
                }
            )

        except Exception as e:
            self.logger.error(f"Error executing coder: {e}")
            self.set_status(AgentStatus.FAILED)
            return AgentResult(
                status=AgentStatus.FAILED,
                output=None,
                error=str(e)
            )
    
    async def _save_code_to_project(self, project_id: str, code_blocks: list, full_response: str) -> list:
        """Save generated code to project folder."""
        from autocoder.core.project_manager import ProjectManager
        from pathlib import Path
        
        try:
            project_manager = ProjectManager()
            project_path = project_manager.get_project_path(project_id)
            
            if not project_path:
                self.logger.warning(f"Project {project_id} not found, skipping file save")
                return []
            
            saved_files = []
            
            # Try to extract filenames from the response
            import re
            for i, block in enumerate(code_blocks):
                # Look for filename patterns in the response
                filename = self._extract_filename(full_response, block, i)
                
                if filename:
                    file_path = project_path / filename
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    file_path.write_text(block["code"])
                    
                    project_manager.add_file_to_project(project_id, str(file_path))
                    saved_files.append(str(file_path))
                    self.logger.info(f"Saved code to {file_path}")
            
            return saved_files
            
        except Exception as e:
            self.logger.error(f"Error saving code to project: {e}")
            return []
    
    def _extract_filename(self, response: str, code_block: dict, index: int) -> Optional[str]:
        """Extract filename from response context."""
        import re
        
        # Look for common filename patterns before the code block
        patterns = [
            r'(?:file|filename|path):\s*[`"]?([a-zA-Z0-9_./\-]+\.[a-zA-Z0-9]+)[`"]?',
            r'```[a-z]*\s*#\s*([a-zA-Z0-9_./\-]+\.[a-zA-Z0-9]+)',
            r'```[a-z]*\s*//\s*([a-zA-Z0-9_./\-]+\.[a-zA-Z0-9]+)',
        ]
        
        # Search in the vicinity of the code block
        for pattern in patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            if matches and index < len(matches):
                return matches[index]
        
        # Default filename based on language
        language = code_block.get("language", "txt")
        ext_map = {
            "python": "py",
            "javascript": "js",
            "typescript": "ts",
            "java": "java",
            "cpp": "cpp",
            "c": "c",
            "go": "go",
            "rust": "rs",
            "ruby": "rb",
            "php": "php",
        }
        
        ext = ext_map.get(language, language)
        return f"generated_code_{index + 1}.{ext}"

    def _extract_code_blocks(self, response: str) -> list:
        code_blocks = []
        lines = response.split("\n")
        in_code_block = False
        current_block = []
        current_language = None

        for line in lines:
            if line.strip().startswith("```"):
                if in_code_block:
                    code_blocks.append({
                        "language": current_language,
                        "code": "\n".join(current_block)
                    })
                    current_block = []
                    current_language = None
                    in_code_block = False
                else:
                    in_code_block = True
                    lang = line.strip()[3:].strip()
                    current_language = lang if lang else "text"
            elif in_code_block:
                current_block.append(line)

        return code_blocks
