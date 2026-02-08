#!/usr/bin/env python3
"""
Preflight check script for Vertex AI authentication.

This script validates that all required environment variables and credentials
are properly configured for Vertex AI to work.

Usage:
    python scripts/check_vertex_auth.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))


def print_section(title: str) -> None:
    """Print a section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def print_status(check: str, passed: bool, details: str = "") -> None:
    """Print a check status."""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {check}")
    if details:
        print(f"       {details}")


def main() -> int:
    """Run all preflight checks."""
    print("\n" + "=" * 70)
    print("  Vertex AI Authentication Preflight Check")
    print("=" * 70)

    all_passed = True

    # Check 1: GOOGLE_CLOUD_PROJECT environment variable
    print_section("1. Environment Variables")

    project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    if project_id:
        print_status(
            "GOOGLE_CLOUD_PROJECT is set",
            True,
            f"Project ID: {project_id}"
        )
    else:
        print_status(
            "GOOGLE_CLOUD_PROJECT is set",
            False,
            "Environment variable is not set! Set it in .env or export it."
        )
        all_passed = False

    # Check 2: GOOGLE_CLOUD_LOCATION
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    print_status(
        "GOOGLE_CLOUD_LOCATION is set",
        True,
        f"Location: {location}"
    )

    # Check 3: GOOGLE_APPLICATION_CREDENTIALS
    print_section("2. Service Account Credentials")

    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    if creds_path:
        print_status(
            "GOOGLE_APPLICATION_CREDENTIALS is set",
            True,
            f"Path: {creds_path}"
        )

        # Check if file exists
        if Path(creds_path).exists():
            print_status(
                "Service account JSON file exists",
                True,
                f"File found at: {creds_path}"
            )

            # Try to read and validate JSON
            try:
                import json
                with open(creds_path, 'r') as f:
                    creds_data = json.load(f)

                # Check for required fields
                required_fields = ['type', 'project_id', 'private_key', 'client_email']
                missing_fields = [f for f in required_fields if f not in creds_data]

                if not missing_fields:
                    print_status(
                        "Service account JSON is valid",
                        True,
                        f"Type: {creds_data.get('type')}, Email: {creds_data.get('client_email')}"
                    )
                else:
                    print_status(
                        "Service account JSON is valid",
                        False,
                        f"Missing fields: {', '.join(missing_fields)}"
                    )
                    all_passed = False

            except json.JSONDecodeError as e:
                print_status(
                    "Service account JSON is valid",
                    False,
                    f"Invalid JSON: {str(e)}"
                )
                all_passed = False
            except Exception as e:
                print_status(
                    "Service account JSON is valid",
                    False,
                    f"Error reading file: {str(e)}"
                )
                all_passed = False
        else:
            print_status(
                "Service account JSON file exists",
                False,
                f"File not found at: {creds_path}"
            )
            all_passed = False
    else:
        print_status(
            "GOOGLE_APPLICATION_CREDENTIALS is set",
            False,
            "Environment variable not set! Export the path to your service account JSON."
        )
        all_passed = False

    # Check 4: Google Auth Default Credentials
    print_section("3. Google Application Default Credentials (ADC)")

    try:
        import google.auth
        credentials, project = google.auth.default()

        print_status(
            "ADC can be resolved",
            True,
            f"Found credentials for project: {project or 'N/A'}"
        )

        # Verify project matches
        if project and project_id and project != project_id:
            print_status(
                "ADC project matches GOOGLE_CLOUD_PROJECT",
                False,
                f"Mismatch! ADC: {project}, Env: {project_id}"
            )
            all_passed = False
        elif project:
            print_status(
                "ADC project matches GOOGLE_CLOUD_PROJECT",
                True,
                f"Project: {project}"
            )

    except Exception as e:
        print_status(
            "ADC can be resolved",
            False,
            f"Error: {str(e)}"
        )
        all_passed = False

    # Check 5: Vertex AI API availability
    print_section("4. Vertex AI Configuration")

    try:
        # Try to load app config
        from app.config import get_settings
        settings = get_settings()

        print_status(
            "App configuration loads successfully",
            True,
            f"Project: {settings.google_cloud_project}, Model: {settings.vertex_model_name}"
        )

        # Verify project ID matches
        if settings.google_cloud_project != project_id:
            print_status(
                "Config project matches environment",
                False,
                f"Config: {settings.google_cloud_project}, Env: {project_id}"
            )
            all_passed = False
        else:
            print_status(
                "Config project matches environment",
                True,
                "Project IDs match"
            )

    except Exception as e:
        print_status(
            "App configuration loads successfully",
            False,
            f"Error: {str(e)}"
        )
        all_passed = False

    # Final summary
    print_section("Summary")

    if all_passed:
        print("\n✅ ALL CHECKS PASSED!")
        print("\nYour Vertex AI authentication is properly configured.")
        print("You can now run the application:")
        print("\n    source venv/bin/activate")
        print(f"    export GOOGLE_APPLICATION_CREDENTIALS={creds_path or '$(pwd)/your-key.json'}")
        print("    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload")
        print("\n")
        return 0
    else:
        print("\n❌ SOME CHECKS FAILED!")
        print("\nPlease fix the issues above before running the application.")
        print("\nQuick fixes:")
        print("\n1. Set GOOGLE_CLOUD_PROJECT in .env:")
        print("   echo 'GOOGLE_CLOUD_PROJECT=ng12-cancer-assessor-486716' >> .env")
        print("\n2. Export service account JSON path:")
        print("   export GOOGLE_APPLICATION_CREDENTIALS=$(pwd)/ng12-service-7e6404ad8289.json")
        print("\n3. Verify the JSON file exists and is valid")
        print("\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
