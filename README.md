<p align="center">
  <img src="frontend/logo.png" alt="Homelab Launcher" width="128">
</p>

<h1 align="center">Homelab Launcher</h1>

<p align="center">
  A self-hosted launcher to organize and quickly access all your homelab services.
</p>

<p align="center">
  <img src="screenshot-dashboard.png" alt="Dashboard" width="720">
</p>
<p align="center">
  <img src="screenshot-settings.png" alt="Settings" width="720">
</p>

## Features

- **Categories** — Group services by category with drag-and-drop reordering
- **Search** — Instant search across all items
- **Custom icons** — Upload your own icons (PNG, JPG, SVG, WebP, GIF)
- **PWA** — Install as a Progressive Web App on any device
- **Responsive** — Works on desktop, tablet, and mobile
- **Dark theme** — Easy on the eyes

## Tech Stack

| Layer    | Technology                |
|----------|---------------------------|
| Frontend | Vanilla JS, Nginx         |
| Backend  | FastAPI, SQLAlchemy        |
| Database | MariaDB 11                |
| Deploy   | Docker Compose            |

## Quick Start

```bash
cp .env.example .env
docker compose up -d
```

The dashboard is available at `http://<your-ip>:8080`.

Optionally, populate the database with sample data:

```bash
docker compose exec backend python -m app.seed
```

## Configuration

Edit `.env` to customize your instance:

| Variable            | Default        | Description                    |
|---------------------|----------------|--------------------------------|
| `DASHBOARD_PORT`    | `8080`         | Port exposed by the frontend   |
| `DASHBOARD_TITLE`   | `homelab launcher`| Title displayed in the header   |
| `DB_USER`           | `dashboard`    | MariaDB user                   |
| `DB_PASSWORD`       | `dashboard`    | MariaDB password               |
| `DB_NAME`           | `dashboard`    | MariaDB database name          |
| `DB_ROOT_PASSWORD`  | `rootpassword` | MariaDB root password          |

## API

All endpoints are served under `/api`.

### Items

| Method   | Endpoint              | Description          |
|----------|-----------------------|----------------------|
| `GET`    | `/api/items`          | List all items       |
| `POST`   | `/api/items`          | Create an item       |
| `PUT`    | `/api/items/{id}`     | Update an item       |
| `DELETE` | `/api/items/{id}`     | Delete an item       |
| `PUT`    | `/api/items/reorder`  | Reorder items        |

### Categories

| Method   | Endpoint                    | Description            |
|----------|-----------------------------|------------------------|
| `GET`    | `/api/categories`           | List all categories    |
| `POST`   | `/api/categories`           | Create a category      |
| `PUT`    | `/api/categories/{id}`      | Update a category      |
| `DELETE` | `/api/categories/{id}`      | Delete a category      |
| `PUT`    | `/api/categories/reorder`   | Reorder categories     |

### Icons

| Method   | Endpoint            | Description                        |
|----------|---------------------|------------------------------------|
| `GET`    | `/api/icons`        | List all icons                     |
| `POST`   | `/api/icons`        | Upload an icon (multipart form)    |
| `DELETE` | `/api/icons/{id}`   | Delete an icon (if unused)         |

## Project Structure

```
.
├── docker-compose.yml
├── .env.example
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── entrypoint.sh
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── manifest.json
│   ├── sw.js
│   └── logo.png
└── backend/
    ├── Dockerfile
    ├── requirements.txt
    ├── entrypoint.sh
    └── app/
        ├── main.py
        ├── config.py
        ├── database.py
        ├── models.py
        ├── schemas.py
        ├── routes.py
        ├── migrate.py
        └── seed.py
```
