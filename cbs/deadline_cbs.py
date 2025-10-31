from cbs import CBS, Environment, State, Location, Constraints, HighLevelNode, Conflict
from a_star import AStar
from itertools import combinations
import argparse
import yaml
from copy import deepcopy

class DeadlineEnvironment(Environment):
    def __init__(self, dimension, agents, obstacles):
        self.velocity = 1
        self.dimension = dimension
        self.obstacles = obstacles

        self.agents = agents
        self.agent_dict = {}

        self.constraints = Constraints()
        self.constraint_dict = {}

        self.a_star = AStar(self)
        self.make_agent_dict()
        
    def make_agent_dict(self):
        
        for agent in self.agents:
            start_state = State(0, Location(agent['start'][0], agent['start'][1]))
            goal_state = State(0, Location(agent['goal'][0], agent['goal'][1]))
            max_time = agent.get("deadline", float('inf'))
            deadline = max_time * self.velocity

            self.agent_dict.update({agent['name']:{'start':start_state, 'goal':goal_state, 'deadline': deadline}})
            
            
    def compute_solution_cost(self, solution):
        """Cost with deadline violation penalties"""
        base_cost = sum(len(path) for path in solution.values())
        deadline_violations = sum(
            max(0, (len(solution[agent])) - self.agent_dict[agent]["deadline"]) for agent in solution
        )
        return base_cost + 10 * deadline_violations  # Penalty multiplier
        
    def get_conflict_priority_score(self, conflict):
        """Prioritize conflicts where either agent is close to missing deadline"""
        t_conflict = conflict.time
        a1, a2 = conflict.agent_1, conflict.agent_2
        
        # Calculate slack (remaining time before deadline)
        slack1 = self.agent_dict[a1].get("deadline", float('inf')) - t_conflict
        slack2 = self.agent_dict[a2].get("deadline", float('inf')) - t_conflict
        
        # Prefer conflicts where agents have minimal slack
        return min(slack1, slack2) if min(slack1, slack2) >= 0 else float('-inf')

    def get_low_priority_agent(self, conflict):
        d1 = self.agent_dict[conflict.agent_1].get("deadline", float('inf'))
        d2 = self.agent_dict[conflict.agent_2].get("deadline", float('inf'))
        return conflict.agent_1 if d1 >= d2 else conflict.agent_2

    def attempt_bypass(self, node, conflict, conflict_type):
        """
        Try to bypass the conflict by replanning lower priority agent's path.
        If successful (same cost, fewer conflicts), adopt the new path and return True.
        """
        a1, a2 = conflict.agent_1, conflict.agent_2

        # Only semi- or non-cardinal conflicts can be bypassed
        if conflict_type == 'CARDINAL':
            return False

        original_conflicts = len(self.detect_conflicts(node.solution) or [])

        agent = self.get_low_priority_agent(conflict)
        new_node = deepcopy(node)
        
        constraint_dict = self.create_constraints_from_conflict(conflict)
        new_node.constraint_dict[agent].add_constraint(constraint_dict[agent])

        self.constraint_dict = new_node.constraint_dict
        new_path = self.a_star.search(agent)
        if not new_path:
            False  # can't bypass if replanning fails

        # Replace path only if cost doesn't increase
        if len(new_path) <= len(node.solution[agent]):
            new_node.solution[agent] = new_path
            new_conflicts = self.detect_conflicts(new_node.solution)
            if new_conflicts and len(new_conflicts) < original_conflicts:
                # Bypass is helpful
                node.solution[agent] = new_path
                return True
            
        # Accept bypass only if it doesn't worsen deadlines
        new_deadline_violations = max(0, (len(new_path)) - self.agent_dict[agent].get("deadline", float('inf')))
        old_deadline_violations = max(0, (len(node.solution[agent])) - self.agent_dict[agent].get("deadline", float('inf')))
        
        if new_deadline_violations <= old_deadline_violations:
            node.solution[agent] = new_path
            return True

        return False

    def get_first_conflict(self, solution, node):
        conflicts = {'CARDINAL': [], 'SEMI_CARDINAL': [], 'NON_CARDINAL': []}
        max_t = max([len(plan) for plan in solution.values()])

        for t in range(max_t - 1):  # -1 for edge lookahead
            for agent_1, agent_2 in combinations(solution.keys(), 2):
                # --- Vertex Conflict ---
                state_1 = self.get_state(agent_1, solution, t)
                state_2 = self.get_state(agent_2, solution, t)
                if state_1.is_equal_except_time(state_2):
                    conflict = Conflict()
                    conflict.time = t
                    conflict.type = Conflict.VERTEX
                    conflict.agent_1 = agent_1
                    conflict.agent_2 = agent_2
                    conflict.location_1 = state_1.location
                    conflict_type = self.classify_conflict(conflict, solution, node) # NEW
                    conflicts[conflict_type].append(conflict)
                    if conflict_type == 'CARDINAL':
                        return conflict, 'CARDINAL'  # EARLY EXIT

                # --- Edge Conflict ---
                state_1b = self.get_state(agent_1, solution, t + 1)
                state_2a = self.get_state(agent_2, solution, t)
                state_2b = self.get_state(agent_2, solution, t + 1)
                if state_1.is_equal_except_time(state_2b) and state_1b.is_equal_except_time(state_2a):
                    conflict = Conflict()
                    conflict.time = t
                    conflict.type = Conflict.EDGE
                    conflict.agent_1 = agent_1
                    conflict.agent_2 = agent_2
                    conflict.location_1 = state_1.location
                    conflict.location_2 = state_1b.location
                    conflict_type = self.classify_conflict(conflict, solution, node) # NEW
                    conflicts[conflict_type].append(conflict)
                    if conflict_type == 'CARDINAL':
                        return conflict, 'CARDINAL'  # EARLY EXIT

        # Deadline-aware selection for semi/non-cardinal
        for level in ['SEMI_CARDINAL', 'NON_CARDINAL']:
            if conflicts[level]:
                conflicts[level].sort(key=self.get_conflict_priority_score)
                return conflicts[level][0], conflict_type

        return False, None  # No conflicts found

class DeadlineCBS(CBS):
    def __init__(self, environment):
        self.env = environment
        self.open_set = set()
        self.closed_set = set()  
            
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("param", help="input file containing map and obstacles")
    parser.add_argument("output", help="output file with the CBS plan")
    args = parser.parse_args()

    with open(args.param, 'r') as f:
        param = yaml.load(f, Loader=yaml.FullLoader)

    dimension = param["map"]["dimensions"]
    obstacles = param["map"]["obstacles"]
    agents = param["agents"]

    env = DeadlineEnvironment(dimension, agents, obstacles)
    cbs = DeadlineCBS(env)

    solution = cbs.search()
    if not solution:
        print("No solution found.")
        return

    # Collect output
    output = {
        "schedule": solution,
        "cost": env.compute_solution_cost(solution),
        "deadline": {
            agent: env.agent_dict[agent].get("deadline", float("inf"))
            for agent in env.agent_dict
        }
    }

    with open(args.output, 'w') as outfile:
        yaml.safe_dump(output, outfile)

    print("CBS with deadlines output saved.")

if __name__ == "__main__":
    main() 