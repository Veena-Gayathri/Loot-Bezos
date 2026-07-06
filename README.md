

# LootBezos

Distributed-style asynchronous price monitoring system built using FastAPI and SQLite, featuring scheduled background workers for continuous product tracking, historical price persistence, and event-driven update processing.
---
WORK IN PROGRESS 


Why this exists (vs Amazon’s built-in price tracking)

Amazon provides limited and opaque price history, often restricted to short windows and lacking granularity across sellers or time.

LootBezos is designed as a programmable price intelligence system that goes beyond passive tracking:

Enables continuous and high-frequency price monitoring instead of occasional snapshots
Supports custom alert rules (price drops, thresholds, percentage changes)
Tracks multiple products in a unified system rather than isolated product views
Stores full historical pricing data locally for analysis and reuse
Provides extensibility for analytics, automation, and future ML-based insights

This transforms price tracking from a UI feature into a data-driven backend system.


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


---

## Next Features / Roadmap
- Add notification system (email / desktop alerts on price drops and thresholds)
- Build price trend analytics (min/max, volatility, percentage change tracking)
- Introduce queue-based background workers for scalable scraping (Celery / Redis)
- Dockerize the application for reproducible deployment
- Add caching layer for improved API performance and reduced scraping load
