import argparse
import yaml
from bisect import bisect

#State class reperesnts a state within a search
class State():
    def __init__(self, position=(-1,-1), t=0, interval=(0,float('inf'))):
        self.position = tuple(position) # Position of state
        self.time = t # Time at whcih agent arrives at this position
        self.interval = interval # Safe interval during which position is accessible without collisions
        
class SippGrid(object):
    def __init__(self):
        self.interval_list = [(0, float('inf'))]
        self.f = float('inf') #used to calculate estimated total from a point to the end as = g at that point + heuristic from point to goal
        self.g = float('inf') #used to calculate diatnce so far
        self.parent_state = State()
        
    def split_interval(self, t, last_t = False):
        """ Function to generate safe-intervals for a given state 
            t -> the time at which the obstacle arrives in this state
            last_t -> an indicator that this is the last movement of the obstacle
            meaning if last_t is false then in the next second it will move somewhere else
            if last_t is true then it will continue to stay at this state
        """
        for interval in self.interval_list:
            if last_t:
                # If last_t is true then safe interval is from interwal will be only till t-1
                if t<=interval[0]:
                    self.interval_list.remove(interval)
                elif t>interval[1]:
                    continue
                else:
                    self.interval_list.remove(interval)
                    self.interval_list.append((interval[0], t-1))
            else:
                # If last_t is false then safe interval is from interwal will be 
                # from 0 till t-1 and from t+1 till end of interval
                if t == interval[0]:
                    self.interval_list.remove(interval)
                    if t+1 <= interval[1]:
                        self.interval_list.append((t+1, interval[1]))
                elif t == interval[1]:
                    self.interval_list.remove(interval)
                    if t-1 <= interval[0]:
                        self.interval_list.append((interval[0],t-1))
                elif bisect(interval,t) == 1:
                    self.interval_list.remove(interval)
                    self.interval_list.append((interval[0], t-1))
                    self.interval_list.append((t+1, interval[1]))
            self.interval_list.sort()
            
class SippGraph(object):
    def __init__(self, map):
        self.map = map
        self.dimensions = map["map"]["dimensions"] #gets dimensions from the yaml input file

        self.obstacles = [tuple(v) for v in map["map"]["obstacles"]] #gets obstacles from the yaml input file
        self.dyn_obstacles = map["dynamic_obstacles"]

        self.sipp_graph = {}
        self.init_graph()
        self.init_intervals()
        
    def init_graph(self):
        """ Sets up an SippGrid instance for each cell in the graph """
        for i in range(self.dimensions[0]):
            for j in range(self.dimensions[1]):
                grid_dict = {(i,j):SippGrid()}
                self.sipp_graph.update(grid_dict)
                
    def init_intervals(self):
        if not self.dyn_obstacles: return
        for schedule in self.dyn_obstacles.values():
            # for location in schedule:
            for i in range(len(schedule)):
                location = schedule[i]
                last_t = i == len(schedule)-1

                position = (location["x"],location["y"])
                t = location["t"]

                self.sipp_graph[position].split_interval(t, last_t)
                # print(str(position) + str(self.sipp_graph[position].interval_list)) 
                
    def is_valid_position(self, position):
        dim_check = position[0] in range(self.dimensions[0]) and  position[1] in range(self.dimensions[1])
        obs_check = position not in self.obstacles
        return dim_check and obs_check

    def get_valid_neighbours(self, position):
        neighbour_list = []

        up = (position[0], position[1]+1)
        if self.is_valid_position(up): neighbour_list.append(up)

        down = (position[0], position[1]-1)
        if self.is_valid_position(down): neighbour_list.append(down)

        left = (position[0]-1, position[1])
        if self.is_valid_position(left): neighbour_list.append(left)

        right = (position[0]+1, position[1])
        if self.is_valid_position(right): neighbour_list.append(right)

        return neighbour_list

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("map", help="input file containing map and dynamic dyn_obstacles")
    args = parser.parse_args()
    
    with open(args.map, 'r') as map_file:
        try:
            map = yaml.load(map_file, Loader=yaml.FullLoader)
        except yaml.YAMLError as exc:
            print(exc)

    graph = SippGraph(map)

if __name__ == "__main__":
    main()