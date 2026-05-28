from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from database import get_db, engine, Base
from services.recommendation_service import get_recommendations

# importing services above already pulls in models, registering them with Base
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Recommendy")


@app.get("/recommend/{user_id}")
def recommend(user_id: int, db: Session = Depends(get_db)):
    return {"user_id": user_id, "recommendations": get_recommendations(user_id, db)}
