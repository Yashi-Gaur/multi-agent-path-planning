from cbs_old import CBS, Environment, State, Location, Constraints, HighLevelNode
from copy import deepcopy
from a_star import AStar

class MultiWaypointEnvironment(Environment):
    def __init__(self, dimension, agents, obstacles):
        self.dimension = dimension
        self.obstacles = obstacles
        
        self.agents = agents
        
        self.agent_dict = {}
        self.make_multi_agent_dict()
        # print(self.agent_dict)
        self.constraints = Constraints()
        self.constraint_dict = {}

        self.a_star = AStar(self)

    def make_multi_agent_dict(self):
        for agent in self.agents:
            name = agent['name']
            start_state = State(0, Location(*agent['start']))
            waypoints = [Location(*loc) for loc in agent.get('waypoints', [])]
            self.agent_dict[name] = {
                'start': start_state,
                'waypoints': waypoints
            }

    def plan_through_waypoints(self, agent_name, locs):
        # print(locs)
        waypoints = locs['waypoints']
        current_state = locs['start']
        full_path = []

        for waypoint in waypoints:
            self.agent_dict[agent_name] = {'start': current_state, 'goal': State(0, waypoint)}
            segment = self.a_star.search(agent_name)
            if not segment:
                return None
            if full_path:
                segment = segment[1:]  # Skip overlapping time
            full_path.extend(segment)
            current_state = segment[-1]  # Update for next segment
        return full_path

    def compute_solution(self):
        self.make_multi_agent_dict()
        solution = {}
        for agent, locs in self.agent_dict.items():
            self.constraints = self.constraint_dict.setdefault(agent, Constraints())
            path = self.plan_through_waypoints(agent,locs)
            if not path:
                return False
            solution[agent] = path
        return solution

class MultiWaypointCBS(CBS):
    def __init__(self, environment):
        super().__init__(environment)

    def search(self):
        start = HighLevelNode()
        start.constraint_dict = {}
        for agent in self.env.agent_dict.keys():
            start.constraint_dict[agent] = Constraints()
        start.solution = self.env.compute_solution()
        if not start.solution:
            return {}
        start.cost = self.env.compute_solution_cost(start.solution)

        self.open_set |= {start}

        while self.open_set:
            P = min(self.open_set, key=lambda node: node.cost)
            self.open_set -= {P}
            self.closed_set |= {P}

            self.env.constraint_dict = P.constraint_dict
            conflict = self.env.get_first_conflict(P.solution)
            if not conflict:
                print("Multi-waypoint CBS: solution found")
                return self.generate_plan(P.solution)

            constraint_dict = self.env.create_constraints_from_conflict(conflict)
            for agent in constraint_dict.keys():
                new_node = deepcopy(P)
                new_node.constraint_dict[agent].add_constraint(constraint_dict[agent])
                self.env.constraint_dict = new_node.constraint_dict
                new_node.solution = self.env.compute_solution()
                if not new_node.solution:
                    continue
                new_node.cost = self.env.compute_solution_cost(new_node.solution)
                if new_node not in self.closed_set:
                    self.open_set |= {new_node}

        return {}
