"""
Unit tests for Solution Cache module.

Tests caching functionality including:
- TTL-based expiration
- Similarity matching
- LRU eviction
- Statistics tracking
- Persistent storage
"""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
import time

from app.research.cache import (
    SolutionCache,
    CacheEntry,
    CacheEntryType,
)


@pytest.fixture
def temp_db():
    """Create temporary database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def cache(temp_db):
    """Create SolutionCache instance."""
    return SolutionCache(db_path=temp_db, default_ttl_hours=24)


class TestCacheEntry:
    """Test CacheEntry class."""

    def test_initialization(self):
        """Test cache entry initialization."""
        entry = CacheEntry(
            key="test_key",
            entry_type=CacheEntryType.SOLUTION,
            content="test content",
        )

        assert entry.key == "test_key"
        assert entry.entry_type == CacheEntryType.SOLUTION
        assert entry.content == "test content"
        assert entry.access_count == 0

    def test_is_expired_false(self):
        """Test non-expired entry."""
        entry = CacheEntry(
            key="test",
            entry_type=CacheEntryType.SOLUTION,
            content="test",
            ttl_hours=24,
        )

        assert not entry.is_expired()

    def test_is_expired_true(self):
        """Test expired entry."""
        entry = CacheEntry(
            key="test",
            entry_type=CacheEntryType.SOLUTION,
            content="test",
            ttl_hours=0,  # Expires immediately
            created_at=datetime.now() - timedelta(hours=1),
        )

        assert entry.is_expired()

    def test_touch(self):
        """Test touch updates access time and count."""
        entry = CacheEntry(
            key="test",
            entry_type=CacheEntryType.SOLUTION,
            content="test",
        )

        original_accessed = entry.accessed_at
        original_count = entry.access_count

        time.sleep(0.01)  # Small delay
        entry.touch()

        assert entry.accessed_at > original_accessed
        assert entry.access_count == original_count + 1

    def test_to_dict(self):
        """Test conversion to dictionary."""
        entry = CacheEntry(
            key="test_key",
            entry_type=CacheEntryType.SOLUTION,
            content="test content",
            metadata={"source": "test"},
        )

        data = entry.to_dict()

        assert data["key"] == "test_key"
        assert data["entry_type"] == "solution"
        assert data["content"] == "test content"
        assert data["metadata"]["source"] == "test"
        assert "created_at" in data
        assert "accessed_at" in data

    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            "key": "test_key",
            "entry_type": "solution",
            "content": "test content",
            "metadata": {"source": "test"},
            "created_at": datetime.now().isoformat(),
            "accessed_at": datetime.now().isoformat(),
            "access_count": 5,
            "ttl_hours": 48,
        }

        entry = CacheEntry.from_dict(data)

        assert entry.key == "test_key"
        assert entry.entry_type == CacheEntryType.SOLUTION
        assert entry.content == "test content"
        assert entry.metadata["source"] == "test"
        assert entry.access_count == 5
        assert entry.ttl_hours == 48


class TestSolutionCache:
    """Test SolutionCache class."""

    def test_initialization(self, temp_db):
        """Test cache initialization."""
        cache = SolutionCache(db_path=temp_db)

        assert cache.db_path == temp_db
        assert cache.default_ttl_hours == 24
        assert temp_db.exists()

    def test_generate_key_consistent(self, cache):
        """Test key generation is consistent."""
        key1 = cache._generate_key("test query")
        key2 = cache._generate_key("test query")
        key3 = cache._generate_key("test  query")  # Extra space

        assert key1 == key2
        assert key1 == key3  # Normalized

    def test_generate_key_different(self, cache):
        """Test different queries produce different keys."""
        key1 = cache._generate_key("test query")
        key2 = cache._generate_key("different query")

        assert key1 != key2

    def test_set_and_get(self, cache):
        """Test storing and retrieving entry."""
        cache.set(
            query="python error",
            content="solution to python error",
            entry_type=CacheEntryType.SOLUTION,
            metadata={"source": "stackoverflow"},
        )

        entry = cache.get("python error")

        assert entry is not None
        assert entry.content == "solution to python error"
        assert entry.entry_type == CacheEntryType.SOLUTION
        assert entry.metadata["source"] == "stackoverflow"

    def test_get_nonexistent(self, cache):
        """Test getting non-existent entry returns None."""
        entry = cache.get("nonexistent query")
        assert entry is None

    def test_get_updates_access_count(self, cache):
        """Test getting entry updates access count."""
        cache.set("test query", "test content")

        entry1 = cache.get("test query")
        assert entry1.access_count == 1

        entry2 = cache.get("test query")
        assert entry2.access_count == 2

    def test_get_expired_returns_none(self, cache):
        """Test getting expired entry returns None."""
        cache.set(
            query="test query",
            content="test content",
            ttl_hours=0,  # Expires immediately
        )

        # Wait a tiny bit to ensure expiration
        time.sleep(0.01)

        entry = cache.get("test query")
        assert entry is None

    def test_delete(self, cache):
        """Test deleting entry."""
        cache.set("test query", "test content")

        entry = cache.get("test query")
        assert entry is not None

        cache.delete("test query")

        entry = cache.get("test query")
        assert entry is None

    def test_clear_all(self, cache):
        """Test clearing all entries."""
        cache.set("query1", "content1")
        cache.set("query2", "content2")

        cache.clear()

        assert cache.get("query1") is None
        assert cache.get("query2") is None

    def test_clear_by_type(self, cache):
        """Test clearing entries by type."""
        cache.set("query1", "content1", entry_type=CacheEntryType.SOLUTION)
        cache.set("query2", "content2", entry_type=CacheEntryType.LEARNING)

        cache.clear(entry_type=CacheEntryType.SOLUTION)

        assert cache.get("query1") is None
        assert cache.get("query2") is not None

    def test_clear_expired(self, cache):
        """Test clearing expired entries."""
        # Add non-expired entry
        cache.set("current", "content", ttl_hours=24)

        # Add expired entry
        cache.set("old", "content", ttl_hours=0)

        # Wait to ensure expiration
        time.sleep(0.01)

        removed = cache.clear_expired()

        assert removed == 1
        assert cache.get("current") is not None
        assert cache.get("old") is None

    def test_find_similar(self, cache):
        """Test similarity search."""
        cache.set("python error handling", "solution 1")
        cache.set("python exception handling", "solution 2")
        cache.set("javascript error", "solution 3")

        results = cache.find_similar("python error", threshold=0.3)

        assert len(results) > 0
        # Should find entries with similar terms
        assert any("python" in entry.content for entry, _ in results)

    def test_find_similar_threshold(self, cache):
        """Test similarity threshold filtering."""
        cache.set("python error handling", "solution 1")
        cache.set("completely different topic", "solution 2")

        # High threshold should filter out dissimilar entries
        results = cache.find_similar("python error", threshold=0.8)

        # Should only find very similar entries
        assert all(score >= 0.8 for _, score in results)

    def test_get_statistics(self, cache):
        """Test statistics retrieval."""
        cache.set("query1", "content1", entry_type=CacheEntryType.SOLUTION)
        cache.set("query2", "content2", entry_type=CacheEntryType.LEARNING)

        # Access entries
        cache.get("query1")
        cache.get("query1")
        cache.get("query2")

        stats = cache.get_statistics()

        assert stats["total_entries"] == 2
        assert stats["by_type"]["solution"] == 1
        assert stats["by_type"]["learning"] == 1
        assert stats["total_accesses"] == 3
        assert len(stats["most_accessed"]) > 0

    def test_lru_eviction(self, temp_db):
        """Test LRU eviction when over max_entries."""
        cache = SolutionCache(db_path=temp_db, max_entries=3)

        # Add 4 entries (over limit)
        cache.set("query1", "content1")
        time.sleep(0.01)
        cache.set("query2", "content2")
        time.sleep(0.01)
        cache.set("query3", "content3")
        time.sleep(0.01)
        cache.set("query4", "content4")

        # Check count
        stats = cache.get_statistics()
        assert stats["total_entries"] == 3

        # Oldest entry should be evicted
        assert cache.get("query1") is None
        assert cache.get("query4") is not None

    def test_persistence(self, temp_db):
        """Test data persists across cache instances."""
        cache1 = SolutionCache(db_path=temp_db)
        cache1.set("test query", "test content")

        # Create new cache instance with same DB
        cache2 = SolutionCache(db_path=temp_db)
        entry = cache2.get("test query")

        assert entry is not None
        assert entry.content == "test content"

    def test_case_insensitive_key_generation(self, cache):
        """Test key generation is case insensitive."""
        cache.set("Python Error", "solution")

        entry1 = cache.get("python error")
        entry2 = cache.get("PYTHON ERROR")

        assert entry1 is not None
        assert entry2 is not None
        assert entry1.content == entry2.content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
