from datetime import datetime, time, timezone

from django.utils.dateparse import parse_date, parse_datetime
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Edge, Node, RouteHistory
from .serializers import (
    EdgeSerializer,
    NodeSerializer,
    RouteHistorySerializer,
    ShortestRouteRequestSerializer,
)
from .services import find_shortest_path


def _parse_iso_timestamp(value: str, *, end_of_day: bool = False) -> datetime | None:
    """Parse an ISO 8601 datetime or YYYY-MM-DD date string into a UTC-aware datetime."""
    dt = parse_datetime(value)
    if dt is not None:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt

    d = parse_date(value)
    if d is not None:
        t = time.max if end_of_day else time.min
        return datetime.combine(d, t, tzinfo=timezone.utc)

    return None


class NodeListCreateView(APIView):
    """GET /nodes (list all nodes), POST /nodes (add a node)."""

    def get(self, request: Request) -> Response:
        nodes = Node.objects.all()
        serializer = NodeSerializer(nodes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request: Request) -> Response:
        serializer = NodeSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class NodeDeleteView(APIView):
    """DELETE /nodes/{id} (delete node and its connected edges)."""

    def delete(self, request: Request, node_id: int) -> Response:
        try:
            node = Node.objects.get(pk=node_id)
        except Node.DoesNotExist:
            return Response(
                {"error": f"Node with id {node_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        node.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EdgeListCreateView(APIView):
    """GET /edges (list all edges), POST /edges (add a directed edge)."""

    def get(self, request: Request) -> Response:
        edges = Edge.objects.select_related("source", "destination").all()
        serializer = EdgeSerializer(edges, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request: Request) -> Response:
        serializer = EdgeSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EdgeDeleteView(APIView):
    """DELETE /edges/{id} (delete an edge)."""

    def delete(self, request: Request, edge_id: int) -> Response:
        try:
            edge = Edge.objects.get(pk=edge_id)
        except Edge.DoesNotExist:
            return Response(
                {"error": f"Edge with id {edge_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        edge.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ShortestRouteView(APIView):
    """POST /routes/shortest (compute lowest-latency route and log to history)."""

    def post(self, request: Request) -> Response:
        serializer = ShortestRouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        source = serializer.validated_data["source"]
        destination = serializer.validated_data["destination"]

        edges = Edge.objects.values_list("source__name", "destination__name", "latency")
        result = find_shortest_path(edges, source, destination)

        if result is None:
            return Response(
                {"error": f"No path exists between {source} and {destination}"},
                status=status.HTTP_404_NOT_FOUND,
            )

        total_latency, path = result

        RouteHistory.objects.create(
            source=source,
            destination=destination,
            total_latency=total_latency,
            path=path,
        )

        return Response(
            {
                "total_latency": total_latency,
                "path": path,
            },
            status=status.HTTP_200_OK,
        )


class RouteHistoryView(APIView):
    """GET /routes/history (query past shortest-route calculations)."""

    def get(self, request: Request) -> Response:
        queryset = RouteHistory.objects.all()

        source = request.query_params.get("source")
        if source:
            queryset = queryset.filter(source=source)

        destination = request.query_params.get("destination")
        if destination:
            queryset = queryset.filter(destination=destination)

        date_from = request.query_params.get("date_from")
        if date_from:
            parsed_from = _parse_iso_timestamp(date_from, end_of_day=False)
            if parsed_from is None:
                return Response(
                    {"error": "Invalid 'date_from' format. Use ISO 8601 (e.g. 2026-02-20T00:00:00Z)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(created_at__gte=parsed_from)

        date_to = request.query_params.get("date_to")
        if date_to:
            parsed_to = _parse_iso_timestamp(date_to, end_of_day=True)
            if parsed_to is None:
                return Response(
                    {"error": "Invalid 'date_to' format. Use ISO 8601 (e.g. 2026-02-20T23:59:59Z)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset.filter(created_at__lte=parsed_to)

        limit = request.query_params.get("limit")
        if limit is not None:
            try:
                limit_int = int(limit)
                if limit_int <= 0:
                    raise ValueError
            except ValueError:
                return Response(
                    {"error": "'limit' must be a positive integer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            queryset = queryset[:limit_int]

        serializer = RouteHistorySerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
