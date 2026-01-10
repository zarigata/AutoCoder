
print("DEBUG: test_crash.py started")
import sys
import os

# Add current directory to path
sys.path.insert(0, os.getcwd())

print(f"DEBUG: sys.path: {sys.path}")

try:
    print("DEBUG: Attempting import app.main...")
    from app import main
    print("DEBUG: Import successful!")
except Exception as e:
    print(f"CRASH DETECTED: {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()
except BaseException as e:
    print(f"CRITICAL SYSTEM CRASH: {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()
