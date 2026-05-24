import os
import sys
from dotenv import load_dotenv

print("=" * 50)
print("GEMINI DIAGNOSTIC TEST (new package)")
print("=" * 50)

# Step 1: Check .env loading
load_dotenv(override=True, encoding="utf-8")
key = os.getenv("GEMINI_API_KEY", "").strip()
print(f"\n[1] .env loaded")
print(f"    GEMINI_API_KEY length : {len(key)}")
print(f"    GEMINI_API_KEY prefix : {key[:12]!r}")

if not key or key == "PASTE_NAYA_KEY_YAHAN":
    print("\n    ERROR: Key missing ya placeholder hai!")
    sys.exit(1)

# Step 2: Check new package
print("\n[2] Checking google-genai package...")
try:
    from google import genai
    from google.genai import types
    print(f"    OK — package found")
except ImportError:
    print("    ERROR: Package not installed!")
    print("    Fix: pip install google-genai")
    sys.exit(1)

# Step 3: Try models
print("\n[3] Testing models...")
client = genai.Client(api_key=key)
models_to_try = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash"]

for model_name in models_to_try:
    try:
        response = client.models.generate_content(
            model=model_name,
            contents="Say hello in one word."
        )
        text = (response.text or "").strip()
        print(f"    OK   {model_name} => {text!r}")
    except Exception as e:
        print(f"    FAIL {model_name} => {type(e).__name__}: {e}")

print("\n" + "=" * 50)