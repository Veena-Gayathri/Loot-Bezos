

# LootBezos

Distributed-style asynchronous price monitoring system built using FastAPI and SQLite, featuring scheduled background workers for continuous product tracking, historical price persistence, and event-driven update processing.
---

## Tech Stack

* FastAPI
* Asyncio
* SQLAlchemy (async)
* SQLite
* APScheduler
* HTTPX

---

## Run Locally

```bash
git clone <repo-url>
cd LootBezos
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.api.app:app --reload
```

---

## API

### Add product

```http
POST /products
```

```json
{
  "name": "iPhone 15",
  "url": "https://amazon.in/...",
  "target_price": 80000
}
```

### Get products

```http
GET /products
```

### Update prices

```http
GET /products/update-prices
```

---

## Demo Flow

1. Add product
2. View product list
3. Trigger price update
4. See updated prices

