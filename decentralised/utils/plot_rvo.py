"""
Simple plotter for multiple moving robots
"""

import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Circle
import numpy as np

def plot_multi_robot(robots, robot_radius, num_steps, sim_time, filename=None):
    """
    robots: list of np.array (each (4, num_steps)) -> [x, y, vx, vy] over time
    robot_radius: radius of each robot
    num_steps: total number of steps
    sim_time: total simulation time
    filename: if given, will save the animation
    """

    fig, ax = plt.subplots()
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 20)
    ax.set_aspect('equal')
    ax.grid(True)

    # Create patches for each robot
    robot_patches = []
    for robot in robots:
        patch = Circle((robot[0, 0], robot[1, 0]), robot_radius, facecolor='blue', edgecolor='black')
        robot_patches.append(patch)

    # Trajectories
    lines = []
    for _ in robots:
        line, = ax.plot([], [], linestyle='--')
        lines.append(line)

    def init():
        for patch in robot_patches:
            patch.center = (0, 0)
            ax.add_patch(patch)
        for line in lines:
            line.set_data([], [])
        return robot_patches + lines

    def animate(i):
        for idx, robot in enumerate(robots):
            x, y = robot[0, i], robot[1, i]
            robot_patches[idx].center = (x, y)
            lines[idx].set_data(robot[0, :i+1], robot[1, :i+1])
        return robot_patches + lines

    ani = animation.FuncAnimation(
        fig, animate, frames=num_steps, interval=sim_time/num_steps*1000, blit=True, init_func=init
    )

    if filename:
        ani.save(filename, writer='ffmpeg', fps=30)
    else:
        plt.show()
