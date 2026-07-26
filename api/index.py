import os
import sys

# Allow importing the app package from the project root when running on Vercel
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402

# Vercel's Python runtime looks for a WSGI-compatible variable named `app`
