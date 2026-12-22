"""
app_flask.py
Flask server exposing the grid-agent simulation as a REST API.

Run with:
    python backend/app_flask.py
Then open frontend/index.html in a browser (with API_BASE set to
http://localhost:5000) or fetch the routes directly.

Routes
------
GET  /api/state              -> current grid + agent state
POST /api/reset               -> new grid (optional body: width, height, obstacle_ratio, seed)
POST /api/step                -> body: {"action": 0-3}; moves the agent one cell
POST /api/train                -> body: {"episodes": int}; trains the Q-learning agent
GET  /api/path                -> greedy path the trained agent currently takes
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask, jsonify, request
from flask_cors import CORS

from src.grid_env import GridWorld, ACTION_NAMES
from src.agent import QLearningAgent

app = Flask(__name__)
CORS(app)  # allow the static frontend (served from a different origin) to call this API

# --- in-memory simulation state -------------------------------------------------
env = GridWorld(width=10, height=10, seed=42)
agent = QLearningAgent(seed=42)
trained_episodes = 0


@app.get("/api/state")
def get_state():
    payload = env.to_dict()
    payload["trained_episodes"] = trained_episodes
    payload["epsilon"] = round(agent.epsilon, 3)
    return jsonify(payload)


@app.post("/api/reset")
def reset():
    global env, agent, trained_episodes
    body = request.get_json(silent=True) or {}
    width = int(body.get("width", env.width))
    height = int(body.get("height", env.height))
    obstacle_ratio = float(body.get("obstacle_ratio", env.obstacle_ratio))
    seed = body.get("seed")

    env = GridWorld(width=width, height=height, obstacle_ratio=obstacle_ratio, seed=seed)
    agent = QLearningAgent(seed=seed)
    trained_episodes = 0
    return jsonify(env.to_dict())


@app.post("/api/step")
def step():
    body = request.get_json(silent=True) or {}
    action = body.get("action")
    if action is None or int(action) not in ACTION_NAMES:
        return jsonify({"error": "action must be one of 0(up),1(down),2(left),3(right)"}), 400

    pos, reward, done, info = env.step(int(action))
    return jsonify(
        {
            "agent": list(pos),
            "reward": reward,
            "done": done,
            "info": info,
        }
    )


@app.post("/api/train")
def train():
    global trained_episodes
    body = request.get_json(silent=True) or {}
    episodes = int(body.get("episodes", 200))

    rewards = agent.train(env, episodes=episodes)
    trained_episodes += episodes
    env.reset()
    return jsonify(
        {
            "trained_episodes": trained_episodes,
            "epsilon": round(agent.epsilon, 3),
            "last_reward": rewards[-1] if rewards else None,
            "mean_last_20": sum(rewards[-20:]) / len(rewards[-20:]) if rewards else None,
        }
    )


@app.get("/api/path")
def path():
    greedy_path = agent.greedy_path(env)
    return jsonify({"path": [list(p) for p in greedy_path]})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
