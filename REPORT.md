# Courier Planning System — Capstone Report

## Phase 1 · Problem design

The courier begins at one depot with a weight-limited box. Parcels have an ID, destination, weight, delivery deadline, and priority value. A road map is a weighted adjacency list: nodes are the depot or delivery points; edges are road links with non-negative distance in kilometres. The objective is to choose a high-priority feasible load, then visit all selected destinations and return to the depot.

**Flow:** parcel records → merge-sort by deadline/priority → 0/1 knapsack selects the load → Dijkstra supplies shortest road legs → nearest-neighbor TSP approximation orders selected stops → route and timings are printed.

## Phase 2 · Prioritize and pack

Merge sort runs in O(n log n). The stable key is `(deadline_hour, -priority, id)`. The 0/1 knapsack table has one row per parcel and one column per capacity value from 0 to W. Its recurrence compares skipping a parcel with taking it plus the best solution at the remaining capacity. It runs in O(nW) time and O(nW) memory. Backtracking the table gives the chosen parcel IDs; deadlines influence presentation order, while priority is the packing value.

## Phase 3 · Road graph and route

Dijkstra finds an individual shortest path between two locations and reconstructs its road sequence. Nearest-neighbor chooses the closest unvisited delivery point at each step and finally returns to the depot. This TSP approximation is easy to explain and much faster than checking every possible tour, but it does not guarantee the globally shortest tour. The program prints every expanded road leg and the sum of leg distances.

## Phase 4 · Performance study

Run `python courier_planner.py --benchmark` to create `benchmark_results.csv` and `benchmark_chart.svg`. The benchmark uses generated connected road networks and parcel counts 8, 16, 32, 48, 64, and 80; capacity grows with parcel count. It reports sorting, DP, and route time separately. These are single-run observations, not hardware-independent guarantees. Sorting should grow close to n log n; DP depends on both parcel count and capacity (here both scale with n); route work grows with the number of selected stops and graph size. For a fair report, run the benchmark several times on the same computer and compare averages.

## Phase 5 · Demonstration and interpretation

Run `python courier_planner.py` for the Riverside sample. The trace shows sorted parcels, the DP-selected load and total priority, each shortest-path leg, the approximate tour, and step timings. The included data selects parcels under a 15 kg limit, visits their destinations, and returns to DEPOT. Exact totals are printed by the program and can differ if the input JSON changes.

### Correctness checks performed

- The sample route is checked by running each displayed leg through Dijkstra; the tour distance is the sum of those shortest-leg distances.
- The selected load is reconstructed from the DP table and never exceeds the stated weight capacity.
- The benchmark exercises increasing parcel and graph sizes and saves machine-readable results alongside a chart.

### Future improvements

Use a heap-based Dijkstra for larger maps, add repeated benchmark trials with averages, consider 2-opt route refinement, and model travel times/deadline feasibility and box volume as well as weight.
