# Слайд 1 — Заглавие

# Recommendy
### Система за препоръки на публикации базирана на семантично сходство

---

# Слайд 2 — Проблемът

Имаме платформа с много публикации. Как намираме тези, които ще интересуват конкретен потребител?

**Класически подход:** ключови думи и тагове
- "Python" търси само точното съвпадение

**По-добър подход:** семантично разбиране
- "машинно обучение" и "AI" са близки по смисъл, дори без общи думи

> Recommendy използва sentence embeddings, за да разбере **какво означава** съдържанието, не само какво пише в него.

---

# Слайд 3 — Как работи (общо)

Всеки потребител има **bookmarks** — публикации, които е харесал.

```
Потребител bookmark-ва → [Пост A, Пост B, Пост C]
                                    ↓
                         Изграждаме "профил" на интересите му
                                    ↓
                         Сравняваме с всички останали постове
                                    ↓
                         Връщаме ги наредени по сходство
```

Колкото по-близо е един пост до профила на потребителя, толкова по-горе се появява в резултатите.

---

# Слайд 4 — Данните

Три основни обекта:

- **Post** — публикация с заглавие, тяло и тагове
- **Tag** — категория (housing, student, furnished...)
- **Bookmark** — връзка между потребител и пост

```
POST ──── post_tags ──── TAG
 │
BOOKMARK (user_id, post_id)
```

Данните се зареждат от **JSONPlaceholder API** — реален HTTP endpoint, който връща примерни постове.

```python
response = requests.get("https://jsonplaceholder.typicode.com/posts")
raw_posts = response.json()[:20]
```

---

# Слайд 5 — Sentence Embeddings

Всяка публикация се превръща във **вектор от 384 числа** чрез Hugging Face модела `all-MiniLM-L6-v2`.

```python
model = SentenceTransformer("all-MiniLM-L6-v2")
embedding = model.encode("Flatmate wanted near university")
# → [0.021, -0.134, 0.087, ..., 0.052]  (384 числа)
```

Семантично близки текстове имат близки вектори в пространството:

```
"стая под наем"        →  [0.12, 0.87, ...]
"апартамент за наем"   →  [0.14, 0.85, ...]   ← близо
"рецепта за паста"     →  [0.91, -0.3, ...]   ← далеч
```

---

# Слайд 6 — Профил на потребителя

Профилът се изгражда като **средна стойност** на векторите на bookmark-натите постове:

```python
profile_vector = np.mean(
    [embeddings[p.id] for p in bookmarked_posts], axis=0
)
```

После измерваме **cosine similarity** между профила и всеки кандидат пост:

```python
similarities = cosine_similarity(profile_vector, candidate_embeddings)[0]

ranked = sorted(
    zip(candidate_posts, similarities),
    key=lambda pair: pair[1],
    reverse=True,
)
```

Резултатът — наредена листа от постове с оценка между 0 и 1.

---

# Слайд 7 — Паралелна обработка

Encode-ването на всеки пост е независима операция — няма причина да чакаме един по един.

```python
def _encode_post(post: Post) -> tuple[int, np.ndarray]:
    embedding = _get_model().encode(f"{post.title} {post.body}")
    return post.id, embedding

with ThreadPoolExecutor() as executor:
    all_encoded = list(executor.map(_encode_post, all_posts))

embeddings = dict(all_encoded)
```

`ThreadPoolExecutor` разпределя постовете между нишки и събира резултатите автоматично.

---

# Слайд 8 — API

FastAPI endpoint, който приема `user_id` и връща препоръките:

```python
@app.get("/recommend/{user_id}")
def recommend(user_id: int, db: Session = Depends(get_db)):
    return {"user_id": user_id, "recommendations": get_recommendations(user_id, db)}
```

```bash
curl http://localhost:8000/recommend/1
```

```json
{
  "user_id": 1,
  "recommendations": [
    { "id": 9, "title": "...", "score": 0.9134, "tags": ["housing", "quiet"] },
    { "id": 12, "title": "...", "score": 0.8871, "tags": ["student", "shared"] }
  ]
}
```

---

# Слайд 9 — Тестове

Логиката е покрита с unit тестове — изолирани с in-memory SQLite и mock на модела:

```python
def test_bookmarked_post_excluded(mock_get_model, populated_db):
    result_ids = [r["id"] for r in get_recommendations(1, populated_db)]
    assert 1 not in result_ids  # bookmark-натият пост не се препоръчва

def test_results_sorted_descending_by_score(mock_get_model, populated_db):
    scores = [r["score"] for r in get_recommendations(1, populated_db)]
    assert scores == sorted(scores, reverse=True)  # наредени правилно

def test_unknown_user_returns_empty(mock_get_model, populated_db):
    assert get_recommendations(999, populated_db) == []  # без bookmark → без резултат
```

---

# Слайд 10 — Демо

```bash
pip install -r requirements.txt  # инсталиране
python seed.py                    # зареждане на данни от JSONPlaceholder
python -m uvicorn main:app --reload
```

**Стек:**

| | |
|---|---|
| API | FastAPI |
| База данни | SQLite + SQLAlchemy |
| ML модел | Hugging Face `all-MiniLM-L6-v2` |
| Сходство | scikit-learn cosine similarity |
| Конкурентност | `concurrent.futures.ThreadPoolExecutor` |

---

## Благодаря за вниманието! Въпроси?
