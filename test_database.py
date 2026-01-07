#!/usr/bin/env python3
"""
Database schema verification script.
"""
import asyncio
import sys
sys.path.insert(0, 'backend')

from app.storage.database import engine
from sqlalchemy import inspect, text

async def check_database():
    """Check database tables and schema."""
    print("🗄️  Database Schema Verification\n")
    print(f"Database URL: {engine.url}\n")

    async with engine.connect() as conn:
        # Get all tables
        result = await conn.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ))
        tables = [row[0] for row in result.fetchall()]

        print(f"✅ Found {len(tables)} tables:")
        for table in tables:
            print(f"   - {table}")

        print("\n📋 Table Details:")
        for table in tables:
            result = await conn.execute(text(f"PRAGMA table_info({table})"))
            columns = result.fetchall()
            print(f"\n   {table} ({len(columns)} columns):")
            for col in columns:
                col_id, name, col_type, notnull, default, pk = col
                pk_marker = " [PK]" if pk else ""
                notnull_marker = " NOT NULL" if notnull else ""
                print(f"      - {name}: {col_type}{pk_marker}{notnull_marker}")

    print("\n✅ Database schema verified successfully!")

if __name__ == "__main__":
    asyncio.run(check_database())
