"""
agent.py
A tabular Q-learning agent for the GridWorld environment.
"""

from __future__ import annotations
import json
import random
from typing import Dict, Tuple, List

from .grid_env import GridWorld, ACTIONS, ACTION_NAMES


class QLearningAgent:
    def __init__(
        self,
        n_actions: int = 4,
        alpha: float = 0.15,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.995,
        seed: int = None,
    ):
        self.n_actions = n_actions
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.rng = random.Random(seed)

        # Q-table: state (tuple) -> list of action values
        self.q: Dict[Tuple[int, int], List[float]] = {}

    def _ensure_state(self, state: Tuple[int, int]) -> None:
        if state not in self.q:
            self.q[state] = [0.0] * self.n_actions

    def act(self, state: Tuple[int, int], greedy: bool = False) -> int:
        self._ensure_state(state)
        if not greedy and self.rng.random() < self.epsilon:
            return self.rng.randrange(self.n_actions)
        values = self.q[state]
        max_v = max(values)
        best = [a for a, v in enumerate(values) if v == max_v]
        return self.rng.choice(best)

    def learn(self, state, action, reward, next_state, done) -> None:
        self._ensure_state(state)
        self._ensure_state(next_state)
        target = reward + (0.0 if done else self.gamma * max(self.q[next_state]))
        self.q[state][action] += self.alpha * (target - self.q[state][action])

    def decay_epsilon(self) -> None:
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    # ------------------------------------------------------------------ #
    def train(self, env: GridWorld, episodes: int = 500, max_steps: int = None) -> List[float]:
        """Train the agent, returning per-episode total reward (learning curve)."""
        rewards_history: List[float] = []
        for _ in range(episodes):
            state = env.reset()
            total_reward = 0.0
            done = False
            steps = 0
            cap = max_steps or env.max_steps
            while not done and steps < cap:
                action = self.act(state)
                next_state, reward, done, _ = env.step(action)
                self.learn(state, action, reward, next_state, done)
                state = next_state
                total_reward += reward
                steps += 1
            self.decay_epsilon()
            rewards_history.append(total_reward)
        return rewards_history

    def greedy_path(self, env: GridWorld, max_steps: int = None) -> List[Tuple[int, int]]:
        """Roll out the learned (greedy) policy from the env's start state."""
        state = env.reset()
        path = [state]
        cap = max_steps or env.max_steps
        for _ in range(cap):
            action = self.act(state, greedy=True)
            state, _, done, _ = env.step(action)
            path.append(state)
            if done:
                break
        return path

    # ------------------------------------------------------------------ #
    # Persistence, so the trained policy can be shared with the
    # Flask / FastAPI backends without retraining.
    # ------------------------------------------------------------------ #
    def save(self, path: str) -> None:
        serializable = {f"{r},{c}": v for (r, c), v in self.q.items()}
        with open(path, "w") as f:
            json.dump(
                {
                    "q_table": serializable,
                    "epsilon": self.epsilon,
                    "alpha": self.alpha,
                    "gamma": self.gamma,
                },
                f,
                indent=2,
            )

    @classmethod
    def load(cls, path: str) -> "QLearningAgent":
        with open(path) as f:
            data = json.load(f)
        agent = cls(alpha=data.get("alpha", 0.15), gamma=data.get("gamma", 0.95))
        agent.epsilon = data.get("epsilon", agent.epsilon_min)
        for key, values in data["q_table"].items():
            r, c = key.split(",")
            agent.q[(int(r), int(c))] = values
        return agent
