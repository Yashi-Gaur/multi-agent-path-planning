import sys
sys.path.insert(0, '../')
import yaml
import argparse

from scheduling.tpg import TemporalPlanGraph
from scheduling.stn import SimpleTemporalNetwork
from scheduling.minimize import OptimizationClass

class DeadlineTPG(TemporalPlanGraph):
    pass  # If needed: add deadline-specific structure

class DeadlineSTN(SimpleTemporalNetwork):
    def __init__(self, tpg, agent_deadlines):
        super().__init__(tpg)
        self.agent_deadlines = agent_deadlines
        self.apply_deadlines()

    def apply_deadlines(self):
        for vertex in self.tpg.final_states:
            agent = vertex.agent
            if agent in self.agent_deadlines:
                deadline = self.agent_deadlines[agent]
                self.add_constraint(self.start_vertex, vertex, 0, deadline)

class DeadlineOptimizer(OptimizationClass):
    def __init__(self, stn, agent_deadlines, penalty_weight=5):
        super().__init__(stn)
        self.agent_deadlines = agent_deadlines
        self.penalty_weight = penalty_weight

    def get_cost_matrix(self):
        A = [0.0] * len(self.vertices)
        for i, v in enumerate(self.vertices):
            if v.agent in self.agent_deadlines and v in self.stn.tpg.final_states:
                A[i] = 1 + self.penalty_weight
            elif v.agent == 'end':
                A[i] = 1
        return A
    
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", help="input plan file from CBS")
    parser.add_argument("output", help="output file for refined schedule")
    parser.add_argument("--deadline", help="YAML file with agent deadlines", required=False)
    args = parser.parse_args()

    with open(args.plan, 'r') as plan_file:
        plan = yaml.load(plan_file, Loader=yaml.FullLoader)

    agent_deadlines = plan.get("deadline", {})

    tpg = TemporalPlanGraph(plan['schedule'])
    stn = DeadlineSTN(tpg, agent_deadlines)
    opt = DeadlineOptimizer(stn, agent_deadlines)
    schedule = opt.generate_schedule()

    output = {"schedule": schedule}
    with open(args.output, 'w') as outfile:
        yaml.safe_dump(output, outfile)
    print("Deadline-aware schedule created.")

if __name__ == "__main__":
    main()
