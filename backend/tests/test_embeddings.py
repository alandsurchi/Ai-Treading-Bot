from app.knowledge_base.embeddings import embed_text


def test_embedding_dimension():
    vec = embed_text("forex strategy")
    assert len(vec) == 128
