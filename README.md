 # LootBezos

A production-style Amazon Price Tracker built with modern Python.

---

## Features

- Async price tracking
- FastAPI REST API
- Rich terminal dashboard
- SQLite + SQLAlchemy
- HTML email notifications
- Desktop notifications
- CSV export
- Docker support
- GitHub Actions CI/CD
- APScheduler
- Logging
- Configuration via YAML
- Unit testing

---

## Tech Stack

- Python 3.12+
- FastAPI
- SQLAlchemy
- Rich
- APScheduler
- httpx
- BeautifulSoup
- Docker

---

## Architecture

(Insert architecture diagram)

---

## Installation

```bash
git clone <repo>
cd lootbezos

python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows

pip install -r requirements.txt
```

---

## Running

```bash
python -m src.main
```

or

```bash
uvicorn src.api.app:app --reload
```

---

## Running Tests

```bash
pytest
```

---

## Code Quality

```bash
black .
ruff check .
mypy src
```

---

## Docker

```bash
docker compose up --build
```

---

## API Documentation

After starting the API:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## License

MIT