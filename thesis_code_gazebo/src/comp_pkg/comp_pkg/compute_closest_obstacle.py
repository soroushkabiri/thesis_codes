# import rclpy
# from rclpy.node import Node
# from nav_msgs.msg import OccupancyGrid, Odometry
# from geometry_msgs.msg import Point
# import math
# from gazebo_msgs.msg import ModelStates

# class ClosestObstacleFinder(Node):
#     def __init__(self):
#         super().__init__('closest_obstacle_finder')

#         self.map_data = None
#         self.occupied_cells = []  # List of (i, j)
#         self.odom_pose = None
#         self.dynamic_obs_pos = None # (x, y)

#         # Publisher for closest obstacle
#         self.closest_obstacle_pub = self.create_publisher(Point, 'closest_obstacle_in_range', 10)

#         # Subscribe once to the global costmap
#         self.create_subscription(OccupancyGrid, '/global_costmap/costmap', self.map_callback, 10)
#         # Subscribe continuously to odometry
#         self.create_subscription(Odometry, '/odom', self.odom_callback, 10)

#         self.subscription = self.create_subscription(ModelStates, '/model_states', self.callback, 10)
#         self.target_name = 'dynamic_obs'
#         # Timer to check closest obstacle every second
#         self.timer = self.create_timer(0.1, self.check_closest_obstacle)

#     def callback(self, msg: ModelStates):
#         if self.target_name in msg.name:
#             idx = msg.name.index(self.target_name)
#             pose = msg.pose[idx]
#             x = pose.position.x
#             y = pose.position.y
#             self.dynamic_obs_pos = (x,y)
#             #self.get_logger().info(f"Dynamic obstacle position: x={x:.3f}, y={y:.3f}")
#         else:
#             self.get_logger().warn_once(f"Model '{self.target_name}' not found in /model_states")

#     def map_callback(self, msg):
#         """Store occupied cells only once."""
#         if self.map_data is not None:
#             return  # Already processed

#         self.map_data = msg
#         width = msg.info.width
#         height = msg.info.height

#         for i in range(height):
#             for j in range(width):
#                 idx = i * width + j
#                 if msg.data[idx] >= 99:  # occupied/lethal
#                     self.occupied_cells.append((i, j))

#         self.get_logger().info(f"Stored {len(self.occupied_cells)} occupied cells from costmap.")

#     def odom_callback(self, msg):
#         """Update robot position."""
#         self.odom_pose = (msg.pose.pose.position.x, msg.pose.pose.position.y)

#     def check_closest_obstacle(self):
#         """Check closest obstacle within 2 meters radius and publish it."""
#         if self.map_data is None or self.odom_pose is None or not self.occupied_cells:
#             return

#         width = self.map_data.info.width
#         resolution = self.map_data.info.resolution
#         origin_x = self.map_data.info.origin.position.x
#         origin_y = self.map_data.info.origin.position.y

#         robot_x, robot_y = self.odom_pose
#         min_dist = float('inf')
#         closest_cell = None

#         for i, j in self.occupied_cells:
#             # Convert cell indices to world coordinates
#             x = origin_x + (j + 0.5) * resolution
#             y = origin_y + (i + 0.5) * resolution
#             dist = math.hypot(x - robot_x, y - robot_y)

#             if dist <= 2.0 and dist < min_dist:  # Only consider obstacles within 2 meters
#                 min_dist = dist
#                 closest_cell = (x, y)

#         if closest_cell:
#             self.get_logger().info(
#                 f"Closest obstacle within 2m: {closest_cell}, distance: {min_dist:.2f} m")

#             # Publish as Point
#             point_msg = Point()
#             point_msg.x = closest_cell[0]
#             point_msg.y = closest_cell[1]
#             point_msg.z = 0.0
#             self.closest_obstacle_pub.publish(point_msg)
#         else:
#             self.get_logger().info("No obstacle within 2 meters.")

# def main(args=None):
#     rclpy.init(args=args)
#     node = ClosestObstacleFinder()
#     rclpy.spin(node)
#     node.destroy_node()
#     rclpy.shutdown()

# if __name__ == "__main__":
#     main()




import rclpy
from rclpy.node import Node
from nav_msgs.msg import OccupancyGrid, Odometry
from geometry_msgs.msg import Point
from gazebo_msgs.msg import ModelStates
import math


class ClosestObstacleFinder(Node):
    def __init__(self):
        super().__init__('closest_obstacle_finder')

        # Storage
        self.map_data = None
        self.occupied_cells = []    # (i, j)
        self.odom_pose = None       # (x, y)
        self.dynamic_obs_pos = None # (x, y)

        # Topics
        self.closest_pub = self.create_publisher(Point, 'closest_obstacle_in_range', 10)

        self.create_subscription(OccupancyGrid, '/global_costmap/costmap',
                                 self.map_callback, 10)
        self.create_subscription(Odometry, '/odom',
                                 self.odom_callback, 10)
        self.create_subscription(ModelStates, '/model_states',
                                 self.model_states_callback, 10)

        self.dynamic_name = 'dynamic_obs'

        # Timer
        self.timer = self.create_timer(0.1, self.check_closest_obstacle)

    # -----------------------
    # Get dynamic obstacle
    # -----------------------
    def model_states_callback(self, msg: ModelStates):
        if self.dynamic_name in msg.name:
            idx = msg.name.index(self.dynamic_name)
            pose = msg.pose[idx]
            self.dynamic_obs_pos = (pose.position.x, pose.position.y)
        else:
            self.dynamic_obs_pos = None

    # -----------------------
    # Get static obstacles from costmap
    # -----------------------
    def map_callback(self, msg):
        if self.map_data is not None:
            return  # Only compute once

        self.map_data = msg
        width = msg.info.width
        height = msg.info.height

        for i in range(height):
            for j in range(width):
                idx = i * width + j
                if msg.data[idx] >= 99:
                    self.occupied_cells.append((i, j))

        self.get_logger().info(f"Loaded {len(self.occupied_cells)} static obstacle cells.")

    # -----------------------
    # Robot odom position
    # -----------------------
    def odom_callback(self, msg):
        self.odom_pose = (
            msg.pose.pose.position.x,
            msg.pose.pose.position.y
        )

    # -----------------------
    # Find closest among:
    # - static obstacles
    # - dynamic obstacle
    # -----------------------
    def check_closest_obstacle(self):
        if self.odom_pose is None:
            return

        robot_x, robot_y = self.odom_pose

        closest_point = None
        min_dist = float('inf')

        # --------------
        # STATIC COSTMAP OBSTACLES
        # --------------
        if self.map_data and self.occupied_cells:
            width = self.map_data.info.width
            resolution = self.map_data.info.resolution
            origin_x = self.map_data.info.origin.position.x
            origin_y = self.map_data.info.origin.position.y

            for i, j in self.occupied_cells:
                x = origin_x + (j + 0.5) * resolution
                y = origin_y + (i + 0.5) * resolution
                dist = math.hypot(x - robot_x, y - robot_y)

                if dist < min_dist and dist <= 2.0:
                    min_dist = dist
                    closest_point = (x, y)

        # --------------
        # DYNAMIC OBSTACLE WITH INFLATION
        # --------------
        
        inflation_radius = 1.3  # meters

        if self.dynamic_obs_pos:
            dx, dy = self.dynamic_obs_pos
            dist_center = math.hypot(dx - robot_x, dy - robot_y)

            if dist_center <= 2.0 + inflation_radius:
                # If robot is inside inflation bubble => closest point is the robot side
                if dist_center <= inflation_radius:
                    inflated_x = robot_x
                    inflated_y = robot_y
                    dist_inflated = 0.0

                else:
                    # Closest point on inflated boundary (circle)
                    ux = (dx - robot_x) / dist_center
                    uy = (dy - robot_y) / dist_center
                    inflated_x = dx - ux * inflation_radius
                    inflated_y = dy - uy * inflation_radius
                    dist_inflated = math.hypot(inflated_x - robot_x, inflated_y - robot_y)

                if dist_inflated < min_dist and dist_inflated <= 2.0:
                    min_dist = dist_inflated
                    closest_point = (inflated_x, inflated_y)


                # min_dist = dist_dyn
                # closest_point = (dx, dy)

        # --------------
        # Publish result
        # --------------
        if closest_point:
            self.get_logger().info(
                f"Closest obstacle <2m: {closest_point}, distance: {min_dist:.2f} m"
            )
            msg = Point()
            msg.x, msg.y = closest_point
            msg.z = 0.0
            self.closest_pub.publish(msg)
        else:
            self.get_logger().info("No obstacle (static or dynamic) within 2 meters.")


def main(args=None):
    rclpy.init(args=args)
    node = ClosestObstacleFinder()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
