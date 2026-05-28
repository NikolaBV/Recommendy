import requests
from database import SessionLocal, engine, Base
from models import Post, Tag, Bookmark

TAGS = ["housing", "student", "pets-allowed", "furnished", "city-center", "quiet", "shared", "private"]

# user_id -> list of post_ids they have bookmarked
BOOKMARKS = [
    (1, [1, 3, 5, 7]),
    (2, [2, 6, 10, 14]),
    (3, [4, 8, 12, 16, 18]),
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(Post).count() > 0:
        print("Database already seeded.")
        db.close()
        return

    print("Fetching posts from JSONPlaceholder...")
    response = requests.get("https://jsonplaceholder.typicode.com/posts")
    response.raise_for_status()
    raw_posts = response.json()[:20]

    tags = [Tag(name=name) for name in TAGS]
    db.add_all(tags)
    db.flush()

    tag_map = {t.name: t for t in tags}

    posts = [
        Post(
            id=raw["id"],
            title=raw["title"],
            body=raw["body"],
            tags=[
                tag_map[TAGS[raw["id"] % len(TAGS)]],
                tag_map[TAGS[(raw["id"] + 3) % len(TAGS)]],
            ],
        )
        for raw in raw_posts
    ]
    db.add_all(posts)

    bookmarks = [
        Bookmark(user_id=user_id, post_id=post_id)
        for user_id, post_ids in BOOKMARKS
        for post_id in post_ids
    ]
    db.add_all(bookmarks)
    db.commit()

    print(f"Seeded {len(posts)} posts, {len(tags)} tags, {len(bookmarks)} bookmarks.")
    db.close()


if __name__ == "__main__":
    seed()
