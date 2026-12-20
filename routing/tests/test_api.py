from datetime import datetime, timezone

import pytest
from rest_framework.test import APIClient

from routing.models import Edge, Node, RouteHistory


@pytest.fixture
def client():
    return APIClient()


@pytest.mark.django_db
class TestNodeEndpoints:
    def test_create_node_success(self, client):
        resp = client.post("/nodes", {"name": "ServerA"}, format="json")
        assert resp.status_code == 201
        assert resp.json()["name"] == "ServerA"
        assert "id" in resp.json()

    def test_create_node_missing_or_duplicate_returns_400(self, client):
        assert client.post("/nodes", {}, format="json").status_code == 400
        assert client.post("/nodes", {"name": "   "}, format="json").status_code == 400

        assert client.post("/nodes", {"name": "ServerA"}, format="json").status_code == 201
        assert client.post("/nodes", {"name": "ServerA"}, format="json").status_code == 400

    def test_list_and_delete_nodes(self, client):
        n1 = client.post("/nodes", {"name": "ServerA"}, format="json").json()
        n2 = client.post("/nodes", {"name": "ServerB"}, format="json").json()
        client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 5.0},
            format="json",
        )

        list_resp = client.get("/nodes")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 2

        del_resp = client.delete(f"/nodes/{n1['id']}")
        assert del_resp.status_code == 204
        assert Edge.objects.count() == 0  # cascade delete
        assert Node.objects.filter(id=n2["id"]).exists()

        assert client.delete("/nodes/9999").status_code == 404


@pytest.mark.django_db
class TestEdgeEndpoints:
    def test_create_edge_success(self, client):
        client.post("/nodes", {"name": "ServerA"}, format="json")
        client.post("/nodes", {"name": "ServerB"}, format="json")

        resp = client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 12.5},
            format="json",
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["source"] == "ServerA"
        assert body["destination"] == "ServerB"
        assert body["latency"] == 12.5

    def test_create_edge_validation_errors(self, client):
        client.post("/nodes", {"name": "ServerA"}, format="json")
        client.post("/nodes", {"name": "ServerB"}, format="json")

        # Missing fields
        assert client.post("/edges", {"source": "ServerA"}, format="json").status_code == 400
        # Non-positive latency
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 0},
            format="json",
        ).status_code == 400
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": -5.0},
            format="json",
        ).status_code == 400
        # Non-existent node
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "Ghost", "latency": 4.0},
            format="json",
        ).status_code == 400
        # Self-loop
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerA", "latency": 4.0},
            format="json",
        ).status_code == 400

        # Duplicate edge
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 12.5},
            format="json",
        ).status_code == 201
        assert client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 10.0},
            format="json",
        ).status_code == 400

    def test_list_and_delete_edges(self, client):
        client.post("/nodes", {"name": "ServerA"}, format="json")
        client.post("/nodes", {"name": "ServerB"}, format="json")
        edge = client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 8.0},
            format="json",
        ).json()

        assert len(client.get("/edges").json()) == 1
        assert client.delete(f"/edges/{edge['id']}").status_code == 204
        assert client.delete("/edges/9999").status_code == 404


@pytest.mark.django_db
class TestShortestRouteAndHistory:
    def _seed_network(self, client):
        for name in ["ServerA", "ServerB", "ServerC", "ServerD"]:
            client.post("/nodes", {"name": name}, format="json")
        client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerB", "latency": 10.0},
            format="json",
        )
        client.post(
            "/edges",
            {"source": "ServerB", "destination": "ServerD", "latency": 13.4},
            format="json",
        )
        client.post(
            "/edges",
            {"source": "ServerA", "destination": "ServerD", "latency": 50.0},
            format="json",
        )

    def test_shortest_route_success_and_logs_history(self, client):
        self._seed_network(client)

        resp = client.post(
            "/routes/shortest",
            {"source": "ServerA", "destination": "ServerD"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.json() == {
            "total_latency": 23.4,
            "path": ["ServerA", "ServerB", "ServerD"],
        }

        history = client.get("/routes/history").json()
        assert len(history) == 1
        assert history[0]["source"] == "ServerA"
        assert history[0]["destination"] == "ServerD"
        assert history[0]["total_latency"] == 23.4
        assert history[0]["path"] == ["ServerA", "ServerB", "ServerD"]
        assert history[0]["created_at"].endswith("Z")

    def test_shortest_route_no_path_returns_404(self, client):
        self._seed_network(client)

        resp = client.post(
            "/routes/shortest",
            {"source": "ServerA", "destination": "ServerC"},
            format="json",
        )
        assert resp.status_code == 404
        assert resp.json() == {
            "error": "No path exists between ServerA and ServerC"
        }

    def test_shortest_route_invalid_nodes_returns_400(self, client):
        self._seed_network(client)

        assert client.post(
            "/routes/shortest",
            {"source": "ServerA", "destination": "Unknown"},
            format="json",
        ).status_code == 400
        assert client.post(
            "/routes/shortest",
            {"source": "ServerA"},
            format="json",
        ).status_code == 400

    def test_history_filtering_and_limit(self, client):
        r1 = RouteHistory.objects.create(
            source="ServerA",
            destination="ServerD",
            total_latency=23.4,
            path=["ServerA", "ServerB", "ServerD"],
        )
        RouteHistory.objects.filter(id=r1.id).update(
            created_at=datetime(2026, 2, 20, 14, 32, 0, tzinfo=timezone.utc)
        )

        r2 = RouteHistory.objects.create(
            source="ServerB",
            destination="ServerC",
            total_latency=10.1,
            path=["ServerB", "ServerC"],
        )
        RouteHistory.objects.filter(id=r2.id).update(
            created_at=datetime(2026, 2, 21, 15, 10, 0, tzinfo=timezone.utc)
        )

        # Filter by source
        res = client.get("/routes/history?source=ServerA").json()
        assert len(res) == 1 and res[0]["source"] == "ServerA"

        # Filter by destination
        res = client.get("/routes/history?destination=ServerC").json()
        assert len(res) == 1 and res[0]["destination"] == "ServerC"

        # Filter by date range
        res = client.get(
            "/routes/history?date_from=2026-02-21T00:00:00Z&date_to=2026-02-21T23:59:59Z"
        ).json()
        assert len(res) == 1 and res[0]["id"] == r2.id

        # Limit
        res = client.get("/routes/history?limit=1").json()
        assert len(res) == 1

        # Invalid limit / date
        assert client.get("/routes/history?limit=0").status_code == 400
        assert client.get("/routes/history?date_from=not-a-date").status_code == 400
