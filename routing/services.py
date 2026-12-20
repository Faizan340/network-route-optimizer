import heapq


def find_shortest_path(edges, source, destination):
    """Find the lowest-latency route using Dijkstra's algorithm.

    edges: iterable of (source_name, destination_name, latency) for directed links
           with positive latency.
    Returns (total_latency, path) if a route exists, otherwise None.
    """
    if source == destination:
        return 0.0, [source]

    # 1. Build the graph: each node -> list of (neighbor, latency)
    graph = {}
    for src, dst, latency in edges:
        graph.setdefault(src, []).append((dst, float(latency)))

    # 2. Min-heap of (total_latency_so_far, current_node, path_so_far)
    heap = [(0.0, source, [source])]
    visited = set()

    while heap:
        # 3. Always take the cheapest route found so far
        cost, node, path = heapq.heappop(heap)

        if node == destination:
            return round(cost, 6), path

        if node in visited:  # already reached this node by a cheaper route
            continue
        visited.add(node)

        # 4. Try going one step further to each neighbor
        for neighbor, latency in graph.get(node, []):
            if neighbor not in visited:
                heapq.heappush(heap, (cost + latency, neighbor, path + [neighbor]))

    return None  # destination never reached
