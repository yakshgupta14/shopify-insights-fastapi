from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.routers.insights import router as insights_router
from app.routers.competitors import router as competitors_router
import logging, sys
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])

app = FastAPI(title="Shopify Store Insights-Fetcher", version="1.0.0")

app.include_router(insights_router)
app.include_router(competitors_router)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})
