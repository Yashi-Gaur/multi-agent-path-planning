from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cityblock

class Task:
    def __init__(self, task_id, start, goal, release_time=0, deadline=None):
        self.task_id = task_id
        self.start = start  # Location(x, y)
        self.goal = goal    # Location(x, y)
        self.release_time = release_time
        self.deadline = deadline
        self.assigned_agent = None

class TaskAllocator:
    def __init__(self, agents, tasks, penalty_weight=5):
        self.agents = agents  # List of dicts: {'name': str, 'start': (x, y)}
        self.tasks = tasks    # List of Task objects
        self.penalty_weight = penalty_weight

    def compute_cost_matrix(self):
        n = len(self.agents)
        m = len(self.tasks)
        cost_matrix = [[0.0 for _ in range(m)] for _ in range(n)]

        for i, agent in enumerate(self.agents):
            agent_pos = agent['start']
            for j, task in enumerate(self.tasks):
                to_task = cityblock(agent_pos, (task.start.x, task.start.y))
                task_duration = cityblock((task.start.x, task.start.y), (task.goal.x, task.goal.y))
                arrival_time = to_task + task_duration

                cost = to_task + task_duration

                if task.deadline and arrival_time > task.deadline:
                    cost += self.penalty_weight * (arrival_time - task.deadline)

                cost_matrix[i][j] = cost
        return cost_matrix

    def assign_tasks(self, max_tasks_per_agent=2):
        cost_matrix = self.compute_cost_matrix()
        
        if len(self.tasks) <= len(self.agents):
            # Standard 1:1 assignment
            agent_indices, task_indices = linear_sum_assignment(cost_matrix)
        else:
            # Multi-task assignment
            cost_matrix = self._expand_for_multi_assignment(
                cost_matrix, 
                max_tasks_per_agent
            )
            agent_indices, task_indices = linear_sum_assignment(cost_matrix)
            
        assignments = []
        for i, j in zip(agent_indices, task_indices):
            agent_idx = i % len(self.agents)  # Handle expanded matrix
            agent = self.agents[agent_idx]
            task = self.tasks[j]
            task.assigned_agent = agent['name']
            assignments.append((agent['name'], task))
            print("Assignments:")
            print(f"{agent['name']} → Task {self.tasks[j].task_id}")
            
        return assignments

    def _expand_for_multi_assignment(self, cost_matrix, max_tasks):
        """Duplicate agent rows to allow multiple assignments"""
        expanded = []
        for _ in range(max_tasks):
            expanded.extend(cost_matrix)
        return expanded