"""Test isolation: never let the suite call live provider credentials.

The real freeai key lives in the local, gitignored .env for runtime use.
Tests that need a provider use mocks or a local HTTP server.
"""
import os

os.environ["FREEAI_API_KEY"] = ""
os.environ["FALLBACK_API_KEY"] = ""
os.environ["FREEAI_MODELS"] = ""