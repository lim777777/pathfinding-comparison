"""Generate and load the benchmark's fixed input grids."""

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
import json
from pathlib import Path
from random import Random

from pathfinding import Cell, Grid

SEED = 20261206
SIZES = (20, 50, 100)
DENSITIES = (10, 20, 30)
MAPS_PER_CONDITION = 10
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAPS = ROOT / "data" / "maps.jsonl"


@dataclass(frozen=True, slots=True)
class MapCase:
    identifier: str
    size: int
    density: int
    index: int
    draws: int
    grid: Grid


def reference_distance(grid: Grid) -> int | None:
    """Compute distance by wavefront layers, starting from the goal."""
    open_cells = {
        (row, col)
        for row, line in enumerate(grid.rows)
        for col, value in enumerate(line)
        if value == "."
    }
    frontier = {grid.goal}
    open_cells.remove(grid.goal)
    distance = 0
    while frontier:
        if grid.start in frontier:
            return distance
        next_layer = {
            neighbor
            for row, col in frontier
            for neighbor in ((row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1))
            if neighbor in open_cells
        }
        open_cells.difference_update(next_layer)
        frontier = next_layer
        distance += 1
    return None


def generate_maps(seed: int) -> Iterator[MapCase]:
    rng = Random(seed)
    for size in SIZES:
        total = size * size
        for density in DENSITIES:
            seen = set()
            for index in range(1, MAPS_PER_CONDITION + 1):
                for draws in range(1, 1001):
                    blocked = frozenset(rng.sample(range(1, total - 1), total * density // 100))
                    if blocked in seen:
                        continue
                    cells = ["."] * total
                    for cell in blocked:
                        cells[cell] = "#"
                    rows = tuple(
                        "".join(cells[offset:offset + size])
                        for offset in range(0, total, size)
                    )
                    grid = Grid(rows, (0, 0), (size - 1, size - 1))
                    if reference_distance(grid) is not None:
                        seen.add(blocked)
                        identifier = f"{size}x{size}-p{density}-{index:02d}"
                        yield MapCase(identifier, size, density, index, draws, grid)
                        break
                else:
                    raise RuntimeError(f"No new connected map for {size=}, {density=}, {index=}")


def write_maps(path: Path, seed: int) -> None:
    lines = []
    for case in generate_maps(seed):
        lines.append(json.dumps({
            "id": case.identifier,
            "size": case.size,
            "obstacle_pct": case.density,
            "index": case.index,
            "draws": case.draws,
            "start": case.grid.start,
            "goal": case.grid.goal,
            "rows": case.grid.rows,
        }, separators=(",", ":")))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_maps(path: Path) -> list[MapCase]:
    cases = []
    seen_ids = set()
    seen_rows = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        grid = Grid(tuple(record["rows"]), tuple(record["start"]), tuple(record["goal"]))
        case = MapCase(
            record["id"], record["size"], record["obstacle_pct"],
            record["index"], record["draws"], grid,
        )
        expected_id = f"{case.size}x{case.size}-p{case.density}-{case.index:02d}"
        if (
            case.identifier != expected_id
            or case.identifier in seen_ids
            or grid.rows in seen_rows
            or case.size not in SIZES
            or case.density not in DENSITIES
            or not 1 <= case.index <= MAPS_PER_CONDITION
            or case.draws < 1
            or len(grid.rows) != case.size
            or len(grid.rows[0]) != case.size
            or grid.start != (0, 0)
            or grid.goal != (case.size - 1, case.size - 1)
            or sum(row.count("#") for row in grid.rows) != case.size ** 2 * case.density // 100
        ):
            raise ValueError(f"Invalid or duplicate case: {case.identifier}")
        cases.append(case)
        seen_ids.add(case.identifier)
        seen_rows.add(grid.rows)
    expected = len(SIZES) * len(DENSITIES) * MAPS_PER_CONDITION
    if len(cases) != expected:
        raise ValueError(f"Expected {expected} maps, got {len(cases)}")
    return cases


def verify_path(grid: Grid, path: tuple[Cell, ...], distance: int) -> None:
    if len(path) != distance + 1 or path[0] != grid.start or path[-1] != grid.goal:
        raise ValueError("Path endpoints or shortest distance do not match")
    for row, col in path:
        if not (0 <= row < len(grid.rows) and 0 <= col < len(grid.rows[0])):
            raise ValueError("Path leaves the grid")
        if grid.rows[row][col] != ".":
            raise ValueError("Path crosses an obstacle")
    for (row, col), (next_row, next_col) in zip(path, path[1:]):
        if abs(next_row - row) + abs(next_col - col) != 1:
            raise ValueError("Path contains a non-adjacent step")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_MAPS)
    args = parser.parse_args()
    write_maps(args.output, args.seed)
    print(f"Wrote {len(load_maps(args.output))} maps to {args.output}")


if __name__ == "__main__":
    main()
