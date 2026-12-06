"""Run and validate the BFS, Dijkstra and A* benchmark."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
import statistics
import time
import tracemalloc

from pathfinding import ALGORITHMS, Grid, SearchResult
from pathfinding_maps import (
    DEFAULT_MAPS, DENSITIES, ROOT, SIZES, MapCase, load_maps, reference_distance, verify_path,
)

TIME_REPEATS = 5
MEMORY_REPEATS = 3


def check_result(grid: Grid, result: SearchResult, expected: int) -> None:
    verify_path(grid, result.path, expected)
    if not len(result.path) <= result.expanded <= sum(row.count(".") for row in grid.rows):
        raise ValueError("Invalid expansion count")


def measure_time(
    cases: list[MapCase], expected: dict[str, int],
) -> list[dict]:
    measurements = []
    orders = tuple(permutations(ALGORITHMS))
    for map_index, case in enumerate(cases):
        for run in range(TIME_REPEATS):
            for algorithm in orders[(map_index + run) % len(orders)]:
                search = ALGORITHMS[algorithm]
                started = time.perf_counter()
                result = search(case.grid)
                elapsed = time.perf_counter() - started
                check_result(case.grid, result, expected[case.identifier])
                measurements.append({
                    "map_id": case.identifier, "size": case.size, "obstacle_pct": case.density,
                    "algorithm": algorithm, "run": run + 1, "elapsed_us": elapsed * 1_000_000,
                    "expanded": result.expanded, "distance": result.distance,
                })
    return measurements


def measure_memory(cases: list[MapCase], expected: dict[str, int]) -> list[dict]:
    measurements = []
    for case in cases:
        for algorithm, search in ALGORITHMS.items():
            for run in range(1, MEMORY_REPEATS + 1):
                tracemalloc.start(1)
                try:
                    result = search(case.grid)
                    _, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                check_result(case.grid, result, expected[case.identifier])
                measurements.append({
                    "map_id": case.identifier, "size": case.size, "obstacle_pct": case.density,
                    "algorithm": algorithm, "run": run, "peak_bytes": peak,
                    "expanded": result.expanded, "distance": result.distance,
                })
    return measurements


def summarize(cases: list[MapCase], timed: list[dict], memory: list[dict]) -> list[dict]:
    time_by_map: dict[tuple[str, str], list[dict]] = {}
    memory_by_map: dict[tuple[str, str], list[dict]] = {}
    for record in timed:
        time_by_map.setdefault((record["map_id"], record["algorithm"]), []).append(record)
    for record in memory:
        memory_by_map.setdefault((record["map_id"], record["algorithm"]), []).append(record)

    summaries = []
    for size in SIZES:
        for density in DENSITIES:
            condition = [case for case in cases if (case.size, case.density) == (size, density)]
            for algorithm in ALGORITHMS:
                keys = [(case.identifier, algorithm) for case in condition]
                times = [
                    statistics.median(row["elapsed_us"] for row in time_by_map[key])
                    for key in keys
                ]
                peaks = [
                    statistics.median(row["peak_bytes"] for row in memory_by_map[key])
                    for key in keys
                ]
                summaries.append({
                    "size": size, "obstacle_pct": density, "algorithm": algorithm,
                    "maps": len(condition), "time_median_us": statistics.median(times),
                    "time_min_us": min(times), "time_max_us": max(times),
                    "expanded_median": statistics.median(time_by_map[key][0]["expanded"] for key in keys),
                    "peak_median_kib": statistics.median(peaks) / 1024,
                    "distance_median": statistics.median(time_by_map[key][0]["distance"] for key in keys),
                })
    return summaries


def write_csv(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def benchmark(maps: Path, output: Path) -> None:
    if tracemalloc.is_tracing():
        raise RuntimeError("Disable PYTHONTRACEMALLOC or -X tracemalloc before timing")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cases = load_maps(maps)
    expected = {}
    for case in cases:
        distance = reference_distance(case.grid)
        if distance is None:
            raise ValueError(f"Unreachable goal in {case.identifier}")
        expected[case.identifier] = distance

    # Warm up each implementation before collecting any samples.
    for search in ALGORITHMS.values():
        search(cases[0].grid)
    timed = measure_time(cases, expected)
    memory = measure_memory(cases, expected)
    summaries = summarize(cases, timed, memory)

    cpu = "unreported"
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "model name":
                cpu = value.strip()
                break
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "timings.csv", timed)
    write_csv(output / "memory.csv", memory)
    write_csv(output / "summary.csv", summaries)
    metadata = {
        "started_utc": started,
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "os": platform.system(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "cpu": cpu,
        "maps_sha256": sha256(maps.read_bytes()).hexdigest(),
        "map_count": len(cases),
        "time_runs_per_map_algorithm": TIME_REPEATS,
        "memory_runs_per_map_algorithm": MEMORY_REPEATS,
        "timed_runs": len(timed),
        "memory_runs": len(memory),
    }
    (output / "environment.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8",
    )
    print(f"Validated {len(cases)} connected maps against the reference distance.")
    print(f"Validated paths from {len(timed):,} timed and {len(memory):,} memory runs.")
    print(f"Wrote timings.csv, memory.csv, summary.csv and environment.json to {output}")


def demo(maps: Path, identifier: str) -> None:
    cases = {case.identifier: case for case in load_maps(maps)}
    if identifier not in cases:
        raise ValueError(f"Unknown map: {identifier}")
    case = cases[identifier]
    expected = reference_distance(case.grid)
    if expected is None:
        raise ValueError(f"Unreachable goal in {identifier}")
    print(f"Map {identifier} | {case.size} x {case.size} | obstacles {case.density}%")
    print(f"Start {case.grid.start} -> Goal {case.grid.goal}")
    print(f"{'Algorithm':<12} {'Distance':>8} {'Expanded':>8} {'Path valid':>12}")
    for algorithm, search in ALGORITHMS.items():
        result = search(case.grid)
        check_result(case.grid, result, expected)
        print(f"{algorithm:<12} {result.distance:>8} {result.expanded:>8} {'yes':>12}")
    print(f"Reference distance (reverse wavefront): {expected}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maps", type=Path, default=DEFAULT_MAPS)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "reproduced")
    parser.add_argument("--demo", metavar="MAP_ID", help="Validate and display one map instead")
    args = parser.parse_args()
    if args.demo:
        demo(args.maps, args.demo)
    else:
        benchmark(args.maps, args.output)


if __name__ == "__main__":
    main()
