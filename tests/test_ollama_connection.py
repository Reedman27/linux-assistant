import pytest

ollama = pytest.importorskip("ollama")


def test_ollama_connection():
    """Integration test: needs a running Ollama server (skipped otherwise)."""
    try:
        ollama.list()
    except Exception as e:
        pytest.skip(f"Ollama server not reachable: {e}")
