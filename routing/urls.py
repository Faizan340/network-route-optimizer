from django.urls import re_path

from .views import (
    EdgeDeleteView,
    EdgeListCreateView,
    NodeDeleteView,
    NodeListCreateView,
    RouteHistoryView,
    ShortestRouteView,
)

urlpatterns = [
    re_path(r"^nodes/?$", NodeListCreateView.as_view(), name="node-list-create"),
    re_path(r"^nodes/(?P<node_id>\d+)/?$", NodeDeleteView.as_view(), name="node-delete"),
    re_path(r"^edges/?$", EdgeListCreateView.as_view(), name="edge-list-create"),
    re_path(r"^edges/(?P<edge_id>\d+)/?$", EdgeDeleteView.as_view(), name="edge-delete"),
    re_path(r"^routes/shortest/?$", ShortestRouteView.as_view(), name="route-shortest"),
    re_path(r"^routes/history/?$", RouteHistoryView.as_view(), name="route-history"),
]
