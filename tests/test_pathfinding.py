"""Regression tests for shortest paths and expansion accounting."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pathfinding import ALGORITHMS, Grid, astar, bfs, dijkstra
from pathfinding_maps import reference_distance, verify_path


class TestPathfinding(unittest.TestCase):
    def check_algorithms(self, grid: Grid, expected: int | None) -> None:
        self.assertEqual(reference_distance(grid), expected)
        for name, search in ALGORITHMS.items():
            with self.subTest(algorithm=name, grid=grid):
                result = search(grid)
                self.assertEqual(result.distance, expected)
                if expected is None:
                    self.assertEqual(result.path, ())
                else:
                    verify_path(grid, result.path, expected)

    def test_single_cell(self) -> None:
        grid = Grid((".",), (0, 0), (0, 0))
        self.check_algorithms(grid, 0)
        for search in ALGORITHMS.values():
            self.assertEqual(search(grid).expanded, 1)

    def test_disconnected_grid(self) -> None:
        self.check_algorithms(Grid((".#", "#."), (0, 0), (1, 1)), None)

    def test_detour(self) -> None:
        grid = Grid((".....", ".###.", "..#..", ".###.", "....."), (2, 0), (2, 4))
        self.check_algorithms(grid, 8)

    def test_empty_grid_ties(self) -> None:
        grid = Grid((".....",) * 5, (0, 0), (4, 4))
        self.assertEqual(bfs(grid), dijkstra(grid))
        self.assertEqual(bfs(grid).expanded, 25)
        self.assertEqual(astar(grid).distance, 8)
        self.assertEqual(astar(grid).expanded, 9)

    def test_all_three_by_three_corner_maps(self) -> None:
        for obstacle_mask in range(1 << 7):
            cells = ["."] + [
                "#" if obstacle_mask & (1 << position) else "." for position in range(7)
            ] + ["."]
            rows = tuple("".join(cells[offset:offset + 3]) for offset in (0, 3, 6))
            grid = Grid(rows, (0, 0), (2, 2))
            self.check_algorithms(grid, reference_distance(grid))


if __name__ == "__main__":
    unittest.main()
