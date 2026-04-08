import yaml
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import asyncio

app = FastAPI(title="MAPF Solver API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your frontend URL in production
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


# ---------- request / response models ----------

class Agent(BaseModel):
    name: str
    start: List[int]   # [row, col]
    goal: List[int]    # [row, col]

class SolveRequest(BaseModel):
    dimensions: List[int]          # [rows, cols]
    obstacles: List[List[int]]     # [[row, col], ...]
    agents: List[Agent]
    algorithm: Optional[str] = "cbs"   # ready for when you add more solvers


# ---------- YAML builder ----------

def build_input_yaml(req: SolveRequest) -> str:
    """Convert the API request into the YAML format your solver expects."""
    doc = {
        "map": {
            "dimensions": req.dimensions,
            "obstacles": [tuple(o) for o in req.obstacles],
        },
        "agents": [
            {
                "name": a.name,
                "start": a.start,
                "goal": a.goal,
            }
            for a in req.agents
        ],
    }
    # yaml.dump won't produce !!python/tuple by default — we add a custom representer
    def tuple_representer(dumper, data):
        return dumper.represent_sequence(
            "tag:yaml.org,2002:python/tuple", data, flow_style=True
        )
    yaml.add_representer(tuple, tuple_representer)
    return yaml.dump(doc, default_flow_style=False, allow_unicode=True)


# ---------- output parser ----------

def parse_output_yaml(raw: str) -> dict:
    """Parse solver output YAML into a clean JSON-serialisable dict."""
    data = yaml.safe_load(raw)
    if not data or "schedule" not in data:
        raise ValueError("Solver returned no schedule")

    schedule = {}
    for agent_name, steps in data["schedule"].items():
        schedule[agent_name] = [
            {"t": s["t"], "x": s["x"], "y": s["y"]} for s in steps
        ]

    return {
        "cost": data.get("cost"),
        "schedule": schedule,
        "makespan": max(
            steps[-1]["t"] for steps in schedule.values() if steps
        ) if schedule else 0,
    }


# ---------- solver runner ----------

SOLVER_MAP = {
    "cbs": {"cmd": ["python3", "cbs.py"], "cwd": "cbs"},
}

async def run_solver(algorithm: str, input_yaml: str) -> str:
    """
    Pipes input_yaml to the solver via stdin and reads output from stdout.
    The solver script must support reading from stdin / writing to stdout
    (see the cbs_wrapper.py approach below if your cbs.py only does files).
    """
    solver = SOLVER_MAP.get(algorithm)
    if not solver:
        raise HTTPException(status_code=400, detail=f"Unknown algorithm: {algorithm}")

    try:
        proc = await asyncio.create_subprocess_exec(
            *solver["cmd"],
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=solver["cwd"],
        )
        stdout, stderr = await proc.communicate(input=input_yaml.encode())
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail=f"Solver script not found: {solver['cmd']}")

    if proc.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail=f"Solver error: {stderr.decode()[:500]}",
        )

    return stdout.decode()


# ---------- endpoints ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/solve")
async def solve(req: SolveRequest):
    input_yaml = build_input_yaml(req)

    raw_output = await run_solver(req.algorithm, input_yaml)

    try:
        result = parse_output_yaml(raw_output)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Output parse error: {e}")

    return result


# ---------- dev entry point ----------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)