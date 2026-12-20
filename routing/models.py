from django.core.validators import MinValueValidator
from django.db import models


class Node(models.Model):
    """Represents a server/node in the network graph."""

    name = models.CharField(max_length=255, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Edge(models.Model):
    """Represents a directed network link with positive latency between two nodes."""

    source = models.ForeignKey(
        Node, on_delete=models.CASCADE, related_name="outgoing_edges"
    )
    destination = models.ForeignKey(
        Node, on_delete=models.CASCADE, related_name="incoming_edges"
    )
    latency = models.FloatField(validators=[MinValueValidator(1e-9)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "destination"],
                name="unique_directed_edge",
            ),
            models.CheckConstraint(
                condition=models.Q(latency__gt=0),
                name="positive_edge_latency",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source.name} -> {self.destination.name} ({self.latency})"


class RouteHistory(models.Model):
    """Audit log of shortest-route queries.

    Stores source/destination as string snapshots so deleting a node
    later does not erase historical route query records.
    """

    source = models.CharField(max_length=255, db_index=True)
    destination = models.CharField(max_length=255, db_index=True)
    total_latency = models.FloatField()
    path = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.source} -> {self.destination} ({self.total_latency})"
