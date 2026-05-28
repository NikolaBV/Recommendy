# Recommendy

Content-based post recommendation using sentence embeddings and cosine similarity.

## Setup

```bash
pip install -r requirements.txt
python seed.py
```

## Run

```bash
python -m uvicorn main:app --reload
```

```bash
curl http://localhost:8000/recommend/1
```

Users 1, 2, and 3 have bookmarks seeded. The endpoint returns all other posts ranked by similarity to the user's bookmarked posts.

## Test

```bash
python -m pytest tests/
```
