"""Shortest paths on an immutable four-neighbor, unit-cost grid."""

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

Cell = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Grid:
    rows: tuple[str, ...]
    start: Cell
    goal: Cell

    def __post_init__(self) -> None:
        if not self.rows or not self.rows[0]:
            raise ValueError("Grid must have at least one row and one column")
        width = len(self.rows[0])
        if any(len(row) != width or set(row) - {".", "#"} for row in self.rows):
            raise ValueError("Grid must be rectangular and contain only '.' or '#'")
        for row, col in (self.start, self.goal):
            if not (0 <= row < len(self.rows) and 0 <= col < width):
                raise ValueError("Start and goal must be inside the grid")
            if self.rows[row][col] != ".":
                raise ValueError("Start and goal must be passable")

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        row, col = cell
        for next_row, next_col in (
            (row - 1, col), (row, col + 1), (row + 1, col), (row, col - 1)
        ):
            if (
                0 <= next_row < len(self.rows)
                and 0 <= next_col < len(self.rows[0])
                and self.rows[next_row][next_col] == "."
            ):
                yield next_row, next_col


@dataclass(frozen=True, slots=True)
class SearchResult:
    path: tuple[Cell, ...]
    expanded: int

    @property
    def distance(self) -> int | None:
        return len(self.path) - 1 if self.path else None


def reconstruct(parent: dict[Cell, Cell | None], goal: Cell) -> tuple[Cell, ...]:
    path = []
    cell: Cell | None = goal
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    return tuple(reversed(path))


def bfs(grid: Grid) -> SearchResult:
    queue = deque([grid.start])
    parent: dict[Cell, Cell | None] = {grid.start: None}
    expanded = 0
    while queue:
        cell = queue.popleft()
        expanded += 1
        if cell == grid.goal:
            return SearchResult(reconstruct(parent, cell), expanded)
        for neighbor in grid.neighbors(cell):
            if neighbor not in parent:
                parent[neighbor] = cell
                queue.append(neighbor)
    return SearchResult((), expanded)


def manhattan(cell: Cell, goal: Cell) -> int:
    return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])


def _best_first(grid: Grid, use_heuristic: bool) -> SearchResult:
    # FIFO within equal distances for Dijkstra. A* favors larger g at equal f.
    order = count()
    priority = manhattan(grid.start, grid.goal) if use_heuristic else 0
    heap = [(priority, 0, next(order), 0, grid.start)]
    distance = {grid.start: 0}
    parent: dict[Cell, Cell | None] = {grid.start: None}
    expanded = 0
    while heap:
        _, _, _, cost, cell = heappop(heap)
        if cost != distance[cell]:
            continue
        expanded += 1
        if cell == grid.goal:
            return SearchResult(reconstruct(parent, cell), expanded)
        next_cost = cost + 1
        for neighbor in grid.neighbors(cell):
            known_cost = distance.get(neighbor)
            if known_cost is not None and known_cost <= next_cost:
                continue
            distance[neighbor] = next_cost
            parent[neighbor] = cell
            estimate = manhattan(neighbor, grid.goal) if use_heuristic else 0
            tie = -next_cost if use_heuristic else 0
            heappush(heap, (next_cost + estimate, tie, next(order), next_cost, neighbor))
    return SearchResult((), expanded)


def dijkstra(grid: Grid) -> SearchResult:
    return _best_first(grid, use_heuristic=False)


def astar(grid: Grid) -> SearchResult:
    return _best_first(grid, use_heuristic=True)


ALGORITHMS = {"BFS": bfs, "Dijkstra": dijkstra, "A*": astar}
