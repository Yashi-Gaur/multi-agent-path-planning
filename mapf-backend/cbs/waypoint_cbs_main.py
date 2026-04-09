import yaml
import argparse
from task_allocator import Task, TaskAllocator
from cbs_old import Location
from multi_waypoint_cbs import MultiWaypointEnvironment, MultiWaypointCBS

def load_input(filename):
    with open(filename, 'r') as f:
        return yaml.load(f, Loader=yaml.FullLoader)

def build_agents_and_tasks(param):
    agents_raw = param['agents']
    tasks_raw = param['tasks']

    agents = [{'name': a['name'], 'start': tuple(a['start'])} for a in agents_raw]
    tasks = []
    for i, task in enumerate(tasks_raw):
        t = Task(
            task_id=task['id'],
            start=Location(*task['start']),
            goal=Location(*task['goal']),
            deadline=task.get('deadline', None)
        )
        tasks.append(t)
    return agents, tasks

def convert_to_multiwaypoint_agents(assignments, agent_start_dict):
    new_agents = []
    for agent_name, task in assignments:
        new_agents.append({
            'name': agent_name,
            'start': agent_start_dict[agent_name],
            'waypoints': [
                (task.start.x, task.start.y),
                (task.goal.x, task.goal.y)
            ]
        })
    return new_agents

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="YAML input with map, agents, and tasks")
    parser.add_argument("output", help="YAML output schedule")
    args = parser.parse_args()

    param = load_input(args.input)
    dimension = param['map']['dimensions']
    obstacles = param['map'].get('obstacles', [])

    agents_raw, tasks = build_agents_and_tasks(param)
    agent_start_dict = {a['name']: a['start'] for a in agents_raw}

    allocator = TaskAllocator(agents_raw, tasks)
    assignments = allocator.assign_tasks()
    print("Assignment found")
    new_agents = convert_to_multiwaypoint_agents(assignments, agent_start_dict)
    print("Converted to multiway agents \n")
    env = MultiWaypointEnvironment(dimension, new_agents, obstacles)
    planner = MultiWaypointCBS(env)
    schedule = planner.search()

    if not schedule:
        print("No valid schedule found.")
        return

    output = {"schedule": schedule}
    with open(args.output, 'w') as f:
        yaml.safe_dump(output, f)
    print("Schedule written to", args.output)

if __name__ == "__main__":
    main()