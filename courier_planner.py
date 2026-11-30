"""Educational courier planner: merge sort, 0/1 knapsack, Dijkstra and NN-TSP."""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any


def merge_sort_parcels(parcels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Stable O(n log n) ordering: earlier deadline, higher priority, then ID."""
    if len(parcels) < 2:
        return parcels[:]
    middle = len(parcels) // 2
    left, right = merge_sort_parcels(parcels[:middle]), merge_sort_parcels(parcels[middle:])
    result: list[dict[str, Any]] = []
    i = j = 0
    key = lambda p: (p["deadline_hour"], -p["priority"], p["id"])
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    return result + left[i:] + right[j:]


def knapsack(parcels: list[dict[str, Any]], capacity: int) -> tuple[list[dict[str, Any]], int, list[list[int]]]:
    """0/1 DP maximizes delivered priority within weight capacity; ties favor lighter load."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, parcel in enumerate(parcels, 1):
        weight, value = parcel["weight_kg"], parcel["priority"]
        for cap in range(capacity + 1):
            dp[i][cap] = dp[i - 1][cap]
            if weight <= cap:
                dp[i][cap] = max(dp[i][cap], dp[i - 1][cap - weight] + value)
    chosen: list[dict[str, Any]] = []
    cap = capacity
    for i in range(n, 0, -1):
        if dp[i][cap] != dp[i - 1][cap]:
            chosen.append(parcels[i - 1]); cap -= parcels[i - 1]["weight_kg"]
    chosen.reverse()
    return chosen, dp[n][capacity], dp


def dijkstra(graph: dict[str, dict[str, float]], start: str) -> tuple[dict[str, float], dict[str, str | None]]:
    """Simple O(V^2 + E) Dijkstra, suitable for a readable small city graph."""
    if start not in graph:
        raise ValueError(f"Unknown graph node: {start}")
    distances = {node: float("inf") for node in graph}
    previous: dict[str, str | None] = {node: None for node in graph}
    distances[start] = 0.0
    remaining = set(graph)
    while remaining:
        current = min(remaining, key=lambda node: distances[node])
        remaining.remove(current)
        if distances[current] == float("inf"):
            break
        for neighbor, length in graph[current].items():
            if length < 0:
                raise ValueError("Dijkstra requires non-negative road lengths")
            candidate = distances[current] + length
            if candidate < distances[neighbor]:
                distances[neighbor], previous[neighbor] = candidate, current
    return distances, previous


def shortest_path(graph: dict[str, dict[str, float]], start: str, end: str) -> tuple[list[str], float]:
    distances, previous = dijkstra(graph, start)
    if end not in graph or distances[end] == float("inf"):
        raise ValueError(f"No road path from {start} to {end}")
    path, node = [], end
    while node is not None:
        path.append(node)
        if node == start:
            break
        node = previous[node]
    if path[-1] != start:
        raise ValueError(f"No road path from {start} to {end}")
    return list(reversed(path)), distances[end]


def nearest_neighbor_route(graph: dict[str, dict[str, float]], depot: str, stops: list[str]) -> tuple[list[str], float]:
    """TSP approximation: nearest unvisited stop by Dijkstra distance, then return."""
    if len(set(stops)) != len(stops):
        raise ValueError("Delivery point IDs must be unique")
    current, unvisited, route, total = depot, set(stops) - {depot}, [depot], 0.0
    while unvisited:
        options = []
        for stop in unvisited:
            path, distance = shortest_path(graph, current, stop)
            options.append((distance, stop, path))
        distance, stop, path = min(options, key=lambda item: (item[0], item[1]))
        route.extend(path[1:]); total += distance
        current = stop; unvisited.remove(stop)
    if current != depot:
        path, distance = shortest_path(graph, current, depot)
        route.extend(path[1:]); total += distance
    return route, total


def validate(data: dict[str, Any]) -> None:
    graph = data["graph"]
    if data["capacity_kg"] < 0:
        raise ValueError("Capacity must be non-negative")
    if data["depot"] not in graph:
        raise ValueError("Depot must be a graph node")
    for node, edges in graph.items():
        for neighbor, length in edges.items():
            if neighbor not in graph or length < 0:
                raise ValueError(f"Invalid road {node} -> {neighbor}")
    ids = set()
    for parcel in data["parcels"]:
        if parcel["id"] in ids or parcel["delivery_point"] not in graph:
            raise ValueError("Parcel IDs must be unique and delivery points must be graph nodes")
        if parcel["weight_kg"] <= 0 or parcel["priority"] < 0:
            raise ValueError("Parcel weight must be positive and priority non-negative")
        ids.add(parcel["id"])


def plan(data: dict[str, Any]) -> dict[str, Any]:
    validate(data)
    started = time.perf_counter(); ordered = merge_sort_parcels(data["parcels"]); sort_s = time.perf_counter() - started
    started = time.perf_counter(); selected, score, dp = knapsack(ordered, data["capacity_kg"]); pack_s = time.perf_counter() - started
    stops = sorted({p["delivery_point"] for p in selected} - {data["depot"]})
    started = time.perf_counter()
    route, route_km = nearest_neighbor_route(data["graph"], data["depot"], stops)
    route_s = time.perf_counter() - started
    legs = []
    for a, b in zip(route, route[1:]):
        path, distance = shortest_path(data["graph"], a, b)
        legs.append({"from": a, "to": b, "path": path, "km": distance})
    return {"ordered": ordered, "selected": selected, "score": score, "dp": dp,
            "route": route, "route_km": route_km, "legs": legs,
            "timings": {"sort_ms": sort_s * 1000, "knapsack_ms": pack_s * 1000, "route_ms": route_s * 1000}}


def synthetic_dataset(size: int, seed: int = 42) -> dict[str, Any]:
    rng = random.Random(seed + size)
    graph = {"DEPOT": {}}
    # A connected ring with short random chords provides varied alternative roads.
    nodes = ["DEPOT"] + [f"P{i:03d}" for i in range(size)]
    for i, node in enumerate(nodes): graph[node] = {}
    for i in range(len(nodes)):
        a, b = nodes[i], nodes[(i + 1) % len(nodes)]
        w = rng.randint(2, 15); graph[a][b] = float(w); graph[b][a] = float(w)
    for i in range(len(nodes)):
        j = (i + rng.randint(2, max(2, min(8, len(nodes) - 1)))) % len(nodes)
        if i != j:
            a, b = nodes[i], nodes[j]
            w = float(rng.randint(3, 20)); graph[a][b] = min(w, graph[a].get(b, w)); graph[b][a] = graph[a][b]
    parcels = [{"id": f"B{i:04d}", "delivery_point": nodes[rng.randint(1, size)],
                "weight_kg": rng.randint(1, 10), "priority": rng.randint(1, 10),
                "deadline_hour": rng.randint(9, 18)} for i in range(size)]
    return {"name": f"Generated {size} parcels", "depot": "DEPOT", "capacity_kg": max(1, size * 4),
            "parcels": parcels, "graph": graph}


def run_benchmark(sizes: list[int]) -> list[dict[str, Any]]:
    rows = []
    for size in sizes:
        data = synthetic_dataset(size)
        # Capacity scales with size to keep selected-stop counts useful while DP remains manageable.
        data["capacity_kg"] = max(1, size * 4)
        result = plan(data)
        rows.append({"parcels": size, "road_nodes": len(data["graph"]), "sort_ms": result["timings"]["sort_ms"],
                     "knapsack_ms": result["timings"]["knapsack_ms"], "route_ms": result["timings"]["route_ms"],
                     "route_km": round(result["route_km"], 2), "selected": len(result["selected"])})
    return rows


def write_chart(rows: list[dict[str, Any]], path: Path) -> None:
    width, height, pad = 760, 390, 58
    max_y = max(1.0, max(max(r["sort_ms"], r["knapsack_ms"], r["route_ms"]) for r in rows) * 1.15)
    plot_w, plot_h = width - 2 * pad, height - 2 * pad
    x = lambda i: pad + (plot_w * i / max(1, len(rows) - 1))
    y = lambda value: height - pad - plot_h * value / max_y
    colors = {"sort_ms": "#20b889", "knapsack_ms": "#e8a647", "route_ms": "#7183f5"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="#101721"/>',
             '<text x="58" y="32" fill="#edf3fa" font-family="Arial" font-size="18">Prototype step times (single runs)</text>']
    for tick in range(5):
        val = max_y * tick / 4; yy = y(val)
        parts.append(f'<line x1="{pad}" y1="{yy:.1f}" x2="{width-pad}" y2="{yy:.1f}" stroke="#273342"/>')
        parts.append(f'<text x="8" y="{yy+4:.1f}" fill="#9eacbc" font-family="Arial" font-size="11">{val:.1f} ms</text>')
    for key, color in colors.items():
        points = " ".join(f"{x(i):.1f},{y(r[key]):.1f}" for i, r in enumerate(rows))
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{points}"/>')
        for i, r in enumerate(rows): parts.append(f'<circle cx="{x(i):.1f}" cy="{y(r[key]):.1f}" r="4" fill="{color}"/>')
    for i, row in enumerate(rows):
        parts.append(f'<text x="{x(i)-12:.1f}" y="{height-27}" fill="#c5d0dd" font-family="Arial" font-size="12">{row["parcels"]}</text>')
    for i, (key, color) in enumerate(colors.items()):
        parts.append(f'<circle cx="{width-240+i*72}" cy="{height-20}" r="4" fill="{color}"/><text x="{width-231+i*72}" y="{height-16}" fill="#c5d0dd" font-family="Arial" font-size="11">{key.replace("_ms", "")}</text>')
    parts.append('<text x="330" y="382" fill="#9eacbc" font-family="Arial" font-size="12">Parcel count (capacity scales with count)</text></svg>')
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan a courier trip from JSON parcel and road data.")
    parser.add_argument("--data", type=Path, help="Input JSON; defaults to sample_data.json beside this file")
    parser.add_argument("--benchmark", action="store_true", help="Run the included scaling study and write CSV/SVG evidence")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.benchmark:
        rows = run_benchmark([8, 16, 32, 48, 64, 80])
        import csv
        with (root / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
        write_chart(rows, root / "benchmark_chart.svg")
        print("Benchmark results (milliseconds; single run, timings vary by computer):")
        for row in rows: print(f"  {row['parcels']:>3} parcels | sort {row['sort_ms']:.3f} | DP {row['knapsack_ms']:.3f} | route {row['route_ms']:.3f} | {row['route_km']:.1f} km")
        print(f"Saved {root / 'benchmark_results.csv'} and {root / 'benchmark_chart.svg'}")
        return
    data_path = args.data or root / "sample_data.json"
    data = json.loads(data_path.read_text(encoding="utf-8"))
    result = plan(data)
    print(f"\nCOURIER PLAN - {data.get('name', data_path.stem)}")
    print(f"Depot: {data['depot']} | Box capacity: {data['capacity_kg']} kg")
    print("\nPHASE 2 - Priority sorting (deadline, priority, parcel ID)")
    for p in result["ordered"]: print(f"  {p['id']:>4}  due {p['deadline_hour']:02d}:00  priority {p['priority']}  {p['weight_kg']} kg  -> {p['delivery_point']}")
    print("\n0/1 KNAPSACK PACKING")
    for p in result["selected"]: print(f"  [x] {p['id']} -> {p['delivery_point']} ({p['weight_kg']} kg, priority {p['priority']})")
    print(f"  Load {sum(p['weight_kg'] for p in result['selected'])}/{data['capacity_kg']} kg | total priority {result['score']}")
    print("\nPHASE 3 - Dijkstra shortest-path legs + nearest-neighbor route")
    for leg in result["legs"]: print(f"  {' -> '.join(leg['path'])}  ({leg['km']:.1f} km)")
    print(f"  Route: {' -> '.join(result['route'])} | Total: {result['route_km']:.1f} km")
    print("\nPHASE 4 - Step times (single run; milliseconds)")
    for label, value in result["timings"].items(): print(f"  {label.replace('_', ' ')}: {value:.3f}")
    print("  For multi-size timings run: python courier_planner.py --benchmark")


if __name__ == "__main__":
    main()
