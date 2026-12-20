import math
from rest_framework import serializers

from .models import Edge, Node, RouteHistory


class NodeSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=255,
    )

    class Meta:
        model = Node
        fields = ["id", "name"]
        read_only_fields = ["id"]

    def validate_name(self, value: str) -> str:
        if not value:
            raise serializers.ValidationError("Node name cannot be empty.")
        if Node.objects.filter(name=value).exists():
            raise serializers.ValidationError(
                f"Node '{value}' already exists."
            )
        return value


class EdgeSerializer(serializers.ModelSerializer):
    source = serializers.SlugRelatedField(
        slug_field="name",
        queryset=Node.objects.all(),
        error_messages={"does_not_exist": "Node '{value}' does not exist."},
    )
    destination = serializers.SlugRelatedField(
        slug_field="name",
        queryset=Node.objects.all(),
        error_messages={"does_not_exist": "Node '{value}' does not exist."},
    )
    latency = serializers.FloatField()

    class Meta:
        model = Edge
        fields = ["id", "source", "destination", "latency"]
        read_only_fields = ["id"]

    def validate_latency(self, value: float) -> float:
        raw_value = self.initial_data.get("latency")
        if isinstance(raw_value, bool) or math.isnan(value) or math.isinf(value) or value <= 0:
            raise serializers.ValidationError("Latency must be greater than 0.")
        return value

    def validate(self, attrs: dict) -> dict:
        # Duplicate edges are rejected by DRF's UniqueTogetherValidator, generated from
        # the model's unique (source, destination) constraint.
        if attrs["source"] == attrs["destination"]:
            raise serializers.ValidationError("Source and destination cannot be the same node.")
        return attrs


class ShortestRouteRequestSerializer(serializers.Serializer):
    source = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)
    destination = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)

    def validate(self, attrs: dict) -> dict:
        source_name = attrs["source"]
        destination_name = attrs["destination"]

        missing = [
            name
            for name in {source_name, destination_name}
            if not Node.objects.filter(name=name).exists()
        ]
        if missing:
            raise serializers.ValidationError(
                f"Node(s) not found: {', '.join(sorted(missing))}"
            )
        return attrs


class RouteHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RouteHistory
        fields = [
            "id",
            "source",
            "destination",
            "total_latency",
            "path",
            "created_at",
        ]
