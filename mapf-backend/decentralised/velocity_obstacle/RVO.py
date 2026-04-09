import sys
sys.path.insert(0, '../')
import numpy as np
import matplotlib.pyplot as plt
from utils.plot_rvo import plot_multi_robot

# Parameters
SIM_TIME = 10.0
TIMESTEP = 0.1
NUMBER_OF_TIMESTEPS = int(SIM_TIME / TIMESTEP)
ROBOT_RADIUS = 0.5
VMAX = 2.0

# Robot initialization
NUM_ROBOTS = 10
starts = np.array([
    [0, 0],
    [2, 0],
    [0, 5],
    [7, 0],
    [10, 5],
    [5, 20],
    [10, 18],
    [0, 15],
    [1, 20],
    [10, 15],
], dtype=float)

goals = np.array([
    [10, 10],
    [0, 10],
    [10, 20],
    [7, 10],
    [0, 6],
    [0, 5],
    [6, 0],
    [4, 0],
    [0, 12],
    [5, 20],
], dtype=float)

robot_states = np.hstack((starts, np.zeros_like(starts)))  # [x, y, vx, vy]
robot_trajectories = np.zeros((NUM_ROBOTS, 4, NUMBER_OF_TIMESTEPS))


def compute_desired_velocity(p, goal):
    direction = goal - p
    dist = np.linalg.norm(direction)
    if dist > 1e-3:
        return VMAX * direction / dist
    else:
        return np.zeros(2)


def create_constraints(translation, angle, side):
    origin = np.array([0, 0, 1])
    point = np.array([np.cos(angle), np.sin(angle)])
    line = np.cross(origin, point)
    line = translate_line(line, translation)

    if side == "left":
        line *= -1

    A = line[:2]
    b = -line[2]
    return A, b


def translate_line(line, translation):
    matrix = np.eye(3)
    matrix[2, :2] = -translation[:2]
    return matrix @ line


def check_inside(v, Amat, bvec):
    v_out = []
    for i in range(v.shape[1]):
        if not ((Amat @ v[:, i] < bvec).all()):
            v_out.append(v[:, i])
    return np.array(v_out).T


def check_constraints(v_sample, Amat, bvec):
    for i in range(int(len(bvec) / 2)):
        v_sample = check_inside(v_sample, Amat[2 * i:2 * i + 2, :], bvec[2 * i:2 * i + 2])
    return v_sample


def compute_velocity(robot_idx, robot_states, goals):
    pA = robot_states[robot_idx, :2]
    vA = robot_states[robot_idx, 2:]

    number_of_others = NUM_ROBOTS - 1
    Amat = np.empty((number_of_others * 2, 2))
    bvec = np.empty((number_of_others * 2))

    cnt = 0
    for j in range(NUM_ROBOTS):
        if j == robot_idx:
            continue

        pB = robot_states[j, :2]
        vB = robot_states[j, 2:]

        dispBA = pA - pB
        distBA = np.linalg.norm(dispBA)
        thetaBA = np.arctan2(dispBA[1], dispBA[0])

        if 2.2 * ROBOT_RADIUS > distBA:
            distBA = 2.2 * ROBOT_RADIUS

        phi_obst = np.arcsin(2.2 * ROBOT_RADIUS / distBA)
        phi_left = thetaBA + phi_obst
        phi_right = thetaBA - phi_obst

        translation = (vA + vB) / 2  # <-- Reciprocal term

        Atemp, btemp = create_constraints(translation, phi_left, "left")
        Amat[cnt * 2, :] = Atemp
        bvec[cnt * 2] = btemp

        Atemp, btemp = create_constraints(translation, phi_right, "right")
        Amat[cnt * 2 + 1, :] = Atemp
        bvec[cnt * 2 + 1] = btemp

        cnt += 1

    v_desired = compute_desired_velocity(pA, goals[robot_idx])

    # Search space
    th = np.linspace(0, 2 * np.pi, 20)
    vel = np.linspace(0, VMAX, 5)
    vv, thth = np.meshgrid(vel, th)
    vx_sample = (vv * np.cos(thth)).flatten()
    vy_sample = (vv * np.sin(thth)).flatten()
    v_sample = np.stack((vx_sample, vy_sample))

    v_satisfying_constraints = check_constraints(v_sample, Amat, bvec)

    if v_satisfying_constraints.shape[1] == 0:
        return np.zeros(2)  # No safe velocity found (deadlock)

    diffs = v_satisfying_constraints - v_desired.reshape(2, 1)
    norm = np.linalg.norm(diffs, axis=0)
    min_index = np.argmin(norm)
    cmd_vel = v_satisfying_constraints[:, min_index]

    return cmd_vel


# Main Simulation Loop
for t in range(NUMBER_OF_TIMESTEPS):
    for i in range(NUM_ROBOTS):
        # Check if the robot is near its goal
        if np.linalg.norm(robot_states[i, :2] - goals[i, :2]) < 0.1:
            v = np.zeros(2)  # Stop robot i if it's close to the goal
        else:
            # Compute desired velocity for robot i if it is not yet at the goal
            v = compute_velocity(i, robot_states, goals)

        # Update the robot's state
        robot_states[i, :2] += v * TIMESTEP
        robot_states[i, 2:] = v  # Update velocity

        # Store robot trajectory
        robot_trajectories[i, :, t] = robot_states[i, :]

# Visualization
plot_multi_robot(robot_trajectories, ROBOT_RADIUS, NUMBER_OF_TIMESTEPS, SIM_TIME)

