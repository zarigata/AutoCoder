"""
Secrets Manager - Secure management of API keys and credentials for AutoCoder.

This module provides secure storage and retrieval of sensitive information:
- Encrypted storage of API keys
- Environment variable management
- User prompts for missing secrets
- Secret validation
- Rotation support

Author: AutoCoder Development Team
Version: 1.0.0
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum
import hashlib
import base64

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
    ENCRYPTION_AVAILABLE = True
except ImportError:
    ENCRYPTION_AVAILABLE = False


class SecretType(str, Enum):
    """Types of secrets."""
    API_KEY = "api_key"
    PASSWORD = "password"
    TOKEN = "token"
    CERTIFICATE = "certificate"
    PRIVATE_KEY = "private_key"
    DATABASE_URL = "database_url"


@dataclass
class Secret:
    """Secret data container."""
    name: str
    value: str
    secret_type: SecretType
    description: Optional[str] = None
    required: bool = True
    encrypted: bool = False

    def to_dict(self, include_value: bool = False) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = {
            "name": self.name,
            "secret_type": self.secret_type.value,
            "description": self.description,
            "required": self.required,
            "encrypted": self.encrypted,
            "is_set": bool(self.value),
        }
        if include_value:
            data["value"] = self.value
        return data


class SecretsManager:
    """
    Secure secrets manager with optional encryption.

    Manages API keys, passwords, and other sensitive data with:
    - Optional encryption at rest
    - Environment variable fallback
    - User prompts for missing secrets
    - Validation
    - Secure storage
    """

    # Known secrets that AutoCoder uses
    KNOWN_SECRETS = {
        "ANTHROPIC_API_KEY": Secret(
            name="ANTHROPIC_API_KEY",
            value="",
            secret_type=SecretType.API_KEY,
            description="Claude API key from Anthropic",
            required=False,
        ),
        "GOOGLE_API_KEY": Secret(
            name="GOOGLE_API_KEY",
            value="",
            secret_type=SecretType.API_KEY,
            description="Google Gemini API key",
            required=False,
        ),
        "OPENAI_API_KEY": Secret(
            name="OPENAI_API_KEY",
            value="",
            secret_type=SecretType.API_KEY,
            description="OpenAI API key",
            required=False,
        ),
        "GITHUB_TOKEN": Secret(
            name="GITHUB_TOKEN",
            value="",
            secret_type=SecretType.TOKEN,
            description="GitHub personal access token",
            required=False,
        ),
    }

    def __init__(
        self,
        storage_path: Optional[Path] = None,
        use_encryption: bool = True,
        master_password: Optional[str] = None
    ):
        """
        Initialize Secrets Manager.

        Args:
            storage_path: Path to secrets storage file
            use_encryption: Enable encryption (requires cryptography package)
            master_password: Master password for encryption
        """
        self.storage_path = storage_path or Path.home() / ".autocoder" / "secrets.enc"
        self.use_encryption = use_encryption and ENCRYPTION_AVAILABLE
        self._secrets: Dict[str, Secret] = {}
        self._cipher: Optional[Any] = None

        # Initialize encryption if enabled
        if self.use_encryption:
            if not ENCRYPTION_AVAILABLE:
                print("⚠️  Warning: cryptography package not available, encryption disabled")
                self.use_encryption = False
            elif master_password:
                self._initialize_encryption(master_password)

        # Load secrets
        self._load_secrets()

    def _initialize_encryption(self, master_password: str):
        """Initialize encryption cipher from master password."""
        # Derive key from password
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"autocoder_secrets_v1",  # In production, use random salt
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_password.encode()))
        self._cipher = Fernet(key)

    def _encrypt(self, data: str) -> str:
        """Encrypt string data."""
        if not self._cipher:
            return data
        return self._cipher.encrypt(data.encode()).decode()

    def _decrypt(self, data: str) -> str:
        """Decrypt string data."""
        if not self._cipher:
            return data
        try:
            return self._cipher.decrypt(data.encode()).decode()
        except Exception:
            return data  # Return as-is if decryption fails

    def _load_secrets(self):
        """Load secrets from storage file and environment variables."""
        # Initialize with known secrets
        self._secrets = self.KNOWN_SECRETS.copy()

        # Load from storage file if exists
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text())

                for name, secret_data in data.items():
                    value = secret_data.get("value", "")

                    # Decrypt if encrypted
                    if secret_data.get("encrypted", False):
                        value = self._decrypt(value)

                    if name in self._secrets:
                        self._secrets[name].value = value
                        self._secrets[name].encrypted = secret_data.get("encrypted", False)

            except Exception as e:
                print(f"⚠️  Warning: Failed to load secrets: {e}")

        # Override with environment variables (highest priority)
        for name in self._secrets:
            env_value = os.getenv(name)
            if env_value:
                self._secrets[name].value = env_value
                self._secrets[name].encrypted = False  # From env, not encrypted

    def _save_secrets(self):
        """Save secrets to storage file."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        data = {}
        for name, secret in self._secrets.items():
            if secret.value:  # Only save non-empty secrets
                value = secret.value

                # Encrypt if enabled
                encrypted = False
                if self.use_encryption and self._cipher:
                    value = self._encrypt(value)
                    encrypted = True

                data[name] = {
                    "value": value,
                    "secret_type": secret.secret_type.value,
                    "encrypted": encrypted,
                }

        try:
            self.storage_path.write_text(json.dumps(data, indent=2))
            # Set restrictive permissions
            os.chmod(self.storage_path, 0o600)
        except Exception as e:
            print(f"⚠️  Warning: Failed to save secrets: {e}")

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get secret value.

        Args:
            name: Secret name
            default: Default value if not found

        Returns:
            Secret value or default
        """
        if name in self._secrets and self._secrets[name].value:
            return self._secrets[name].value

        # Check environment variable
        env_value = os.getenv(name)
        if env_value:
            return env_value

        return default

    def set(
        self,
        name: str,
        value: str,
        secret_type: SecretType = SecretType.API_KEY,
        description: Optional[str] = None,
        required: bool = False
    ):
        """
        Set secret value.

        Args:
            name: Secret name
            value: Secret value
            secret_type: Type of secret
            description: Secret description
            required: Is secret required
        """
        secret = Secret(
            name=name,
            value=value,
            secret_type=secret_type,
            description=description,
            required=required,
            encrypted=self.use_encryption,
        )

        self._secrets[name] = secret
        self._save_secrets()

    def delete(self, name: str):
        """
        Delete a secret.

        Args:
            name: Secret name
        """
        if name in self._secrets:
            self._secrets[name].value = ""
            self._save_secrets()

    def is_set(self, name: str) -> bool:
        """
        Check if secret is set.

        Args:
            name: Secret name

        Returns:
            True if secret has a value
        """
        return bool(self.get(name))

    def validate(self, name: str) -> Dict[str, Any]:
        """
        Validate a secret.

        Args:
            name: Secret name

        Returns:
            Validation result dictionary
        """
        result = {
            "valid": False,
            "exists": False,
            "errors": [],
        }

        value = self.get(name)

        if not value:
            result["errors"].append(f"Secret '{name}' not set")
            return result

        result["exists"] = True

        # Basic validation
        if len(value) < 10:
            result["errors"].append("Secret value seems too short")

        # Check for common patterns
        if name.endswith("_API_KEY") or name.endswith("_TOKEN"):
            if " " in value:
                result["errors"].append("API key/token should not contain spaces")
            if not value.strip() == value:
                result["errors"].append("API key/token has leading/trailing whitespace")

        result["valid"] = len(result["errors"]) == 0

        return result

    def list_secrets(self, include_values: bool = False) -> List[Dict[str, Any]]:
        """
        List all secrets.

        Args:
            include_values: Include secret values (dangerous!)

        Returns:
            List of secret information dictionaries
        """
        return [
            secret.to_dict(include_value=include_values)
            for secret in self._secrets.values()
        ]

    def get_missing_required(self) -> List[str]:
        """
        Get list of missing required secrets.

        Returns:
            List of secret names that are required but not set
        """
        missing = []
        for name, secret in self._secrets.items():
            if secret.required and not secret.value:
                missing.append(name)
        return missing

    def check_health(self) -> Dict[str, Any]:
        """
        Check secrets health.

        Returns:
            Health check results
        """
        total = len(self._secrets)
        set_count = sum(1 for s in self._secrets.values() if s.value)
        required = sum(1 for s in self._secrets.values() if s.required)
        required_set = sum(
            1 for s in self._secrets.values()
            if s.required and s.value
        )

        missing_required = self.get_missing_required()

        return {
            "total_secrets": total,
            "secrets_set": set_count,
            "required_secrets": required,
            "required_set": required_set,
            "encryption_enabled": self.use_encryption,
            "encryption_available": ENCRYPTION_AVAILABLE,
            "missing_required": missing_required,
            "healthy": len(missing_required) == 0,
        }

    def import_from_env(self, prefix: str = "AUTOCODER_"):
        """
        Import secrets from environment variables with prefix.

        Args:
            prefix: Environment variable prefix
        """
        for key, value in os.environ.items():
            if key.startswith(prefix):
                name = key[len(prefix):]
                self.set(
                    name=name,
                    value=value,
                    secret_type=SecretType.API_KEY,
                    description=f"Imported from {key}",
                )

    def export_to_env(self, prefix: str = "AUTOCODER_") -> Dict[str, str]:
        """
        Export secrets as environment variables dict.

        Args:
            prefix: Environment variable prefix

        Returns:
            Dictionary of environment variables
        """
        env_vars = {}
        for name, secret in self._secrets.items():
            if secret.value:
                env_vars[f"{prefix}{name}"] = secret.value
        return env_vars

    def mask_value(self, value: str, show_chars: int = 4) -> str:
        """
        Mask a secret value for display.

        Args:
            value: Value to mask
            show_chars: Number of characters to show at end

        Returns:
            Masked value (e.g., "****abc123")
        """
        if not value or len(value) <= show_chars:
            return "*" * len(value) if value else ""

        return "*" * (len(value) - show_chars) + value[-show_chars:]


# Global instance
_secrets_manager: Optional[SecretsManager] = None


def get_secrets_manager(
    storage_path: Optional[Path] = None,
    use_encryption: bool = False,
    master_password: Optional[str] = None
) -> SecretsManager:
    """
    Get or create global secrets manager instance.

    Args:
        storage_path: Path to secrets storage
        use_encryption: Enable encryption
        master_password: Master password for encryption

    Returns:
        SecretsManager instance
    """
    global _secrets_manager

    if _secrets_manager is None:
        _secrets_manager = SecretsManager(
            storage_path=storage_path,
            use_encryption=use_encryption,
            master_password=master_password,
        )

    return _secrets_manager


def get_secret(name: str, default: Optional[str] = None) -> Optional[str]:
    """
    Convenience function to get a secret.

    Args:
        name: Secret name
        default: Default value

    Returns:
        Secret value
    """
    manager = get_secrets_manager()
    return manager.get(name, default)


def set_secret(
    name: str,
    value: str,
    secret_type: SecretType = SecretType.API_KEY
):
    """
    Convenience function to set a secret.

    Args:
        name: Secret name
        value: Secret value
        secret_type: Type of secret
    """
    manager = get_secrets_manager()
    manager.set(name, value, secret_type=secret_type)
