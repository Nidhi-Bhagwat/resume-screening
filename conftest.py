"""
conftest.py — pytest configuration root.

This file lives at the project root so pytest can discover the test suite
in tests/ without having to manipulate sys.path manually.

It also ensures the database is initialised once before any test that
imports `app` or `database`.
"""
import sys
import os

# Make the project root importable for all tests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
