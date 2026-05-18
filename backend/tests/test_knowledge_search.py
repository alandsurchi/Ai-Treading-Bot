from app.knowledge_base.embeddings import embed_text
from app.knowledge_base.embeddings import cosine_similarity


def test_similarity():
    left = embed_text("forex strategy")
    right = embed_text("forex strategy")
    score = cosine_similarity(left, right)
    assert score > 0.9
