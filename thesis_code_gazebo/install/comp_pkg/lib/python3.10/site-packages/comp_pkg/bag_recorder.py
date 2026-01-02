#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import subprocess
import datetime
import os
from nav_msgs.msg import Odometry


class BagRecorderNode(Node):
    def __init__(self):
        super().__init__('bag_recorder')

        # Define topics to record
        self.topics = [
            #desired velocity for robots
            "/cmd_vel_fuzzy",
            "/robot0_0/cmd_vel",
            "/robot0_1/cmd_vel", "/robot1_0/cmd_vel", "/robot1_1/cmd_vel",
            # estimation of leader linear vel
            #Float32 type
            "/robot0_1/v_hat", "/robot1_0/v_hat", "/robot1_1/v_hat",
            # estimation of leader heading
            #Float32 type
            "/robot0_1/yaw_hat", "/robot1_0/yaw_hat", "/robot1_1/yaw_hat",
            # leader heading
            #Float32 type
            "/robot0_0/yaw_deg",
            # followers heading
            "/robot0_1/yaw_deg", "/robot1_0/yaw_deg", "/robot1_1/yaw_deg", 
            #odometry of robots
            "/robot0_0/odom", "/robot0_1/odom", "/robot1_0/odom", "/robot1_1/odom",
            # odometry of rectangular object
            #type: Odometry
            '/odom',
            #type: global path 
            '/global_path_nav2',
            #type: Odometry
            "/dynamic_obs/odom",

        ]

        # Create a custom folder name with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        #self.bag_name = "map_3_static_obs"
        self.bag_name = f"map_4_dynamic_obs_{timestamp}"

        # Command for ros2 bag record
        cmd = ["ros2", "bag", "record", "-o", self.bag_name] + self.topics
        self.get_logger().info(f"Starting ros2 bag record → {self.bag_name}")

        # Launch as subprocess
        self.process = subprocess.Popen(cmd)

    def destroy_node(self):
        # When shutting down, stop the recording process
        self.get_logger().info("Stopping ros2 bag record...")
        self.process.terminate()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = BagRecorderNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()
