from app.knowledge_base.chunking import chunk_text


def test_chunk_text_basic():
    text = "word " * 300
    chunks = chunk_text(text, chunk_size=50, overlap=10)
    assert len(chunks) > 1
