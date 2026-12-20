from routing.services import find_shortest_path


def test_multi_hop_beats_expensive_direct_edge():
    edges = [
        ("ServerA", "ServerB", 10.0),
        ("ServerB", "ServerD", 13.4),
        ("ServerA", "ServerD", 50.0),
    ]
    result = find_shortest_path(edges, "ServerA", "ServerD")
    assert result == (23.4, ["ServerA", "ServerB", "ServerD"])


def test_direct_edge_beats_multi_hop():
    edges = [
        ("ServerA", "ServerB", 10.0),
        ("ServerB", "ServerD", 13.4),
        ("ServerA", "ServerD", 10.4),
    ]
    result = find_shortest_path(edges, "ServerA", "ServerD")
    assert result == (10.4, ["ServerA", "ServerD"])


def test_directed_edge_not_traversable_in_reverse():
    edges = [("ServerA", "ServerB", 12.5)]
    assert find_shortest_path(edges, "ServerA", "ServerB") == (12.5, ["ServerA", "ServerB"])
    assert find_shortest_path(edges, "ServerB", "ServerA") is None


def test_handles_cycles_without_infinite_loop():
    edges = [
        ("A", "B", 2.0),
        ("B", "A", 2.0),
        ("B", "C", 3.0),
    ]
    assert find_shortest_path(edges, "A", "C") == (5.0, ["A", "B", "C"])
    assert find_shortest_path(edges, "C", "A") is None


def test_same_source_and_destination():
    edges = [("ServerA", "ServerB", 5.0)]
    assert find_shortest_path(edges, "ServerA", "ServerA") == (0.0, ["ServerA"])


def test_disconnected_graph_returns_none():
    edges = [("A", "B", 1.0), ("C", "D", 1.0)]
    assert find_shortest_path(edges, "A", "D") is None
