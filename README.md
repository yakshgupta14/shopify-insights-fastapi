# Shopify Store Insights-Fetcher (FastAPI)

Fetch Shopify store insights without official APIs. Returns a structured JSON including product catalog, hero products, policies, FAQs, socials, contacts, About, and important links.

## Quickstart
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.app_entry:app --reload
```
UI: http://localhost:8000/  
Docs: http://localhost:8000/docs

## MySQL Persistence
Create `.env` (copy `.env.example`) and set:
```
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/shopify_insights
PERSIST_TO_DB=true
```
> If unset, SQLite `insights.db` is used.

## Docker
```bash
docker compose up --build
```

## Endpoints
- POST `/api/insights`
- GET `/api/competitors` (requires `SERPAPI_API_KEY`)
