import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base
from models import Post, Tag, Bookmark
from services.recommendation_service import get_recommendations

TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture
def db():
    test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(test_engine)
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(test_engine)


@pytest.fixture
def populated_db(db):
    tag_a, tag_b = Tag(name="housing"), Tag(name="student")
    posts = [
        Post(id=1, title="Flatmate wanted in Sofia", body="Looking for a friendly roommate near university", tags=[tag_a]),
        Post(id=2, title="Room in city center", body="Affordable room near metro station", tags=[tag_b]),
        Post(id=3, title="Quiet apartment for rent", body="Peaceful environment perfect for students", tags=[tag_a, tag_b]),
    ]
    db.add_all(posts)
    db.add(Bookmark(user_id=1, post_id=1))
    db.commit()
    return db


def _fake_model():
    mock = MagicMock()
    mock.encode.side_effect = lambda text: np.ones(384) * len(text)
    return mock


@patch("services.recommendation_service._get_model")
def test_bookmarked_post_excluded(mock_get_model, populated_db):
    mock_get_model.return_value = _fake_model()
    result_ids = [r["id"] for r in get_recommendations(1, populated_db)]
    assert 1 not in result_ids


@patch("services.recommendation_service._get_model")
def test_results_sorted_descending_by_score(mock_get_model, populated_db):
    mock_get_model.return_value = _fake_model()
    scores = [r["score"] for r in get_recommendations(1, populated_db)]
    assert scores == sorted(scores, reverse=True)


@patch("services.recommendation_service._get_model")
def test_unknown_user_returns_empty(mock_get_model, populated_db):
    mock_get_model.return_value = _fake_model()
    assert get_recommendations(999, populated_db) == []


@patch("services.recommendation_service._get_model")
def test_result_has_required_keys(mock_get_model, populated_db):
    mock_get_model.return_value = _fake_model()
    results = get_recommendations(1, populated_db)
    assert all({"id", "title", "score", "tags"} <= r.keys() for r in results)
