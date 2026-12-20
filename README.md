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

## Quick cURL Examples

```bash
# Add nodes
curl -X POST http://127.0.0.1:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerA"}'
curl -X POST http://127.0.0.1:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerB"}'
curl -X POST http://127.0.0.1:8000/nodes -H "Content-Type: application/json" -d '{"name": "ServerD"}'

# Add edges
curl -X POST http://127.0.0.1:8000/edges -H "Content-Type: application/json" -d '{"source": "ServerA", "destination": "ServerB", "latency": 10.0}'
curl -X POST http://127.0.0.1:8000/edges -H "Content-Type: application/json" -d '{"source": "ServerB", "destination": "ServerD", "latency": 13.4}'
curl -X POST http://127.0.0.1:8000/edges -H "Content-Type: application/json" -d '{"source": "ServerA", "destination": "ServerD", "latency": 50.0}'

# Find shortest route (returns 23.4 via ServerA -> ServerB -> ServerD)
curl -X POST http://127.0.0.1:8000/routes/shortest -H "Content-Type: application/json" -d '{"source": "ServerA", "destination": "ServerD"}'

# Query history
curl "http://127.0.0.1:8000/routes/history?source=ServerA&limit=10"
```

---

## Design Assumptions & Complexity
- **Directed Graph:** Edges are treated as directed (`source -> destination`), matching real network routing where forward and reverse latencies can differ.
- **Same-Node Query:** Querying `source == destination` for an existing node returns `total_latency: 0.0` and `path: [source]`.
- **History Order:** `/routes/history` returns the newest queries first, so `limit` gives the most recent N records.
- **Audit Preservation:** `RouteHistory` stores `source` and `destination` as string snapshots rather than cascading foreign keys, so deleting a node does not erase historical query records.
- **Algorithm:** Dijkstra's algorithm with a min-heap (`heapq`): always expand the cheapest route found so far, mark nodes visited so each is processed once, and stop as soon as the destination is reached. Latency must be positive, which Dijkstra requires.
- **Complexity:** $O(E \log E)$ time, where $E$ is the number of edges ($V$ = number of nodes). Each heap entry carries its path for readability; for very large graphs, storing a `previous` pointer per node instead would use less memory.
