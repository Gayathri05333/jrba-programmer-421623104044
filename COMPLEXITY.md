# COMPLEXITY.md - Time and space analysis (Task 1)

Notation: **V** = towns, **E** = roads, **n** = number of items (parcels / ids).
All functions are in `algorithms.py`. Timings come from `python bench.py`.

## 1. Summary table

| Function | Purpose in VPS | Time | Space | Why |
|----------|----------------|------|-------|-----|
| `build_graph` | Turn roads.csv rows into a graph | O(E) | O(V + E) | One pass over the roads; dict inserts are O(1) |
| `dijkstra` | Shortest km to every town | O((V + E) log V) | O(V) | Each road may push once to a heap (log V per push/pop) |
| `shortest_route` | Route between two towns | O((V + E) log V) | O(V) | Dijkstra with early stop + walking `prev` back (O(V)) |
| `find_duplicates` | Repeated parcel numbers | O(n) | O(n) | One pass, hash set lookups are O(1) on average |
| `find_duplicates_naive` | Slow comparison only | O(n^2) | O(1) extra | Compares every pair |
| `linear_search` | Find a parcel in unsorted list | O(n) | O(1) | May check every item |
| `binary_search` | Find a parcel in sorted list | O(log n) | O(1) | Halves the range each step |
| `merge_sort` | Sort parcels (stable) | O(n log n) | O(n) | log n levels of splitting, n work per level |
| `bubble_sort` | Slow comparison only | O(n^2) (best O(n)) | O(n) copy | Nested loops of swaps |
| `top_k` | k heaviest parcels | O(n log k) | O(k) | Heap of size k |
| `group_by` | Group parcels by customer | O(n) | O(n) | One pass |

## 2. Why these choices for VPS

* **Shortest route.** Roads have different lengths, so breadth-first search
  is wrong. Dijkstra is correct for non-negative distances. `build_graph`
  rejects negative distances because Dijkstra would give wrong answers.
  VPS has only 12 towns, but the same code scales to thousands.
* **Repeated parcel numbers.** The bookings file is messy and often has the
  same parcel number twice. A set finds repeats in one pass instead of
  comparing every pair.
* **Binary search** needs sorted data. If we search only once, sorting first
  (O(n log n)) costs more than one linear search (O(n)). Binary search pays
  off only when we search many times.
* **Merge sort** is stable: parcels with equal weights stay in booking order.
  In real code Python's built-in `sorted()` (Timsort, O(n log n)) is faster;
  merge sort is written by hand to show the algorithm.

## 3. Worked example: Dijkstra from Tiruchirappalli to Ariyalur
1. Start: Tiruchirappalli = 0 km.
2. Settle neighbours: Lalgudi 30, Musiri 38, Thuraiyur 48, Pudukkottai 55,
   Perambalur 55, Thanjavur 56, Karur 80.
3. Settling Lalgudi (30) gives Ariyalur 30 + 45 = **75**.
4. Perambalur (55) would give 55 + 35 = 90, which is longer, so 75 stays.
5. Result: Tiruchirappalli -> Lalgudi -> Ariyalur, **75 km**.

## 4. Benchmark results
Measured with `python bench.py` (best of 3, milliseconds). Your computer will
give different numbers; look at the **growth** when n doubles.

| Algorithm | n=500 | n=1000 | n=2000 | Growth when n doubles |
|-----------|------:|-------:|-------:|-----------------------|
| Duplicates naive O(n^2) | 3.108 | 11.981 | 57.349 | about 4x (quadratic) |
| Duplicates set O(n) | 0.023 | 0.049 | 0.144 | about 2x (linear) |
| Bubble sort O(n^2) | 5.127 | 23.746 | 103.028 | about 4x |
| Merge sort O(n log n) | 0.504 | 1.151 | 2.509 | a little over 2x |
| Built-in sorted | 0.023 | 0.056 | 0.139 | a little over 2x (C code, much faster) |
| Linear search x200 | 1.827 | 3.938 | 8.141 | about 2x |
| Binary search x200 | 0.087 | 0.086 | 0.092 | almost flat (log n) |

| Dijkstra | V=200 | V=400 | V=800 |
|----------|------:|------:|------:|
| full graph (ms) | 0.214 | 0.476 | 0.972 |

**Conclusion.** The measured growth matches the theory: quadratic code
becomes about 4 times slower each time the input doubles, while the
O(n), O(n log n) and O(log n) versions stay fast.
