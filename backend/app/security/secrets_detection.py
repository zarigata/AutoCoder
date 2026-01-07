"""
Secrets Detection - Prevent accidental exposure of sensitive information.

This module provides:
- Scanning code for potential secrets
- Pattern matching for API keys, tokens, passwords
- Integration with git pre-commit hooks
- Warnings and prevention mechanisms

Author: AutoCoder Development Team
Version: 1.0.0
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Set, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class SecretSeverity(str, Enum):
    """Severity level of detected secret."""
    CRITICAL = "critical"  # Definite secret
    HIGH = "high"          # Likely secret
    MEDIUM = "medium"      # Possible secret
    LOW = "low"            # Unlikely but flagged


@dataclass
class SecretMatch:
    """Detected secret match."""
    file_path: str
    line_number: int
    line_content: str
    pattern_name: str
    severity: SecretSeverity
    match_text: str
    context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "line_content": self.line_content[:100],  # Truncate
            "pattern_name": self.pattern_name,
            "severity": self.severity.value,
            "match_text": self.mask_secret(self.match_text),
            "context": self.context,
        }

    @staticmethod
    def mask_secret(text: str, show_chars: int = 4) -> str:
        """Mask a secret for display."""
        if len(text) <= show_chars:
            return "*" * len(text)
        return "*" * (len(text) - show_chars) + text[-show_chars:]


class SecretsDetector:
    """
    Detector for secrets and sensitive information in code.

    Scans files for patterns that indicate API keys, passwords, tokens, etc.
    """

    # Pattern definitions with severity levels
    PATTERNS = [
        # API Keys
        {
            "name": "Anthropic API Key",
            "pattern": r"sk-ant-[a-zA-Z0-9_-]{95,105}",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "Google API Key",
            "pattern": r"AIza[0-9A-Za-z_-]{35}",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "OpenAI API Key",
            "pattern": r"sk-[a-zA-Z0-9]{48}",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "GitHub Token",
            "pattern": r"(ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36,255}",
            "severity": SecretSeverity.CRITICAL,
        },
        # AWS
        {
            "name": "AWS Access Key",
            "pattern": r"AKIA[0-9A-Z]{16}",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "AWS Secret Key",
            "pattern": r"[A-Za-z0-9/+=]{40}",
            "severity": SecretSeverity.MEDIUM,
        },
        # Generic Patterns
        {
            "name": "Generic API Key",
            "pattern": r"(?i)(api[_-]?key|apikey)['\"]?\s*[:=]\s*['\"]?([a-zA-Z0-9_-]{20,})['\"]?",
            "severity": SecretSeverity.HIGH,
        },
        {
            "name": "Generic Secret",
            "pattern": r"(?i)(secret|password|passwd|pwd)['\"]?\s*[:=]\s*['\"]?([a-zA-Z0-9_!@#$%^&*()-+=]{8,})['\"]?",
            "severity": SecretSeverity.HIGH,
        },
        {
            "name": "Generic Token",
            "pattern": r"(?i)(access[_-]?token|auth[_-]?token)['\"]?\s*[:=]\s*['\"]?([a-zA-Z0-9_-]{20,})['\"]?",
            "severity": SecretSeverity.HIGH,
        },
        # Private Keys
        {
            "name": "RSA Private Key",
            "pattern": r"-----BEGIN RSA PRIVATE KEY-----",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "DSA Private Key",
            "pattern": r"-----BEGIN DSA PRIVATE KEY-----",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "EC Private Key",
            "pattern": r"-----BEGIN EC PRIVATE KEY-----",
            "severity": SecretSeverity.CRITICAL,
        },
        {
            "name": "PGP Private Key",
            "pattern": r"-----BEGIN PGP PRIVATE KEY BLOCK-----",
            "severity": SecretSeverity.CRITICAL,
        },
        # Database URLs with passwords
        {
            "name": "Database URL with Password",
            "pattern": r"(?i)(postgres|mysql|mongodb)://[^:]+:([^@]{8,})@",
            "severity": SecretSeverity.HIGH,
        },
        # JWT Tokens
        {
            "name": "JWT Token",
            "pattern": r"eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*",
            "severity": SecretSeverity.MEDIUM,
        },
    ]

    # File extensions to scan
    SCANNABLE_EXTENSIONS = {
        ".py", ".js", ".ts", ".jsx", ".tsx",
        ".java", ".go", ".rs", ".rb", ".php",
        ".c", ".cpp", ".h", ".hpp",
        ".sh", ".bash", ".zsh",
        ".yaml", ".yml", ".json", ".toml",
        ".env", ".env.local", ".env.production",
        ".txt", ".md",
    }

    # Files that should always be checked
    IMPORTANT_FILES = {
        ".env",
        ".env.local",
        ".env.production",
        ".env.development",
        "credentials.json",
        "secrets.json",
        "config.json",
    }

    # Patterns to ignore (likely false positives)
    FALSE_POSITIVE_PATTERNS = [
        r"example",
        r"sample",
        r"test",
        r"dummy",
        r"fake",
        r"placeholder",
        r"your[_-]?api[_-]?key",
        r"your[_-]?token",
        r"xxx",
        r"<[^>]+>",  # HTML/XML tags
    ]

    def __init__(self, ignore_false_positives: bool = True):
        """
        Initialize secrets detector.

        Args:
            ignore_false_positives: Filter out likely false positives
        """
        self.ignore_false_positives = ignore_false_positives
        self._compiled_patterns = [
            {
                **pattern,
                "regex": re.compile(pattern["pattern"])
            }
            for pattern in self.PATTERNS
        ]

    def is_false_positive(self, text: str) -> bool:
        """
        Check if text is likely a false positive.

        Args:
            text: Text to check

        Returns:
            True if likely false positive
        """
        if not self.ignore_false_positives:
            return False

        text_lower = text.lower()

        for pattern in self.FALSE_POSITIVE_PATTERNS:
            if re.search(pattern, text_lower):
                return True

        return False

    def scan_text(
        self,
        text: str,
        file_path: str = "<text>"
    ) -> List[SecretMatch]:
        """
        Scan text for potential secrets.

        Args:
            text: Text content to scan
            file_path: File path for reporting

        Returns:
            List of detected secret matches
        """
        matches = []

        lines = text.split("\n")

        for line_num, line in enumerate(lines, start=1):
            # Skip empty lines and comments
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("//"):
                continue

            # Check each pattern
            for pattern_def in self._compiled_patterns:
                for match in pattern_def["regex"].finditer(line):
                    match_text = match.group(0)

                    # Check for false positive
                    if self.is_false_positive(match_text) or self.is_false_positive(line):
                        continue

                    matches.append(SecretMatch(
                        file_path=file_path,
                        line_number=line_num,
                        line_content=line,
                        pattern_name=pattern_def["name"],
                        severity=pattern_def["severity"],
                        match_text=match_text,
                    ))

        return matches

    def scan_file(self, file_path: Path) -> List[SecretMatch]:
        """
        Scan a file for secrets.

        Args:
            file_path: Path to file

        Returns:
            List of detected secret matches
        """
        if not file_path.is_file():
            return []

        # Check if file should be scanned
        if file_path.suffix not in self.SCANNABLE_EXTENSIONS and file_path.name not in self.IMPORTANT_FILES:
            return []

        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            return self.scan_text(text, str(file_path))
        except Exception as e:
            print(f"⚠️  Warning: Could not scan {file_path}: {e}")
            return []

    def scan_directory(
        self,
        directory: Path,
        recursive: bool = True,
        exclude_patterns: Optional[List[str]] = None
    ) -> List[SecretMatch]:
        """
        Scan directory for secrets.

        Args:
            directory: Directory to scan
            recursive: Scan subdirectories
            exclude_patterns: Patterns to exclude (glob patterns)

        Returns:
            List of all detected secret matches
        """
        exclude_patterns = exclude_patterns or [
            "**/node_modules/**",
            "**/.git/**",
            "**/__pycache__/**",
            "**/venv/**",
            "**/env/**",
            "**/.venv/**",
            "**/build/**",
            "**/dist/**",
            "**/*.pyc",
            "**/*.min.js",
            "**/*.map",
        ]

        all_matches = []

        if recursive:
            files = directory.rglob("*")
        else:
            files = directory.glob("*")

        for file_path in files:
            # Skip if matches exclude pattern
            if any(file_path.match(pattern) for pattern in exclude_patterns):
                continue

            matches = self.scan_file(file_path)
            all_matches.extend(matches)

        return all_matches

    def generate_report(self, matches: List[SecretMatch]) -> Dict[str, Any]:
        """
        Generate report from detected matches.

        Args:
            matches: List of secret matches

        Returns:
            Report dictionary
        """
        # Group by severity
        by_severity = {
            SecretSeverity.CRITICAL: [],
            SecretSeverity.HIGH: [],
            SecretSeverity.MEDIUM: [],
            SecretSeverity.LOW: [],
        }

        for match in matches:
            by_severity[match.severity].append(match)

        # Group by file
        by_file: Dict[str, List[SecretMatch]] = {}
        for match in matches:
            if match.file_path not in by_file:
                by_file[match.file_path] = []
            by_file[match.file_path].append(match)

        return {
            "total_matches": len(matches),
            "files_affected": len(by_file),
            "by_severity": {
                severity.value: [m.to_dict() for m in matches_list]
                for severity, matches_list in by_severity.items()
            },
            "by_file": {
                file_path: [m.to_dict() for m in matches_list]
                for file_path, matches_list in by_file.items()
            },
            "critical_count": len(by_severity[SecretSeverity.CRITICAL]),
            "high_count": len(by_severity[SecretSeverity.HIGH]),
            "medium_count": len(by_severity[SecretSeverity.MEDIUM]),
            "low_count": len(by_severity[SecretSeverity.LOW]),
            "has_critical": len(by_severity[SecretSeverity.CRITICAL]) > 0,
        }

    def should_block_commit(self, matches: List[SecretMatch]) -> bool:
        """
        Determine if commit should be blocked based on matches.

        Args:
            matches: List of secret matches

        Returns:
            True if commit should be blocked
        """
        # Block if any critical or high severity secrets found
        for match in matches:
            if match.severity in [SecretSeverity.CRITICAL, SecretSeverity.HIGH]:
                return True

        return False


def create_secrets_detector(ignore_false_positives: bool = True) -> SecretsDetector:
    """
    Factory function to create SecretsDetector.

    Args:
        ignore_false_positives: Filter false positives

    Returns:
        SecretsDetector instance
    """
    return SecretsDetector(ignore_false_positives)


# Global instance
_secrets_detector: Optional[SecretsDetector] = None


def get_secrets_detector() -> SecretsDetector:
    """
    Get or create global secrets detector.

    Returns:
        SecretsDetector instance
    """
    global _secrets_detector

    if _secrets_detector is None:
        _secrets_detector = SecretsDetector()

    return _secrets_detector
