#!/bin/bash
set -e
source install/setup.bash
ros2 launch my_bot launch_robots_with_dynamic_obs.launch.py 
#ros2 launch my_bot launch_robots_with_static_obs.launch.py 

