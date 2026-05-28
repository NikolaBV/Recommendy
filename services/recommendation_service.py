from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session
from models import Post, Bookmark

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _encode_post(post: Post) -> tuple[int, np.ndarray]:
    embedding = _get_model().encode(f"{post.title} {post.body}")
    return post.id, embedding


def get_recommendations(user_id: int, db: Session) -> list[dict]:
    bookmarked_ids = {
        b.post_id
        for b in db.query(Bookmark).filter(Bookmark.user_id == user_id).all()
    }

    if not bookmarked_ids:
        return []

    all_posts = db.query(Post).all()
    bookmarked_posts = [p for p in all_posts if p.id in bookmarked_ids]
    candidate_posts = [p for p in all_posts if p.id not in bookmarked_ids]

    if not candidate_posts:
        return []

    with ThreadPoolExecutor() as executor:
        all_encoded = list(executor.map(_encode_post, all_posts))

    embeddings = dict(all_encoded)

    profile_vector = np.mean(
        [embeddings[p.id] for p in bookmarked_posts], axis=0
    ).reshape(1, -1)

    candidate_embeddings = np.array([embeddings[p.id] for p in candidate_posts])
    similarities = cosine_similarity(profile_vector, candidate_embeddings)[0]

    ranked = sorted(
        zip(candidate_posts, similarities),
        key=lambda pair: pair[1],
        reverse=True,
    )

    return [
        {
            "id": post.id,
            "title": post.title,
            "score": round(float(score), 4),
            "tags": [t.name for t in post.tags],
        }
        for post, score in ranked
    ]
