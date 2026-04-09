"""
Python implementation of Conflict-based search
Includes enchancements made using ICBS ceoncepts: MDDs, Conflict Classification, Conflict Bypassing
"""

import sys
sys.path.insert(0, '../')
import argparse
import yaml
from math import fabs
from itertools import combinations
from copy import deepcopy

from cbs.a_star import AStar

class Location(object):
    def __init__(self, x=-1, y=-1):
        self.x = x
        self.y = y
    def __eq__(self, other):
        return self.x == other.x and self.y == other.y
    def __str__(self):
        return str((self.x, self.y))
    def __hash__(self):
        return hash((self.x, self.y))

    def __repr__(self):
        return f"({self.x}, {self.y})"
    
class State(object):
    def __init__(self, time, location):
        self.time = time
        self.location = location
    def __eq__(self, other):
        return self.time == other.time and self.location == other.location
    def __hash__(self):
        return hash(str(self.time)+str(self.location.x) + str(self.location.y))
    def is_equal_except_time(self, state):
        return self.location == state.location
    def __str__(self):
        return str((self.time, self.location.x, self.location.y))
    

class Conflict(object):
    VERTEX = 1
    EDGE = 2
    def __init__(self):
        self.time = -1
        self.type = -1

        self.agent_1 = ''
        self.agent_2 = ''

        self.location_1 = Location()
        self.location_2 = Location()

    def __str__(self):
        return '(' + str(self.time) + ', ' + self.agent_1 + ', ' + self.agent_2 + \
             ', '+ str(self.location_1) + ', ' + str(self.location_2) + ')'
             
class VertexConstraint(object):
    def __init__(self, time, location):
        self.time = time
        self.location = location

    def __eq__(self, other):
        return self.time == other.time and self.location == other.location
    def __hash__(self):
        return hash(str(self.time)+str(self.location))
    def __str__(self):
        return '(' + str(self.time) + ', '+ str(self.location) + ')'
    
class EdgeConstraint(object):
    def __init__(self, time, location_1, location_2):
        self.time = time
        self.location_1 = location_1
        self.location_2 = location_2
    def __eq__(self, other):
        return self.time == other.time and self.location_1 == other.location_1 \
            and self.location_2 == other.location_2
    def __hash__(self):
        return hash(str(self.time) + str(self.location_1) + str(self.location_2))
    def __str__(self):
        return '(' + str(self.time) + ', '+ str(self.location_1) +', '+ str(self.location_2) + ')'

class Constraints(object):
    def __init__(self):
        self.vertex_constraints = set()
        self.edge_constraints = set()

    def add_constraint(self, other):
        self.vertex_constraints |= other.vertex_constraints
        self.edge_constraints |= other.edge_constraints

    def __str__(self):
        return "VC: " + str([str(vc) for vc in self.vertex_constraints])  + \
            "EC: " + str([str(ec) for ec in self.edge_constraints])
            
class Environment(object):
    def __init__(self, dimension, agents, obstacles):
        self.dimension = dimension
        self.obstacles = obstacles

        self.agents = agents
        self.agent_dict = {}

        self.make_agent_dict()

        self.constraints = Constraints()
        self.constraint_dict = {}

        self.a_star = AStar(self)

    def get_neighbors(self, state):
        neighbors = []

        # Wait action
        n = State(state.time + 1, state.location)
        if self.state_valid(n):
            neighbors.append(n)
        # Up action
        n = State(state.time + 1, Location(state.location.x, state.location.y+1))
        if self.state_valid(n) and self.transition_valid(state, n):
            neighbors.append(n)
        # Down action
        n = State(state.time + 1, Location(state.location.x, state.location.y-1))
        if self.state_valid(n) and self.transition_valid(state, n):
            neighbors.append(n)
        # Left action
        n = State(state.time + 1, Location(state.location.x-1, state.location.y))
        if self.state_valid(n) and self.transition_valid(state, n):
            neighbors.append(n)
        # Right action
        n = State(state.time + 1, Location(state.location.x+1, state.location.y))
        if self.state_valid(n) and self.transition_valid(state, n):
            neighbors.append(n)
        return neighbors
    
    #NEW
    def attempt_bypass(self, node, conflict, conflict_type):
        """
        Try to bypass the conflict by replanning one agent's path.
        If successful (same cost, fewer conflicts), adopt the new path and return True.
        """
        a1, a2 = conflict.agent_1, conflict.agent_2

        # Only semi- or non-cardinal conflicts can be bypassed
        if conflict_type == 'CARDINAL':
            return False

        original_conflicts = len(self.detect_conflicts(node.solution) or [])

        for agent in [a1, a2]:
            new_node = deepcopy(node)

            constraint_dict = self.create_constraints_from_conflict(conflict)
            new_node.constraint_dict[agent].add_constraint(constraint_dict[agent])

            self.constraint_dict = new_node.constraint_dict
            new_path = self.a_star.search(agent)
            if not new_path:
                continue  # can't bypass if replanning fails

            # Replace path only if cost doesn't increase
            if len(new_path) <= len(node.solution[agent]):
                new_node.solution[agent] = new_path
                new_conflicts = self.detect_conflicts(new_node.solution)
                if new_conflicts and len(new_conflicts) < original_conflicts:
                    # Bypass is helpful
                    node.solution[agent] = new_path
                    return True
    
        return False
    
    #NEW
    def detect_conflicts(self, solution):
        """
        Detects space-time conflicts between agents (vertex & edge).
        """
        conflicts = []
        max_t = max(len(plan) for plan in solution.values())

        for t in range(max_t - 1):  # -1 to safely look ahead for edge conflicts
            for agent_1, agent_2 in combinations(solution.keys(), 2):
                state_1a = self.get_state(agent_1, solution, t)
                state_1b = self.get_state(agent_1, solution, t + 1)

                state_2a = self.get_state(agent_2, solution, t)
                state_2b = self.get_state(agent_2, solution, t + 1)

                # Vertex conflict
                if state_1a.is_equal_except_time(state_2a):
                    conflict = Conflict()
                    conflict.time = t
                    conflict.type = Conflict.VERTEX
                    conflict.agent_1 = agent_1
                    conflict.agent_2 = agent_2
                    conflict.location_1 = state_1a.location
                    conflicts.append(conflict)

                # Edge conflict
                elif (state_1a.is_equal_except_time(state_2b) and 
                    state_1b.is_equal_except_time(state_2a)):
                    conflict = Conflict()
                    conflict.time = t
                    conflict.type = Conflict.EDGE
                    conflict.agent_1 = agent_1
                    conflict.agent_2 = agent_2
                    conflict.location_1 = state_1a.location
                    conflict.location_2 = state_1b.location
                    conflicts.append(conflict)

        return conflicts if conflicts else False

    # NEW
    def classify_conflict(self, conflict, solution, node): 
        a1 = conflict.agent_1
        a2 = conflict.agent_2
        t = conflict.time

        # Step 1: Get current path costs
        cost_a1 = len(solution[a1]) - 1  # Remember, path length - 1 = cost
        cost_a2 = len(solution[a2]) - 1

        # Step 2: Build or reuse MDDs
        mdd1 = self.build_mdd(a1, cost_a1, node)
        mdd2 = self.build_mdd(a2, cost_a2, node)
        
        width_a1 = len(mdd1.get(t, []))
        width_a2 = len(mdd2.get(t, []))
        
        loc1 = conflict.location_1
        # Classify based on MDD widths
        if width_a1 == 1 and width_a2 == 1:
            if conflict.type == Conflict.VERTEX:
                if loc1 in mdd1[t] and loc1 in mdd2[t]:
                    return 'CARDINAL'
                
            elif conflict.type == Conflict.EDGE:
                loc2 = conflict.location_2
                # In edge conflicts, check the move
                next_loc_a1 = list(mdd1.get(t+1, []))
                next_loc_a2 = list(mdd2.get(t+1, []))
                if len(next_loc_a1) == 1 and len(next_loc_a2) == 1:
                    if loc1 in mdd1[t] and loc2 in next_loc_a1 and \
                    loc2 in mdd2[t] and loc1 in next_loc_a2:
                        return 'CARDINAL'
        
        if (width_a1 == 1 and width_a2 > 1) or (width_a1 > 1 and width_a2 == 1):
            return 'SEMI_CARDINAL'
        else:
            # Fallback to replanning checks for non-cardinal conflicts
            return self.check_replanning_cost(conflict, solution, node)

    # NEW
    def check_replanning_cost(self, conflict, solution, node):
        a1 = conflict.agent_1
        a2 = conflict.agent_2

        # Check cost increase when replanning for each agent
        def get_cost_increase(agent, conflict):
            original_cost = len(solution[agent]) - 1
            new_cost = self.replan_cost(agent, conflict, node)
            return new_cost > original_cost

        # Check if resolving the conflict increases costs
        cost_increase_a1 = get_cost_increase(a1, conflict)
        cost_increase_a2 = get_cost_increase(a2, conflict)

        if cost_increase_a1 and cost_increase_a2:
            return 'CARDINAL'  # Override MDD classification if needed
        elif cost_increase_a1 or cost_increase_a2:
            return 'SEMI_CARDINAL'
        else:
            return 'NON_CARDINAL'
    
    # NEW
    def replan_cost(self, agent, conflict, node):
        temp_constraints = deepcopy(node.constraint_dict.get(agent, Constraints()))
        # Add new constraints
        if conflict.type == Conflict.VERTEX:
            temp_constraints.vertex_constraints.add(VertexConstraint(conflict.time, conflict.location_1))
        else:
            temp_constraints.edge_constraints.add(EdgeConstraint(conflict.time, conflict.location_1, conflict.location_2))
        
        # Temporarily apply constraints
        old_constraints = self.constraint_dict.get(agent, Constraints())
        self.constraint_dict[agent] = temp_constraints
        new_path = self.a_star.search(agent)
        self.constraint_dict[agent] = old_constraints  # Restore

        return len(new_path) if new_path else float('inf')

    # NEW
    def build_mdd(self, agent_name, cost, node):
        if agent_name not in node.mdd_dict:
            node.mdd_dict[agent_name] = {}

        # Make a private copy if needed (copy-on-write)
        if not isinstance(node.mdd_dict[agent_name], dict):
            node.mdd_dict[agent_name] = dict(node.mdd_dict[agent_name])

        # Check if exact MDD exists
        if cost in node.mdd_dict[agent_name]:
            return node.mdd_dict[agent_name][cost]

        # Otherwise extend from smaller MDD
        mdd = {}
        visited = set()

        lower_costs = [c for c in node.mdd_dict[agent_name] if c < cost]
        if lower_costs:
            best_c = max(lower_costs)
            mdd = dict(node.mdd_dict[agent_name][best_c])
            visited = {(t, loc.x, loc.y) for t in mdd for loc in mdd[t]}
        else:
            start = self.agent_dict[agent_name]["start"]
            mdd[0] = set([start.location])
            visited = {(0, start.location.x, start.location.y)}

        for t in range(len(mdd), cost + 1):
            mdd[t] = set()
            for loc in mdd[t - 1]:
                for state in self.get_neighbors(State(t - 1, loc)):
                    if self.is_at_goal(state, agent_name) and t < cost:
                        continue
                    if self.admissible_heuristic(state, agent_name) + t <= cost:
                        key_t = (t, state.location.x, state.location.y)
                        if key_t not in visited:
                            visited.add(key_t)
                            mdd[t].add(state.location)

        node.mdd_dict[agent_name][cost] = mdd
        return mdd
    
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

        # No cardinal conflicts, fallback preference order # NEW
        if conflicts['SEMI_CARDINAL']:
            return conflicts['SEMI_CARDINAL'][0], 'SEMI_CARDINAL'
        elif conflicts['NON_CARDINAL']:
            return conflicts['NON_CARDINAL'][0], 'NON_CARDINAL'
        else:
            return False, None  # No conflicts found


    def create_constraints_from_conflict(self, conflict):
        constraint_dict = {}
        if conflict.type == Conflict.VERTEX:
            v_constraint = VertexConstraint(conflict.time, conflict.location_1)
            constraint = Constraints()
            constraint.vertex_constraints |= {v_constraint}
            constraint_dict[conflict.agent_1] = constraint
            constraint_dict[conflict.agent_2] = constraint

        elif conflict.type == Conflict.EDGE:
            constraint1 = Constraints()
            constraint2 = Constraints()

            e_constraint1 = EdgeConstraint(conflict.time, conflict.location_1, conflict.location_2)
            e_constraint2 = EdgeConstraint(conflict.time, conflict.location_2, conflict.location_1)

            constraint1.edge_constraints |= {e_constraint1}
            constraint2.edge_constraints |= {e_constraint2}

            constraint_dict[conflict.agent_1] = constraint1
            constraint_dict[conflict.agent_2] = constraint2

        return constraint_dict

    def get_state(self, agent_name, solution, t):
        if t < len(solution[agent_name]):
            return solution[agent_name][t]
        else:
            return solution[agent_name][-1]

    def state_valid(self, state):
        return state.location.x >= 0 and state.location.x < self.dimension[0] \
            and state.location.y >= 0 and state.location.y < self.dimension[1] \
            and VertexConstraint(state.time, state.location) not in self.constraints.vertex_constraints \
            and (state.location.x, state.location.y) not in self.obstacles

    def transition_valid(self, state_1, state_2):
        return EdgeConstraint(state_1.time, state_1.location, state_2.location) not in self.constraints.edge_constraints

    def is_solution(self, agent_name):
        pass

    def admissible_heuristic(self, state, agent_name):
        goal = self.agent_dict[agent_name]["goal"]
        return fabs(state.location.x - goal.location.x) + fabs(state.location.y - goal.location.y)

    def is_at_goal(self, state, agent_name):
        goal_state = self.agent_dict[agent_name]["goal"]
        return state.is_equal_except_time(goal_state)

    def make_agent_dict(self):
        for agent in self.agents:
            start_state = State(0, Location(agent['start'][0], agent['start'][1]))
            goal_state = State(0, Location(agent['goal'][0], agent['goal'][1]))

            self.agent_dict.update({agent['name']:{'start':start_state, 'goal':goal_state}})

    def compute_solution(self):
        solution = {}
        for agent in self.agent_dict.keys():
            self.constraints = self.constraint_dict.setdefault(agent, Constraints())
            local_solution = self.a_star.search(agent)
            if not local_solution:
                return False
            solution.update({agent:local_solution})
        return solution

    def compute_solution_cost(self, solution):
        return sum([len(path) for path in solution.values()])
    
class HighLevelNode(object):
    def __init__(self):
        self.solution = {}
        self.constraint_dict = {}
        self.cost = 0
        self.mdd_dict = {} # agent_name -> {cost: mdd} # NEW

    def __eq__(self, other):
        if not isinstance(other, type(self)): return NotImplemented
        return self.solution == other.solution and self.cost == other.cost

    def __hash__(self):
        return hash((self.cost))

    def __lt__(self, other):
        return self.cost < other.cost

class CBS(object):
    def __init__(self, environment):
        self.env = environment
        self.open_set = set()
        self.closed_set = set()
    def search(self):
        conflicts = 0
        start = HighLevelNode()
        # TODO: Initialize it in a better way
        start.constraint_dict = {}
        for agent in self.env.agent_dict.keys():
            start.constraint_dict[agent] = Constraints()
        start.solution = self.env.compute_solution()
        if not start.solution:
            return {}
        start.cost = self.env.compute_solution_cost(start.solution)

        self.open_set |= {start}

        while self.open_set:
            P = min(self.open_set, key=lambda node: node.cost)  # Explicitly selects based on cost
            self.open_set -= {P}
            self.closed_set |= {P}

            self.env.constraint_dict = P.constraint_dict
            conflict_dict, conflict_type = self.env.get_first_conflict(P.solution, P) # NEW
            
            if not conflict_dict:
                print("solution found", conflicts, file=sys.stderr)
                return self.generate_plan(P.solution)
            conflicts += 1
            
            #NEW: Try bypassing instead of splitting
            if self.env.attempt_bypass(P, conflict_dict, conflict_type):
                self.open_set |= {P}  # Put updated node back for expansion
                continue
            
            # If unable to bypass, proceed with originsl solution
            constraint_dict = self.env.create_constraints_from_conflict(conflict_dict)

            for agent in constraint_dict.keys():
                new_node = deepcopy(P)
                new_node.mdd_dict = P.mdd_dict
                new_node.constraint_dict[agent].add_constraint(constraint_dict[agent])

                self.env.constraint_dict = new_node.constraint_dict
                new_node.solution = self.env.compute_solution()
                if not new_node.solution:
                    continue
                new_node.cost = self.env.compute_solution_cost(new_node.solution)

                # TODO: ending condition
                if new_node not in self.closed_set:
                    self.open_set |= {new_node}

        return {}

    def generate_plan(self, solution):
        plan = {}
        for agent, path in solution.items():
            path_dict_list = [{'t':state.time, 'x':state.location.x, 'y':state.location.y} for state in path]
            plan[agent] = path_dict_list
        return plan

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("param", nargs='?', help="input file containing map and obstacles")
    parser.add_argument("output", nargs='?', help="output file with the schedule")
    args = parser.parse_args()

    # Read from file or stdin
    if args.param:
        with open(args.param, 'r') as param_file:
            try:
                param = yaml.load(param_file, Loader=yaml.FullLoader)
            except yaml.YAMLError as exc:
                print(exc)
                return
    else:
        try:
            param = yaml.load(sys.stdin, Loader=yaml.FullLoader)
        except yaml.YAMLError as exc:
            print(exc)
            return

    dimension = param["map"]["dimensions"]
    obstacles = param["map"]["obstacles"]
    agents = param['agents']

    env = Environment(dimension, agents, obstacles)

    # Searching
    cbs = CBS(env)
    solution = cbs.search()
    if not solution:
        print("Solution not found", file=sys.stderr)
        return

    # Write to file or stdout
    output = dict()
    output["schedule"] = solution
    output["cost"] = env.compute_solution_cost(solution)

    if args.output:
        with open(args.output, 'w') as output_yaml:
            yaml.safe_dump(output, output_yaml)
    else:
        yaml.safe_dump(output, sys.stdout)

if __name__ == "__main__":
    main()   

