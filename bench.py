"""Benchmarks for the VPS algorithms (supports COMPLEXITY.md).

Run:  python bench.py
Each test doubles the input size so you can SEE the growth:
  O(n^2) code takes about 4x longer when n doubles,
  O(n log n) about 2x, O(n) about 2x, O(log n) barely changes.
"""

import random
import time

import algorithms

SIZES = (500, 1000, 2000)
REPEAT = 3  # best-of-3 reduces timing noise


def best_time(func, *args):
    """Smallest wall-clock time in milliseconds over REPEAT runs."""
    best = float("inf")
    for _ in range(REPEAT):
        start = time.perf_counter()
        func(*args)
        best = min(best, time.perf_counter() - start)
    return best * 1000


def make_ids(n):
    """n parcel numbers where roughly 1 in 10 is a repeat."""
    rng = random.Random(42)
    return [f"VPS{rng.randrange(int(n * 0.9) + 1)}" for _ in range(n)]


def make_numbers(n):
    rng = random.Random(42)
    return [rng.randrange(10 * n) for _ in range(n)]


def make_graph(n_towns):
    """A connected ring of towns plus random shortcut roads."""
    rng = random.Random(42)
    edges = [(f"T{i}", f"T{(i + 1) % n_towns}", rng.randint(5, 60))
             for i in range(n_towns)]
    edges += [(f"T{rng.randrange(n_towns)}", f"T{rng.randrange(n_towns)}",
               rng.randint(5, 90)) for _ in range(n_towns * 2)]
    edges = [e for e in edges if e[0] != e[1]]
    return algorithms.build_graph(edges)


def row(label, times):
    cells = "".join(f"{t:>12.3f}" for t in times)
    print(f"{label:<34}{cells}")


def main():
    print("Time in milliseconds (best of 3)\n")
    print(f"{'Task / algorithm':<34}" + "".join(f"{'n=' + str(n):>12}" for n in SIZES))
    print("-" * (34 + 12 * len(SIZES)))

    row("Duplicates: naive  O(n^2)",
        [best_time(algorithms.find_duplicates_naive, make_ids(n)) for n in SIZES])
    row("Duplicates: set    O(n)",
        [best_time(algorithms.find_duplicates, make_ids(n)) for n in SIZES])

    row("Sort: bubble       O(n^2)",
        [best_time(algorithms.bubble_sort, make_numbers(n)) for n in SIZES])
    row("Sort: merge        O(n log n)",
        [best_time(algorithms.merge_sort, make_numbers(n)) for n in SIZES])
    row("Sort: built-in     O(n log n)",
        [best_time(sorted, make_numbers(n)) for n in SIZES])

    # Search for a missing value (worst case) 200 times so it is measurable.
    def many(search, data, target):
        for _ in range(200):
            search(data, target)

    sorted_data = {n: sorted(make_numbers(n)) for n in SIZES}
    row("Search x200: linear O(n)",
        [best_time(many, algorithms.linear_search, sorted_data[n], -1) for n in SIZES])
    row("Search x200: binary O(log n)",
        [best_time(many, algorithms.binary_search, sorted_data[n], -1) for n in SIZES])

    graph_sizes = (200, 400, 800)
    print("\nShortest route (Dijkstra) on bigger road networks")
    print(f"{'Task / algorithm':<34}" + "".join(f"{'V=' + str(n):>12}" for n in graph_sizes))
    print("-" * (34 + 12 * len(graph_sizes)))
    graphs = {n: make_graph(n) for n in graph_sizes}
    row("Dijkstra full graph O((V+E)logV)",
        [best_time(algorithms.dijkstra, graphs[n], "T0") for n in graph_sizes])


if __name__ == "__main__":
    main()
