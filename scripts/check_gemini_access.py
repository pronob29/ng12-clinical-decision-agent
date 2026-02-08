#!/usr/bin/env python3
"""
Quick test to check if Gemini model access is available.
Run this periodically until it succeeds.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import vertexai
from vertexai.generative_models import GenerativeModel
from app.config import get_settings

def test_gemini_access():
    """Test if Gemini models are accessible."""
    settings = get_settings()

    print("=" * 70)
    print("  Gemini Model Access Test")
    print("=" * 70)
    print()
    print(f"Project: {settings.google_cloud_project}")
    print(f"Location: {settings.google_cloud_location}")
    print(f"Model: {settings.vertex_model_name}")
    print()

    try:
        # Initialize Vertex AI
        vertexai.init(
            project=settings.google_cloud_project,
            location=settings.google_cloud_location
        )

        # Try to create model and generate content
        print("Attempting to access Gemini model...")
        model = GenerativeModel(settings.vertex_model_name)

        print("Sending test prompt...")
        response = model.generate_content("Say 'Hello, I'm working!'")

        print()
        print("=" * 70)
        print("  ✅ SUCCESS! Gemini access is working!")
        print("=" * 70)
        print()
        print(f"Model response: {response.text}")
        print()
        print("🎉 Your application is ready to use!")
        print()
        print("Start the server:")
        print("  ./run_app.sh")
        print()
        print("Then open: http://localhost:8000")
        print()
        return 0

    except Exception as e:
        error_str = str(e)
        print()
        print("=" * 70)
        print("  ❌ Gemini access not yet available")
        print("=" * 70)
        print()

        if "404" in error_str and "not found" in error_str.lower():
            print("Status: Model not accessible yet")
            print()
            print("This is normal for newly created Google Cloud projects.")
            print("Access is usually granted within 1-24 hours after:")
            print("  - Enabling Vertex AI API ✅ (you did this)")
            print("  - Enabling billing ✅ (you did this)")
            print("  - Adding service account role ✅ (you did this)")
            print()
            print("What to do:")
            print("  1. Wait 2-4 hours")
            print("  2. Run this script again: python scripts/check_gemini_access.py")
            print("  3. Or try using Gemini in Vertex AI Studio:")
            print(f"     https://console.cloud.google.com/vertex-ai/generative/freeform?project={settings.google_cloud_project}")
            print()
        elif "permission" in error_str.lower():
            print("Status: Permission issue")
            print()
            print("Error:", error_str[:200])
            print()
            print("Check that your service account has 'Vertex AI User' role.")
            print()
        else:
            print("Status: Unexpected error")
            print()
            print("Error:", error_str[:300])
            print()

        return 1


if __name__ == "__main__":
    sys.exit(test_gemini_access())
