from fastapi import FastAPI
from src.api.v1 import main_router

app = FastAPI(title="Org Directory API (async)")
app.include_router(main_router)
