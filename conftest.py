"""Pytest bootstrap for this project.

Having a conftest.py at the project root makes pytest put the root on
sys.path, so `from src.ingest import ...` works whether tests are run as
`pytest -q` or `python -m pytest -q`. (In v1, plain `pytest -q` could fail
with "ModuleNotFoundError: No module named 'src'".)
"""
