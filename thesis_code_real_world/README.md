# Actual Differential Drive Robots and Object Transportation

Overview

This repository contains ROS 2 packages designed to connect and control real differential drive robots equipped with IMU sensors, wheel encoders, and ESP32 microcontrollers.
These robots can cooperatively transport a rectangular pallet via passive link mechanisms.
This repository contains hardware codes on esp32 too.

## build
colcon build
source install/setup.bash

## differential drive robots
Each robot uses:
- An ESP32 microcontroller for communication and control
- IMU and encoder feedback for state estimation
- Passive links to attach to and move a rectangular pallet

<img width="341" height="203" alt="diff_drive_real_robot" src="https://github.com/user-attachments/assets/6762cb2e-1928-416d-996b-be1ca8c37b60" />

<img width="821" height="340" alt="real_wheel_explodedd_wheel_coupling_motor" src="https://github.com/user-attachments/assets/f01fabff-ee40-40c6-a8ba-95210cc0a94a" />

<img width="870" height="648" alt="rout" src="https://github.com/user-attachments/assets/a0d2eeef-583a-4fb2-a1ff-93677e225f5d" />

<img width="528" height="564" alt="g7" src="https://github.com/user-attachments/assets/d9d1e2d0-fdd5-4373-8853-ac3475a24771" />


## rectangular object
The rectangular object being transported is equipped with a Kinect depth camera, used for visual SLAM and visual odometry via the rtabmap package.

<img width="290" height="206" alt="rect_obj_real" src="https://github.com/user-attachments/assets/35f26d86-a5f2-4626-a83f-df752f1400ba" />



## ros2 packages
### imu_pkg

- Collects IMU data from each robot’s ESP32.
- Processes IMU data using the madgwick_filter package.
- Publishes the estimated orientation of each robot.

### esp32_bridge

- Handles communication between each robot’s ESP32 and the central computer.
- Receives desired velocity commands and transmits them to the robot controllers.
- Also collects sensor feedback for monitoring and control.

### mapping
Mapping is performed using RTAB-Map for visual SLAM and localization.
To start mapping:

actual_robot_mapping.sh 

To save the generated map:

actual_robot_map_saving.sh

### transporting the object:
Start the web command node so that the user can define robot goals:

ros2 run esp32_bridge web_command

then run:

actual_robot_localising_and_teleop.sh

<img width="353" height="281" alt="rtab" src="https://github.com/user-attachments/assets/30759fac-e545-4667-8c41-12c1e91baee4" />


<img width="995" height="715" alt="real_place" src="https://github.com/user-attachments/assets/602b1429-6ac7-4cdb-96b8-f68f52072fca" />

<img width="771" height="720" alt="3d_map" src="https://github.com/user-attachments/assets/b454e70f-9420-4e65-b719-d7f857e49dee" />

<img width="1603" height="637" alt="map_global_path" src="https://github.com/user-attachments/assets/72ed7249-cb47-4c87-a53b-5f1931387599" />


### codes on esp folder

The esp folder contains:
- PID motor control code for each wheel
- A simple Kalman filter for initial state estimation and noise reduction

