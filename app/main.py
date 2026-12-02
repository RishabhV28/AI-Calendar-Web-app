from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from app.database import Base, engine
from app. routes import events, auth,  chat
from app.models import user, event 
from app.config import settings
from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)

app=FastAPI(title="Scheduler API")
app.include_router(events.router)
app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)
app.include_router(chat.router)
app.include_router(auth.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.get("/")
def root():
    return{"status":"ok","message":"Running"}