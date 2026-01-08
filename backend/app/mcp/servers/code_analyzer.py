"""
Code Analysis MCP Server.

Provides code analysis capabilities including:
- Linting (ESLint for JS, Pylint for Python, etc.)
- Formatting (Prettier, Black, etc.)
- Static analysis (complexity, duplication)
- Code smell detection

Equivalent to ESLint, Pylint, Prettier, Black, SonarQube.
"""

import asyncio
import json
import re
import subprocess
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.mcp.base import MCPTool, MCPToolResult


class Language(str, Enum):
    """Supported programming languages."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    GO = "go"
    RUST = "rust"
    JAVA = "java"


class AnalysisType(str, Enum):
    """Types of code analysis."""
    LINT = "lint"
    FORMAT = "format"
    COMPLEXITY = "complexity"
    DUPLICATION = "duplication"
    SECURITY = "security"


class CodeAnalyzerMCP:
    """
    Code Analysis MCP Server.

    Provides comprehensive code analysis in a sandboxed environment.
    """

    def __init__(self, workspace_root: Optional[Path] = None):
        """
        Initialize code analyzer.

        Args:
            workspace_root: Root directory for analysis (for sandboxing)
        """
        self.workspace_root = workspace_root or Path.cwd()
        self.max_file_size = 10 * 1024 * 1024  # 10MB max file size

    def get_tools(self) -> List[MCPTool]:
        """Get available code analysis tools."""
        return [
            MCPTool(
                name="code_lint",
                description="Lint code files",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to file or directory to lint"
                        },
                        "language": {
                            "type": "string",
                            "enum": ["python", "javascript", "typescript", "go", "rust", "java"],
                            "description": "Programming language (auto-detected if not provided)"
                        },
                        "config_file": {
                            "type": "string",
                            "description": "Path to linter config file (optional)"
                        },
                        "fix": {
                            "type": "boolean",
                            "description": "Auto-fix issues if possible",
                            "default": False
                        }
                    },
                    "required": ["file_path"]
                }
            ),
            MCPTool(
                name="code_format",
                description="Format code files",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to file or directory to format"
                        },
                        "language": {
                            "type": "string",
                            "enum": ["python", "javascript", "typescript", "go", "rust", "java"],
                            "description": "Programming language"
                        },
                        "config_file": {
                            "type": "string",
                            "description": "Path to formatter config file (optional)"
                        },
                        "check_only": {
                            "type": "boolean",
                            "description": "Only check formatting without modifying files",
                            "default": False
                        }
                    },
                    "required": ["file_path"]
                }
            ),
            MCPTool(
                name="code_analyze_complexity",
                description="Analyze code complexity",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to file or directory"
                        },
                        "threshold": {
                            "type": "integer",
                            "description": "Complexity threshold for warnings",
                            "default": 10
                        }
                    },
                    "required": ["file_path"]
                }
            ),
            MCPTool(
                name="code_detect_smells",
                description="Detect code smells and anti-patterns",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to file to analyze"
                        },
                        "language": {
                            "type": "string",
                            "enum": ["python", "javascript", "typescript"],
                            "description": "Programming language"
                        }
                    },
                    "required": ["file_path"]
                }
            ),
            MCPTool(
                name="code_security_scan",
                description="Scan code for security vulnerabilities",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to file or directory"
                        },
                        "language": {
                            "type": "string",
                            "enum": ["python", "javascript", "typescript"],
                            "description": "Programming language"
                        }
                    },
                    "required": ["file_path"]
                }
            ),
        ]

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> MCPToolResult:
        """
        Execute a code analysis tool.

        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        try:
            if tool_name == "code_lint":
                return await self._lint_code(arguments)
            elif tool_name == "code_format":
                return await self._format_code(arguments)
            elif tool_name == "code_analyze_complexity":
                return await self._analyze_complexity(arguments)
            elif tool_name == "code_detect_smells":
                return await self._detect_smells(arguments)
            elif tool_name == "code_security_scan":
                return await self._security_scan(arguments)
            else:
                return MCPToolResult(
                    success=False,
                    output="",
                    error=f"Unknown tool: {tool_name}"
                )
        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Code analysis failed: {str(e)}"
            )

    async def _lint_code(self, args: Dict[str, Any]) -> MCPToolResult:
        """Lint code files."""
        file_path = Path(args["file_path"])

        # Security: validate path is within workspace
        if not self._validate_path(file_path):
            return MCPToolResult(
                success=False,
                output="",
                error="Path is outside allowed workspace"
            )

        if not file_path.exists():
            return MCPToolResult(
                success=False,
                output="",
                error=f"File not found: {file_path}"
            )

        # Detect language
        language = args.get("language")
        if not language:
            language = self._detect_language(file_path)

        if not language:
            return MCPToolResult(
                success=False,
                output="",
                error="Could not detect language. Please specify explicitly."
            )

        language_enum = Language(language)
        fix = args.get("fix", False)

        # Run appropriate linter
        if language_enum == Language.PYTHON:
            result = await self._lint_python(file_path, fix)
        elif language_enum in [Language.JAVASCRIPT, Language.TYPESCRIPT]:
            result = await self._lint_javascript(file_path, fix)
        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Linting not implemented for {language}"
            )

        return result

    async def _lint_python(self, file_path: Path, fix: bool) -> MCPToolResult:
        """Lint Python code using pylint/flake8."""
        # Try pylint first
        try:
            cmd = ["python", "-m", "pylint", str(file_path), "--output-format=json"]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode in [0, 1, 2]:  # Pylint returns non-zero for warnings
                try:
                    issues = json.loads(stdout.decode())
                    output = self._format_lint_output(issues, "pylint")

                    return MCPToolResult(
                        success=len(issues) == 0,
                        output=output,
                        metadata={
                            "linter": "pylint",
                            "issues_count": len(issues),
                            "issues": issues
                        }
                    )
                except json.JSONDecodeError:
                    # Pylint might not be available
                    pass

        except FileNotFoundError:
            pass  # Pylint not installed

        # Fallback to flake8
        try:
            cmd = ["python", "-m", "flake8", str(file_path), "--format=json"]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            # Parse flake8 output (it's not JSON by default, so parse text)
            output_text = stdout.decode()

            if output_text:
                issues = self._parse_flake8_output(output_text)
                output = self._format_lint_output(issues, "flake8")

                return MCPToolResult(
                    success=len(issues) == 0,
                    output=output,
                    metadata={
                        "linter": "flake8",
                        "issues_count": len(issues),
                        "issues": issues
                    }
                )
            else:
                return MCPToolResult(
                    success=True,
                    output="No linting issues found",
                    metadata={"linter": "flake8", "issues_count": 0}
                )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="No Python linter found (install pylint or flake8)"
            )

    async def _lint_javascript(self, file_path: Path, fix: bool) -> MCPToolResult:
        """Lint JavaScript/TypeScript using ESLint."""
        try:
            cmd = ["npx", "eslint", str(file_path), "--format=json"]

            if fix:
                cmd.append("--fix")

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            try:
                results = json.loads(stdout.decode())

                if results and len(results) > 0:
                    file_result = results[0]
                    messages = file_result.get("messages", [])

                    output = self._format_eslint_output(messages)

                    return MCPToolResult(
                        success=len(messages) == 0,
                        output=output,
                        metadata={
                            "linter": "eslint",
                            "issues_count": len(messages),
                            "issues": messages
                        }
                    )
                else:
                    return MCPToolResult(
                        success=True,
                        output="No linting issues found",
                        metadata={"linter": "eslint", "issues_count": 0}
                    )

            except json.JSONDecodeError:
                return MCPToolResult(
                    success=False,
                    output="",
                    error="Failed to parse ESLint output"
                )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="ESLint not found (install with: npm install -g eslint)"
            )

    async def _format_code(self, args: Dict[str, Any]) -> MCPToolResult:
        """Format code files."""
        file_path = Path(args["file_path"])

        if not self._validate_path(file_path):
            return MCPToolResult(
                success=False,
                output="",
                error="Path is outside allowed workspace"
            )

        if not file_path.exists():
            return MCPToolResult(
                success=False,
                output="",
                error=f"File not found: {file_path}"
            )

        language = args.get("language") or self._detect_language(file_path)
        if not language:
            return MCPToolResult(
                success=False,
                output="",
                error="Could not detect language"
            )

        language_enum = Language(language)
        check_only = args.get("check_only", False)

        if language_enum == Language.PYTHON:
            return await self._format_python(file_path, check_only)
        elif language_enum in [Language.JAVASCRIPT, Language.TYPESCRIPT]:
            return await self._format_javascript(file_path, check_only)
        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Formatting not implemented for {language}"
            )

    async def _format_python(self, file_path: Path, check_only: bool) -> MCPToolResult:
        """Format Python code using Black."""
        try:
            cmd = ["python", "-m", "black"]

            if check_only:
                cmd.append("--check")

            cmd.append(str(file_path))

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            output = stdout.decode()
            success = process.returncode == 0

            if check_only:
                message = "Code is already formatted" if success else "Code needs formatting"
            else:
                message = "Code formatted successfully" if success else "Formatting failed"

            return MCPToolResult(
                success=success,
                output=f"{message}\n\n{output}",
                metadata={"formatter": "black", "modified": not check_only and success}
            )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="Black not found (install with: pip install black)"
            )

    async def _format_javascript(self, file_path: Path, check_only: bool) -> MCPToolResult:
        """Format JavaScript/TypeScript using Prettier."""
        try:
            cmd = ["npx", "prettier"]

            if check_only:
                cmd.extend(["--check", str(file_path)])
            else:
                cmd.extend(["--write", str(file_path)])

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            success = process.returncode == 0
            output = stdout.decode()

            if check_only:
                message = "Code is already formatted" if success else "Code needs formatting"
            else:
                message = "Code formatted successfully" if success else "Formatting failed"

            return MCPToolResult(
                success=success,
                output=f"{message}\n\n{output}",
                metadata={"formatter": "prettier", "modified": not check_only and success}
            )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="Prettier not found (install with: npm install -g prettier)"
            )

    async def _analyze_complexity(self, args: Dict[str, Any]) -> MCPToolResult:
        """Analyze code complexity."""
        file_path = Path(args["file_path"])
        threshold = args.get("threshold", 10)

        if not self._validate_path(file_path):
            return MCPToolResult(
                success=False,
                output="",
                error="Path is outside allowed workspace"
            )

        if not file_path.exists():
            return MCPToolResult(
                success=False,
                output="",
                error=f"File not found: {file_path}"
            )

        # Basic cyclomatic complexity analysis for Python
        language = self._detect_language(file_path)

        if language == "python":
            return await self._analyze_python_complexity(file_path, threshold)
        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Complexity analysis not implemented for {language}"
            )

    async def _analyze_python_complexity(self, file_path: Path, threshold: int) -> MCPToolResult:
        """Analyze Python code complexity using radon."""
        try:
            cmd = ["python", "-m", "radon", "cc", str(file_path), "-j"]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            try:
                results = json.loads(stdout.decode())

                # Format results
                complex_functions = []
                total_complexity = 0

                for file, functions in results.items():
                    for func in functions:
                        complexity = func.get("complexity", 0)
                        total_complexity += complexity

                        if complexity > threshold:
                            complex_functions.append({
                                "name": func.get("name"),
                                "complexity": complexity,
                                "line": func.get("lineno")
                            })

                output = f"Complexity Analysis\n"
                output += f"Threshold: {threshold}\n"
                output += f"Total Complexity: {total_complexity}\n\n"

                if complex_functions:
                    output += "Functions exceeding threshold:\n"
                    for func in complex_functions:
                        output += f"  - {func['name']} (line {func['line']}): {func['complexity']}\n"
                else:
                    output += "All functions are below complexity threshold"

                return MCPToolResult(
                    success=len(complex_functions) == 0,
                    output=output,
                    metadata={
                        "total_complexity": total_complexity,
                        "complex_functions": complex_functions
                    }
                )

            except json.JSONDecodeError:
                return MCPToolResult(
                    success=False,
                    output="",
                    error="Failed to parse radon output"
                )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="Radon not found (install with: pip install radon)"
            )

    async def _detect_smells(self, args: Dict[str, Any]) -> MCPToolResult:
        """Detect code smells."""
        file_path = Path(args["file_path"])

        if not self._validate_path(file_path):
            return MCPToolResult(
                success=False,
                output="",
                error="Path is outside allowed workspace"
            )

        # Read file content
        try:
            content = file_path.read_text()
        except Exception as e:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Failed to read file: {e}"
            )

        smells = []

        # Detect common code smells
        # Long functions
        lines = content.split('\n')
        in_function = False
        function_start = 0
        function_name = ""

        for i, line in enumerate(lines):
            if re.match(r'^\s*def\s+\w+', line):
                in_function = True
                function_start = i
                function_name = re.search(r'def\s+(\w+)', line).group(1)
            elif in_function and not line.strip().startswith(' ') and line.strip():
                function_length = i - function_start
                if function_length > 50:
                    smells.append({
                        "type": "long_function",
                        "severity": "medium",
                        "line": function_start + 1,
                        "message": f"Function '{function_name}' is too long ({function_length} lines)"
                    })
                in_function = False

        # Too many parameters
        for i, line in enumerate(lines):
            match = re.match(r'^\s*def\s+(\w+)\((.*?)\)', line)
            if match:
                func_name = match.group(1)
                params = match.group(2)
                param_count = len([p for p in params.split(',') if p.strip()])

                if param_count > 5:
                    smells.append({
                        "type": "too_many_parameters",
                        "severity": "medium",
                        "line": i + 1,
                        "message": f"Function '{func_name}' has too many parameters ({param_count})"
                    })

        # Magic numbers
        for i, line in enumerate(lines):
            # Find numeric literals (excluding 0, 1, -1)
            numbers = re.findall(r'\b([2-9]\d+)\b', line)
            if numbers and not line.strip().startswith('#'):
                smells.append({
                    "type": "magic_number",
                    "severity": "low",
                    "line": i + 1,
                    "message": f"Magic number(s) found: {', '.join(numbers)}"
                })

        output = f"Code Smells Detected: {len(smells)}\n\n"

        for smell in smells:
            output += f"[{smell['severity'].upper()}] Line {smell['line']}: {smell['message']}\n"

        if not smells:
            output = "No code smells detected"

        return MCPToolResult(
            success=len(smells) == 0,
            output=output,
            metadata={"smells": smells, "count": len(smells)}
        )

    async def _security_scan(self, args: Dict[str, Any]) -> MCPToolResult:
        """Scan for security vulnerabilities."""
        file_path = Path(args["file_path"])

        if not self._validate_path(file_path):
            return MCPToolResult(
                success=False,
                output="",
                error="Path is outside allowed workspace"
            )

        language = args.get("language") or self._detect_language(file_path)

        if language == "python":
            return await self._security_scan_python(file_path)
        else:
            return MCPToolResult(
                success=False,
                output="",
                error=f"Security scanning not implemented for {language}"
            )

    async def _security_scan_python(self, file_path: Path) -> MCPToolResult:
        """Scan Python code for security issues using bandit."""
        try:
            cmd = ["python", "-m", "bandit", "-f", "json", str(file_path)]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            try:
                results = json.loads(stdout.decode())
                issues = results.get("results", [])

                output = f"Security Scan Results\n"
                output += f"Issues Found: {len(issues)}\n\n"

                for issue in issues:
                    output += f"[{issue['issue_severity']}] Line {issue['line_number']}: {issue['issue_text']}\n"
                    output += f"  {issue['test_name']}\n\n"

                if not issues:
                    output = "No security issues found"

                return MCPToolResult(
                    success=len(issues) == 0,
                    output=output,
                    metadata={"scanner": "bandit", "issues": issues, "count": len(issues)}
                )

            except json.JSONDecodeError:
                return MCPToolResult(
                    success=False,
                    output="",
                    error="Failed to parse bandit output"
                )

        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                output="",
                error="Bandit not found (install with: pip install bandit)"
            )

    def _validate_path(self, file_path: Path) -> bool:
        """Validate path is within workspace (security measure)."""
        try:
            resolved = file_path.resolve()
            workspace = self.workspace_root.resolve()
            return str(resolved).startswith(str(workspace))
        except:
            return False

    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Detect programming language from file extension."""
        ext = file_path.suffix.lower()

        language_map = {
            ".py": "python",
            ".js": "javascript",
            ".jsx": "javascript",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".go": "go",
            ".rs": "rust",
            ".java": "java"
        }

        return language_map.get(ext)

    def _format_lint_output(self, issues: List[Dict], linter: str) -> str:
        """Format linting issues for output."""
        if not issues:
            return f"No issues found ({linter})"

        output = f"Linting Issues ({linter}):\n\n"

        for issue in issues:
            if linter == "pylint":
                output += f"Line {issue.get('line', '?')}: {issue.get('message', '')}\n"
                output += f"  [{issue.get('type', 'info')}] {issue.get('symbol', '')}\n\n"
            else:
                output += f"Line {issue.get('line', '?')}: {issue.get('message', '')}\n\n"

        return output

    def _format_eslint_output(self, messages: List[Dict]) -> str:
        """Format ESLint messages."""
        if not messages:
            return "No issues found (ESLint)"

        output = "ESLint Issues:\n\n"

        for msg in messages:
            severity = "ERROR" if msg.get("severity") == 2 else "WARNING"
            output += f"[{severity}] Line {msg.get('line')}:{msg.get('column')}: {msg.get('message')}\n"
            if msg.get("ruleId"):
                output += f"  Rule: {msg['ruleId']}\n"
            output += "\n"

        return output

    def _parse_flake8_output(self, output: str) -> List[Dict]:
        """Parse flake8 text output into structured format."""
        issues = []

        for line in output.strip().split('\n'):
            if not line:
                continue

            # Format: filename:line:col: code message
            match = re.match(r'(.+):(\d+):(\d+):\s*(\w+)\s+(.+)', line)
            if match:
                issues.append({
                    "file": match.group(1),
                    "line": int(match.group(2)),
                    "column": int(match.group(3)),
                    "code": match.group(4),
                    "message": match.group(5)
                })

        return issues


def get_code_analyzer_mcp() -> CodeAnalyzerMCP:
    """Get Code Analyzer MCP instance."""
    return CodeAnalyzerMCP()
