"""Core algorithms for Vaigai Parcel Service (VPS) - Task 1.

Only the Python standard library is used. Every function documents its
time and space complexity; COMPLEXITY.md explains them in more detail and
bench.py measures them.

Notation: V = number of towns, E = number of roads, n = number of items.
"""

import heapq
from collections import defaultdict


class NoRouteError(ValueError):
    """Raised when two towns exist but no road connects them."""


# --------------------------------------------------------------------------
# Graph and shortest route
# --------------------------------------------------------------------------
def build_graph(edges):
    """Build an undirected weighted graph from (town_a, town_b, km) tuples.

    Returns a dict like {"Karur": {"Namakkal": 50, ...}, ...}.
    If the same road appears twice, the shorter distance is kept.

    Time: O(E). Space: O(V + E).
    """
    graph = defaultdict(dict)
    for town_a, town_b, km in edges:
        if km < 0:
            raise ValueError(f"negative distance for {town_a}-{town_b}: {km}")
        if town_a == town_b:
            raise ValueError(f"road from a town to itself: {town_a}")
        best = min(km, graph[town_a].get(town_b, km))
        graph[town_a][town_b] = best
        graph[town_b][town_a] = best
    return dict(graph)


def dijkstra(graph, source, target=None):
    """Shortest distance from `source` to every reachable town.

    Uses a binary heap (heapq). Distances must be non-negative.
    If `target` is given the search stops as soon as it is settled.
    Returns (dist, prev): `dist[town]` is the km from source and
    `prev[town]` is the town visited just before it on the best route.

    Time: O((V + E) log V). Space: O(V).
    """
    if source not in graph:
        raise KeyError(f"unknown town: {source}")
    dist = {source: 0}
    prev = {}
    heap = [(0, source)]
    done = set()
    while heap:
        d, town = heapq.heappop(heap)
        if town in done:  # stale heap entry (lazy deletion)
            continue
        done.add(town)
        if town == target:
            break
        for neighbour, km in graph[town].items():
            new_d = d + km
            if new_d < dist.get(neighbour, float("inf")):
                dist[neighbour] = new_d
                prev[neighbour] = town
                heapq.heappush(heap, (new_d, neighbour))
    return dist, prev


def shortest_route(graph, source, target):
    """Return (total_km, [town, town, ...]) for the shortest van route.

    Raises KeyError for an unknown town and NoRouteError if unreachable.
    Time: O((V + E) log V). Space: O(V).
    """
    if target not in graph:
        raise KeyError(f"unknown town: {target}")
    dist, prev = dijkstra(graph, source, target)
    if target not in dist:
        raise NoRouteError(f"no road route from {source} to {target}")
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return dist[target], path


# --------------------------------------------------------------------------
# Duplicates (repeated parcel numbers)
# --------------------------------------------------------------------------
def find_duplicates(items):
    """Return the values that repeat, in order of their 2nd appearance.

    Uses a hash set. Time: O(n) average. Space: O(n).
    """
    seen = set()
    repeated = []
    reported = set()
    for item in items:
        if item in seen:
            if item not in reported:
                repeated.append(item)
                reported.add(item)
        else:
            seen.add(item)
    return repeated


def find_duplicates_naive(items):
    """Slow version that compares every pair - kept for bench.py only.

    Time: O(n^2). Space: O(1) extra (besides the result).
    """
    repeated = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j] and items[i] not in repeated:
                repeated.append(items[i])
    return repeated


# --------------------------------------------------------------------------
# Searching
# --------------------------------------------------------------------------
def linear_search(items, target):
    """Index of `target` or -1. Time: O(n). Space: O(1)."""
    for index, item in enumerate(items):
        if item == target:
            return index
    return -1


def binary_search(sorted_items, target):
    """Index of `target` in an ascending list, or -1.

    Time: O(log n). Space: O(1). The list MUST already be sorted.
    """
    low, high = 0, len(sorted_items) - 1
    while low <= high:
        mid = (low + high) // 2
        value = sorted_items[mid]
        if value == target:
            return mid
        if value < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1


# --------------------------------------------------------------------------
# Sorting
# --------------------------------------------------------------------------
def merge_sort(items, key=None):
    """Stable merge sort. Returns a NEW sorted list.

    Time: O(n log n) in every case. Space: O(n).
    """
    if key is None:
        def key(x):
            return x
    if len(items) <= 1:
        return list(items)
    middle = len(items) // 2
    left = merge_sort(items[:middle], key)
    right = merge_sort(items[middle:], key)
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):  # strict '<' keeps the sort stable
            merged.append(right[j])
            j += 1
        else:
            merged.append(left[i])
            i += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def bubble_sort(items):
    """Simple sort kept for bench.py comparison. Returns a NEW list.

    Time: O(n^2) worst/average, O(n) best (already sorted). Space: O(n) copy.
    """
    data = list(items)
    for end in range(len(data) - 1, 0, -1):
        swapped = False
        for i in range(end):
            if data[i] > data[i + 1]:
                data[i], data[i + 1] = data[i + 1], data[i]
                swapped = True
        if not swapped:
            break
    return data


# --------------------------------------------------------------------------
# Selection and grouping
# --------------------------------------------------------------------------
def top_k(items, k, key=None):
    """The k largest items, biggest first (e.g. the 5 heaviest parcels).

    Time: O(n log k). Space: O(k).
    """
    if k <= 0:
        return []
    return heapq.nlargest(k, items, key=key)


def group_by(items, key):
    """Group items into {key(item): [items...]} keeping input order.

    Time: O(n). Space: O(n).
    """
    groups = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return dict(groups)
