# MAPF Solver — MTP Project

Multi-Agent Path Finding (MAPF) research project implementing CBS-based solvers with a live web visualiser.

---

## Project Structure

```
MTP/
├── main.py                  # FastAPI backend — bridges frontend ↔ solver
├── requirements.txt
│
├── cbs/                     # Core CBS solver
│   ├── cbs.py               # CBS + ICBS enhancements (MDD, conflict classification, bypassing)
│   ├── cbs_old.py           # Vanilla CBS (used by multi-waypoint)
│   ├── a_star.py            # A* low-level planner
│   ├── deadline_cbs.py      # CBS variant with per-agent deadlines
│   ├── multi_waypoint_cbs.py# CBS variant with ordered waypoints per agent
│   └── task_allocator.py    # Task allocation utilities
│
├── sipp/                    # SIPP (Safe Interval Path Planning)
│   ├── sipp.py              # Single-agent SIPP planner
│   ├── multi_sipp.py        # Multi-agent SIPP
│   └── graph_generation.py  # Safe-interval graph builder
│
├── scheduling/              # Post-planning scheduling
│   ├── stn.py               # Simple Temporal Network
│   ├── tpg.py               # Temporal Plan Graph
│   ├── deadline_penalty.py  # Deadline penalty computation
│   └── minimize.py          # Schedule optimisation
│
├── decentralised/           # Decentralised planning
│   ├── decentralized.py
│   ├── velocity_obstacle/
│   └── nmpc/
│
└── mapf-site/               # React + Vite frontend visualiser
    └── src/
        ├── components/
        │   ├── MAPFVisualizer.tsx   # Main grid editor + playback UI
        │   └── GridCanvas.tsx       # Canvas renderer
        └── hooks/
            ├── useMapfGrid.ts       # Grid state (walls, agents)
            └── useAnimator.ts       # Frame-accurate smooth animation
```

---

## Algorithms

### CBS (Conflict-Based Search) — `cbs/cbs.py`
The main solver. Implements CBS with ICBS enhancements:
- **MDD (Multi-value Decision Diagrams)** — built lazily per agent/cost to classify conflicts
- **Conflict classification** — each conflict labelled CARDINAL / SEMI-CARDINAL / NON-CARDINAL using MDD widths; cardinals are resolved first
- **Conflict bypassing** — before splitting a node, attempts to replan one agent at equal cost to reduce conflicts without branching

### Deadline CBS — `cbs/deadline_cbs.py`
Extends CBS with per-agent time deadlines. Agents that cannot reach their goal within their deadline cause the node to be pruned.

### Multi-Waypoint CBS — `cbs/multi_waypoint_cbs.py`
Extends CBS to support ordered waypoint sequences per agent. Each agent plans through a series of intermediate locations before reaching its goal.

### SIPP — `sipp/sipp.py`
Safe Interval Path Planning for a single agent in a dynamic environment. Computes safe intervals at each node given dynamic obstacles, then runs A* over the safe-interval graph.

### Scheduling — `scheduling/`
Post-processing layer that converts a CBS schedule into a Temporal Plan Graph (TPG) and checks / optimises timing constraints via a Simple Temporal Network (STN).

---

## Running

### Backend

```bash
pip install -r requirements.txt
python main.py
# API at http://localhost:8000
```

### Frontend

```bash
cd mapf-site
npm install
npm run dev
# UI at http://localhost:5173
```

Both must be running simultaneously.

---

## API

### `POST /solve`

```json
{
  "dimensions": [rows, cols],
  "obstacles": [[r, c], ...],
  "agents": [
    { "name": "agent0", "start": [r, c], "goal": [r, c] }
  ],
  "algorithm": "cbs"
}
```

**Response**

```json
{
  "cost": 42,
  "makespan": 15,
  "schedule": {
    "agent0": [{ "t": 0, "x": 2, "y": 3 }, ...]
  }
}
```

> `x` = row, `y` = col (CBS internal convention).

---

## Frontend Usage

1. Set grid dimensions with the **rows × cols** inputs in the toolbar
2. Use **wall** mode to draw obstacles (click or drag)
3. Use **agent** mode to place an agent, then **goal** mode to set its destination
4. Click **run solver** — the backend runs CBS and returns the schedule
5. Use the playback controls (▶ / −1 / +1 / ↺ / scrub) to animate the solution
6. **export yaml** downloads the current map + agents as a YAML file compatible with the Python solvers directly
