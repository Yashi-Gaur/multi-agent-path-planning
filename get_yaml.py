import csv
import yaml

# Define your input file
input_file = 'layout.csv'  # Change this to your actual input file name or path

# Initialize containers
obstacles = []
agents = {}

# Read CSV and process
with open(input_file, newline='') as csvfile:
    reader = csv.reader(csvfile)
    for row_idx, row in enumerate(reader):
        for col_idx, val in enumerate(row):
            x = val.strip()

            if x == '1':
                obstacles.append((row_idx, col_idx))
            elif x != '0':
                x_int = int(x)
                agent_id = x_int // 2 - 1

                if agent_id not in agents:
                    agents[agent_id] = {'start': None, 'goal': None}

                if x_int % 2 == 0:
                    agents[agent_id]['start'] = [row_idx, col_idx]
                else:
                    agents[agent_id]['goal'] = [row_idx, col_idx]

# Write obstacles to file
with open('obstacles_rec.yaml', 'w') as f:
    f.write("obstacles:\n")
    for tup in obstacles:
        f.write(f"  - !!python/tuple [{tup[0]}, {tup[1]}]\n")
    
    agents = dict(sorted(agents.items()))
    f.write("\nagents:\n")
    for agent_id, pos in agents.items():
        f.write(f"  - name: agent{agent_id}\n")
        f.write(f"    start: [{pos['start'][0]}, {pos['start'][1]}]\n")
        f.write(f"    goal: [{pos['goal'][0]}, {pos['goal'][1]}]\n")