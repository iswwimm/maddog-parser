# Maddog Parser 🕷️

An asynchronous web scraper and REST API built with Python, FastAPI, and Docker.
It scrapes product data from an e-commerce site, handles pagination, avoids duplicates, manages tasks via a database queue, and serves data through a JSON API.

## 🛠️ Tech Stack

- **Core:** Python 3.12, Asyncio
- **Web Framework:** FastAPI
- **Database:** MariaDB (SQLAlchemy ORM + asyncmy)
- **Scraping:** HTTPX, BeautifulSoup4
- **Anti-Bot:** FlareSolverr (Cloudflare bypass)
- **Infrastructure:** Docker & Docker Compose

## 🚀 Features

- **Producer-Consumer Architecture:** Separates link gathering from detailed scraping.
- **Resilience:** Smart retry logic for failed tasks.
- **Concurrency:** Configurable number of parallel workers.
- **REST API:** Endpoints to filter products by category or model.
- **Duplicate Protection:** Checks DB before scraping to avoid loops.

## 📦 How to Run

1.  **Clone the repository:**

    ```bash
    git clone [https://github.com/iswwimm/maddog-parser.git](https://github.com/iswwimm/maddog-parser.git)
    cd maddog-parser
    ```

2.  **Configure Environment:**
    Rename `.env.example` to `.env`:

    ```bash
    mv .env.example .env
    ```

3.  **Run with Docker:**

    ```bash
    docker-compose up -d --build
    ```

4.  **Start Scraping:**

    ```bash
    docker-compose exec app python -m app.main
    ```

5.  **Access API:**
    Open [http://localhost:8000/docs](http://localhost:8000/docs) to see the Swagger UI.

## 📂 Project Structure

- `app/api`: FastAPI server and schemas.
- `app/database`: Models and DB connection logic.
- `app/scraper`: Spider logic and HTML parsing.
- `app/config`: Settings and logging configuration.
