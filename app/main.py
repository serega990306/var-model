# app/main.py

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import os

from app.routers import var, linear

# Путь к папке с шаблонами. 
# Если файл main.py лежит внутри папки app, то templates лежит на том же уровне, что и app.
templates = Jinja2Templates(directory="templates")

app = FastAPI(
    title="VAR & Gram-Schmidt API",
    description="Веб-интерфейс для модели векторной авторегрессии и процесса Грама-Шмидта"
)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(var.router)
app.include_router(linear.router)

# ИЗМЕНЕННАЯ ФУНКЦИЯ:
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    # Передаем объект request, это обязательное требование Jinja2Templates
    return templates.TemplateResponse(request, "index.html")
