#!/usr/bin/env python3
"""
AutoCoder Test Runner
Runs all tests and generates coverage report.

Usage:
    python run_tests.py                 # Run all tests
    python run_tests.py --fast          # Skip slow tests
    python run_tests.py --e2e           # Only end-to-end tests
    python run_tests.py --coverage      # Generate coverage report
"""

import sys
import subprocess
from pathlib import Path


def run_tests(args=None):
    """Run pytest with specified arguments."""
    
    if args is None:
        args = sys.argv[1:]
    
    # Base pytest command
    cmd = ["pytest", "backend/tests/", "-v"]
    
    # Parse arguments
    if "--fast" in args:
        # Skip slow tests
        cmd.extend(["-m", "not slow"])
        print("🏃 Running fast tests only (skipping slow tests)")
    elif "--e2e" in args:
        # Only end-to-end tests
        cmd.append("backend/tests/test_end_to_end.py")
        print("🔄 Running end-to-end tests only")
    elif "--agents" in args:
        # Only agent tests
        cmd.append("backend/tests/test_agents.py")
        print("🤖 Running agent tests only")
    elif "--execution" in args:
        # Only execution engine tests
        cmd.append("backend/tests/test_execution_engine.py")
        print("⚙️ Running execution engine tests only")
    elif "--git" in args:
        # Only git tests
        cmd.append("backend/tests/test_git_automation.py")
        print("📝 Running git automation tests only")
    elif "--research" in args:
        # Only research tests
        cmd.extend([
            "backend/tests/test_research_searcher.py",
            "backend/tests/test_research_scraper.py",
            "backend/tests/test_research_cache.py",
            "backend/tests/test_research_learning.py"
        ])
        print("🔍 Running research module tests only")
    else:
        print("🧪 Running all tests")
    
    # Add coverage if requested
    if "--coverage" in args or "--cov" in args:
        cmd.extend([
            "--cov=backend/app",
            "--cov-report=html",
            "--cov-report=term-missing"
        ])
        print("📊 Generating coverage report")
    
    # Add output options
    if "--verbose" in args or "-vv" in args:
        cmd.append("-vv")
    
    if "--show-output" in args or "-s" in args:
        cmd.append("-s")
    
    # Run tests
    print(f"\n{'='*80}")
    print(f"Running: {' '.join(cmd)}")
    print(f"{'='*80}\n")
    
    result = subprocess.run(cmd)
    
    # Print summary
    print(f"\n{'='*80}")
    if result.returncode == 0:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
    print(f"{'='*80}\n")
    
    # Show coverage report location if generated
    if "--coverage" in args or "--cov" in args:
        coverage_dir = Path("htmlcov")
        if coverage_dir.exists():
            print(f"📊 Coverage report: {coverage_dir.absolute()}/index.html")
            print(f"   Open with: firefox {coverage_dir.absolute()}/index.html\n")
    
    return result.returncode


def main():
    """Main entry point."""
    
    # Check if pytest is installed
    try:
        subprocess.run(["pytest", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ pytest not found. Install with: pip install pytest pytest-asyncio pytest-cov")
        return 1
    
    # Show help if requested
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        print("\nAvailable test suites:")
        print("  --fast          Skip slow tests")
        print("  --e2e           End-to-end tests only")
        print("  --agents        Agent tests only")
        print("  --execution     Execution engine tests only")
        print("  --git           Git automation tests only")
        print("  --research      Research module tests only")
        print("\nOptions:")
        print("  --coverage      Generate coverage report")
        print("  --verbose, -vv  Verbose output")
        print("  --show-output, -s  Show print statements")
        return 0
    
    # Run tests
    return run_tests()


if __name__ == "__main__":
    sys.exit(main())
