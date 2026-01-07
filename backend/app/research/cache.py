"""
Solution Cache - Persistent cache for research solutions and learning.

This module provides intelligent caching for research results, error solutions,
and learning data to avoid redundant web searches and LLM calls.

Features:
- TTL-based expiration
- Similarity matching for reuse
- Persistent storage
- LRU eviction
- Statistics tracking
- Error-to-solution mapping

Author: AutoCoder Development Team
Version: 1.0.0
"""

import json
import hashlib
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import re


class CacheEntryType(str, Enum):
    """Types of cache entries."""
    SOLUTION = "solution"
    LEARNING = "learning"
    SEARCH_RESULT = "search_result"
    DOCUMENTATION = "documentation"


@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    key: str
    entry_type: CacheEntryType
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    accessed_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    ttl_hours: int = 24

    def is_expired(self) -> bool:
        """Check if entry is expired."""
        age = datetime.now() - self.created_at
        return age > timedelta(hours=self.ttl_hours)

    def touch(self):
        """Update access time and count."""
        self.accessed_at = datetime.now()
        self.access_count += 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "key": self.key,
            "entry_type": self.entry_type.value,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "accessed_at": self.accessed_at.isoformat(),
            "access_count": self.access_count,
            "ttl_hours": self.ttl_hours,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CacheEntry":
        """Create from dictionary."""
        return cls(
            key=data["key"],
            entry_type=CacheEntryType(data["entry_type"]),
            content=data["content"],
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            accessed_at=datetime.fromisoformat(data["accessed_at"]),
            access_count=data.get("access_count", 0),
            ttl_hours=data.get("ttl_hours", 24),
        )


class SolutionCache:
    """
    Persistent cache for research solutions with TTL and similarity matching.

    Stores and retrieves solutions, learning data, and research results
    with automatic expiration and intelligent lookup.
    """

    def __init__(
        self,
        db_path: Optional[Path] = None,
        default_ttl_hours: int = 24,
        max_entries: int = 10000,
    ):
        """
        Initialize solution cache.

        Args:
            db_path: Path to SQLite database file
            default_ttl_hours: Default TTL in hours
            max_entries: Maximum number of entries before LRU eviction
        """
        self.db_path = db_path or Path.home() / ".autocoder" / "solution_cache.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.default_ttl_hours = default_ttl_hours
        self.max_entries = max_entries

        self._init_database()

    def _init_database(self):
        """Initialize SQLite database schema."""
        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cache_entries (
                key TEXT PRIMARY KEY,
                entry_type TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT NOT NULL,
                accessed_at TEXT NOT NULL,
                access_count INTEGER DEFAULT 0,
                ttl_hours INTEGER DEFAULT 24
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_entry_type
            ON cache_entries(entry_type)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_accessed_at
            ON cache_entries(accessed_at)
        """)

        conn.commit()
        conn.close()

    def _generate_key(self, query: str) -> str:
        """
        Generate cache key from query.

        Args:
            query: Query string

        Returns:
            Cache key
        """
        # Normalize query
        normalized = query.lower().strip()
        normalized = re.sub(r'\s+', ' ', normalized)

        # Hash to create key
        return hashlib.sha256(normalized.encode()).hexdigest()

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        return sqlite3.connect(str(self.db_path))

    def set(
        self,
        query: str,
        content: str,
        entry_type: CacheEntryType = CacheEntryType.SOLUTION,
        metadata: Optional[Dict[str, Any]] = None,
        ttl_hours: Optional[int] = None,
    ):
        """
        Store entry in cache.

        Args:
            query: Query string (used to generate key)
            content: Content to cache
            entry_type: Type of entry
            metadata: Optional metadata
            ttl_hours: TTL in hours (None = default)
        """
        key = self._generate_key(query)
        ttl = ttl_hours or self.default_ttl_hours

        entry = CacheEntry(
            key=key,
            entry_type=entry_type,
            content=content,
            metadata=metadata or {},
            ttl_hours=ttl,
        )

        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO cache_entries
            (key, entry_type, content, metadata, created_at, accessed_at, access_count, ttl_hours)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            entry.key,
            entry.entry_type.value,
            entry.content,
            json.dumps(entry.metadata),
            entry.created_at.isoformat(),
            entry.accessed_at.isoformat(),
            entry.access_count,
            entry.ttl_hours,
        ))

        conn.commit()
        conn.close()

        # Check if we need to evict old entries
        self._evict_if_needed()

    def get(self, query: str) -> Optional[CacheEntry]:
        """
        Get entry from cache.

        Args:
            query: Query string

        Returns:
            CacheEntry or None if not found/expired
        """
        key = self._generate_key(query)

        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT key, entry_type, content, metadata, created_at, accessed_at, access_count, ttl_hours
            FROM cache_entries
            WHERE key = ?
        """, (key,))

        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        entry = CacheEntry(
            key=row[0],
            entry_type=CacheEntryType(row[1]),
            content=row[2],
            metadata=json.loads(row[3]) if row[3] else {},
            created_at=datetime.fromisoformat(row[4]),
            accessed_at=datetime.fromisoformat(row[5]),
            access_count=row[6],
            ttl_hours=row[7],
        )

        # Check if expired
        if entry.is_expired():
            # Delete expired entry
            cursor.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
            conn.commit()
            conn.close()
            return None

        # Update access time and count
        entry.touch()

        cursor.execute("""
            UPDATE cache_entries
            SET accessed_at = ?, access_count = ?
            WHERE key = ?
        """, (entry.accessed_at.isoformat(), entry.access_count, key))

        conn.commit()
        conn.close()

        return entry

    def find_similar(
        self,
        query: str,
        threshold: float = 0.7,
        max_results: int = 5,
    ) -> List[Tuple[CacheEntry, float]]:
        """
        Find similar entries using fuzzy matching.

        Args:
            query: Query string
            threshold: Similarity threshold (0.0 to 1.0)
            max_results: Maximum results to return

        Returns:
            List of (entry, similarity_score) tuples
        """
        # Get all non-expired entries
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT key, entry_type, content, metadata, created_at, accessed_at, access_count, ttl_hours
            FROM cache_entries
        """)

        rows = cursor.fetchall()
        conn.close()

        results = []
        query_lower = query.lower()
        query_tokens = set(query_lower.split())

        for row in rows:
            entry = CacheEntry(
                key=row[0],
                entry_type=CacheEntryType(row[1]),
                content=row[2],
                metadata=json.loads(row[3]) if row[3] else {},
                created_at=datetime.fromisoformat(row[4]),
                accessed_at=datetime.fromisoformat(row[5]),
                access_count=row[6],
                ttl_hours=row[7],
            )

            # Skip expired
            if entry.is_expired():
                continue

            # Calculate similarity (simple Jaccard similarity on tokens)
            content_tokens = set(entry.content.lower().split())
            intersection = query_tokens & content_tokens
            union = query_tokens | content_tokens

            if not union:
                continue

            similarity = len(intersection) / len(union)

            if similarity >= threshold:
                results.append((entry, similarity))

        # Sort by similarity (descending)
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:max_results]

    def delete(self, query: str):
        """
        Delete entry from cache.

        Args:
            query: Query string
        """
        key = self._generate_key(query)

        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM cache_entries WHERE key = ?", (key,))

        conn.commit()
        conn.close()

    def clear(self, entry_type: Optional[CacheEntryType] = None):
        """
        Clear cache entries.

        Args:
            entry_type: Optional type filter (None = clear all)
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        if entry_type:
            cursor.execute("DELETE FROM cache_entries WHERE entry_type = ?", (entry_type.value,))
        else:
            cursor.execute("DELETE FROM cache_entries")

        conn.commit()
        conn.close()

    def clear_expired(self):
        """Remove all expired entries."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT key, created_at, ttl_hours
            FROM cache_entries
        """)

        rows = cursor.fetchall()
        expired_keys = []

        for row in rows:
            created_at = datetime.fromisoformat(row[1])
            ttl_hours = row[2]
            age = datetime.now() - created_at

            if age > timedelta(hours=ttl_hours):
                expired_keys.append(row[0])

        if expired_keys:
            cursor.executemany("DELETE FROM cache_entries WHERE key = ?", [(k,) for k in expired_keys])

        conn.commit()
        conn.close()

        return len(expired_keys)

    def _evict_if_needed(self):
        """Evict least recently used entries if over max_entries."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM cache_entries")
        count = cursor.fetchone()[0]

        if count > self.max_entries:
            # Evict oldest accessed entries
            to_remove = count - self.max_entries

            cursor.execute("""
                DELETE FROM cache_entries
                WHERE key IN (
                    SELECT key FROM cache_entries
                    ORDER BY accessed_at ASC
                    LIMIT ?
                )
            """, (to_remove,))

        conn.commit()
        conn.close()

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Statistics dictionary
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Total entries
        cursor.execute("SELECT COUNT(*) FROM cache_entries")
        total_entries = cursor.fetchone()[0]

        # Entries by type
        cursor.execute("""
            SELECT entry_type, COUNT(*)
            FROM cache_entries
            GROUP BY entry_type
        """)
        by_type = {row[0]: row[1] for row in cursor.fetchall()}

        # Total accesses
        cursor.execute("SELECT SUM(access_count) FROM cache_entries")
        total_accesses = cursor.fetchone()[0] or 0

        # Most accessed
        cursor.execute("""
            SELECT content, access_count
            FROM cache_entries
            ORDER BY access_count DESC
            LIMIT 5
        """)
        most_accessed = [
            {"content": row[0][:100], "count": row[1]}
            for row in cursor.fetchall()
        ]

        conn.close()

        return {
            "total_entries": total_entries,
            "by_type": by_type,
            "total_accesses": total_accesses,
            "most_accessed": most_accessed,
            "max_entries": self.max_entries,
            "db_path": str(self.db_path),
        }


def create_solution_cache(
    db_path: Optional[Path] = None,
    default_ttl_hours: int = 24,
) -> SolutionCache:
    """
    Factory function to create SolutionCache instance.

    Args:
        db_path: Database path
        default_ttl_hours: Default TTL

    Returns:
        SolutionCache instance
    """
    return SolutionCache(
        db_path=db_path,
        default_ttl_hours=default_ttl_hours,
    )
