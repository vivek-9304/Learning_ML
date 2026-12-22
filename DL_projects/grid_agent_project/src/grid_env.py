"""
grid_env.py
A minimal, dependency-light grid world environment.

The grid is a 2D array of cells. Each cell is one of:
    0 -> free space
    1 -> obstacle (impassable)
    2 -> start
    3 -> goal

The agent can move up / down / left / right. Moving into an obstacle or off
the edge of the grid is a no-op (the agent stays put) and incurs a small
penalty. Reaching the goal ends the episode with a large reward.
"""

from __future__ import annotations
import random
from typing import List, Tuple, Dict, Any

ACTIONS: Dict[int, Tuple[int, int]] = {
    0: (-1, 0),  # up
    1: (1, 0),   # down
    2: (0, -1),  # left
    3: (0, 1),   # right
}
ACTION_NAMES = {0: "up", 1: "down", 2: "left", 3: "right"}


class GridWorld:
    def __init__(
        self,
        width: int = 10,
        height: int = 10,
        start: Tuple[int, int] = (0, 0),
        goal: Tuple[int, int] = None,
        obstacle_ratio: float = 0.2,
        seed: int = None,
    ):
        self.width = width
        self.height = height
        self.start = start
        self.goal = goal or (height - 1, width - 1)
        self.obstacle_ratio = obstacle_ratio
        self.rng = random.Random(seed)

        self.obstacles: set[Tuple[int, int]] = set()
        self._generate_obstacles()

        self.agent_pos = self.start
        self.steps_taken = 0
        self.max_steps = width * height * 4

    # ------------------------------------------------------------------ #
    # Setup
    # ------------------------------------------------------------------ #
    def _generate_obstacles(self) -> None:
        """Randomly scatter obstacles, keeping start/goal reachable."""
        self.obstacles = set()
        cells = [
            (r, c)
            for r in range(self.height)
            for c in range(self.width)
            if (r, c) not in (self.start, self.goal)
        ]
        n_obstacles = int(len(cells) * self.obstacle_ratio)
        candidates = self.rng.sample(cells, n_obstacles)

        for cell in candidates:
            self.obstacles.add(cell)
            if not self._is_reachable():
                self.obstacles.remove(cell)

    def _is_reachable(self) -> bool:
        """BFS check that goal is reachable from start given current obstacles."""
        from collections import deque

        visited = {self.start}
        queue = deque([self.start])
        while queue:
            pos = queue.popleft()
            if pos == self.goal:
                return True
            for dr, dc in ACTIONS.values():
                nxt = (pos[0] + dr, pos[1] + dc)
                if (
                    0 <= nxt[0] < self.height
                    and 0 <= nxt[1] < self.width
                    and nxt not in self.obstacles
                    and nxt not in visited
                ):
                    visited.add(nxt)
                    queue.append(nxt)
        return False

    # ------------------------------------------------------------------ #
    # Gym-style API
    # ------------------------------------------------------------------ #
    def reset(self) -> Tuple[int, int]:
        self.agent_pos = self.start
        self.steps_taken = 0
        return self.agent_pos

    def step(self, action: int) -> Tuple[Tuple[int, int], float, bool, Dict[str, Any]]:
        dr, dc = ACTIONS[action]
        nxt = (self.agent_pos[0] + dr, self.agent_pos[1] + dc)
        self.steps_taken += 1

        out_of_bounds = not (0 <= nxt[0] < self.height and 0 <= nxt[1] < self.width)
        blocked = nxt in self.obstacles

        if out_of_bounds or blocked:
            reward = -5.0
            nxt = self.agent_pos  # stay in place
        elif nxt == self.goal:
            reward = 100.0
        else:
            reward = -1.0  # step penalty encourages shortest paths

        self.agent_pos = nxt
        done = (self.agent_pos == self.goal) or (self.steps_taken >= self.max_steps)
        info = {"steps": self.steps_taken, "blocked": blocked or out_of_bounds}
        return self.agent_pos, reward, done, info

    # ------------------------------------------------------------------ #
    # Serialization / rendering helpers
    # ------------------------------------------------------------------ #
    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "start": list(self.start),
            "goal": list(self.goal),
            "agent": list(self.agent_pos),
            "obstacles": [list(o) for o in sorted(self.obstacles)],
        }

    def render_ascii(self) -> str:
        rows: List[str] = []
        for r in range(self.height):
            row = []
            for c in range(self.width):
                pos = (r, c)
                if pos == self.agent_pos:
                    row.append("A")
                elif pos == self.goal:
                    row.append("G")
                elif pos == self.start:
                    row.append("S")
                elif pos in self.obstacles:
                    row.append("#")
                else:
                    row.append(".")
            rows.append(" ".join(row))
        return "\n".join(rows)
