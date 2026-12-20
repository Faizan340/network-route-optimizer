# Network Route Optimization API

A Django + Django REST Framework (DRF) service for managing server nodes, weighted directed network links, computing minimum-latency routes via **Dijkstra's algorithm**, and querying historical route calculations.

## Tech Stack
- **Python 3.11+**, **Django 5**, **Django REST Framework**
- **SQLite** (zero-config local persistence; easily swappable to PostgreSQL/MySQL via `DATABASES`)
- **pytest + pytest-django** for unit and API integration tests
- **GitHub Actions** CI workflow (`.github/workflows/ci.yml`)

---

## Setup & Run Locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Run the test suite
pytest

# 5. Start the development server
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000`.

---

## API Endpoints

### Required
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/nodes` | Add a new server node (`201`, or `400` on missing/duplicate name) |
| `POST` | `/edges` | Add a directed edge with positive `latency` (`201`, or `400` on invalid/duplicate/missing nodes) |
| `POST` | `/routes/shortest` | Compute lowest-latency route and log it to history (`200`, `404` if no path, `400` if invalid nodes) |
| `GET` | `/routes/history` | List past route queries with optional filters: `source`, `destination`, `limit`, `date_from`, `date_to` |

### Optional (Implemented)
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/nodes` | List all nodes |
| `GET` | `/edges` | List all edges |
| `DELETE` | `/nodes/{id}` | Delete a node and cascade-delete its connected edges (`204`, `404`) |
| `DELETE` | `/edges/{id}` | Delete an edge (`204`, `404`) |

---

## Design Decisions

- **One-way edges:** An edge goes from `source` to `destination` only. A link from A to B does not mean B can reach A; add a second edge for the return trip. Network delay can differ in each direction.
- **Latency must be greater than 0:** The shortest-route algorithm needs positive values to work correctly.
- **Same start and end:** Asking for a route from a node to itself returns `total_latency: 0.0` and `path: [node]`.
- **No self-loops:** An edge from a node to itself is rejected, because it can never be part of a shortest route.
- **History keeps node names:** History stores the names as text, so deleting a node later does not delete its past route queries.
- **History order:** Newest queries come first, so `limit=10` returns the 10 most recent.

## How the Shortest Route Works

The API uses **Dijkstra's algorithm**:

1. Start at the source node with a total latency of 0.
2. Always continue from the route with the **lowest total latency so far** (a min-heap gives this quickly).
3. Skip any node that has already been visited, because it was already reached by a cheaper route.
4. Stop as soon as the destination is reached; that route is the shortest.
5. If every reachable node is visited and the destination was never reached, there is no path (`404`).
