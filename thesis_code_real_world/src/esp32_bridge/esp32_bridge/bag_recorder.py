#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import subprocess
import datetime
import os

class BagRecorderNode(Node):
    def __init__(self):
        super().__init__('bag_recorder')

        # Define topics to record
        self.topics = [
            # cmd_vel for robots
            "/cmd_vel_fuzzy",
            "/cmd_vel_joy",
            '/robot0_1/cmd_vel_des','/robot1_0/cmd_vel_des',
            # followers estimation of leaders desired velocity
            #type: Float32
            "/robot0_1/v_hat", "/robot1_0/v_hat",
            # followers estimation of leader orientation
            #type: Float32
            "/robot0_1/yaw_hat", "/robot1_0/yaw_hat",
            # robots orientation
             "/robot0_0/yaw_deg",
             "/robot1_0/yaw_deg","/robot0_1/yaw_deg",
             # rectangular object localization
             # type: Odometry
             '/map_localization','/rtabmap/odom',
             # robots actual velocities (its a mistake that their topic name is cmd_vel)
             '/robot0_0/cmd_vel','/robot0_1/cmd_vel','/robot1_0/cmd_vel',
             # global path build by dijkstra path planner
             # type: Path
             '/global_path_dijkstra',
             # goal sent by web control pannel
             # type: PoseStamped
             '/dijkstra_goal',]

        # Create a custom folder name with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        #self.bag_name = "map_real"
        self.bag_name = f"map_real_{timestamp}"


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



