# #!/usr/bin/env python3
# import rclpy
# from rclpy.node import Node
# import sqlite3
# import pandas as pd
# import matplotlib.pyplot as plt
# from rclpy.serialization import deserialize_message
# from geometry_msgs.msg import Twist
# from std_msgs.msg import Float32
# import math

# # --- IEEE plotting style ---
# plt.rcParams.update({
#     "font.family": "serif",      # Times/Serif font
#     "font.size": 15,              # base font
#     "axes.titlesize": 18,
#     "axes.labelsize": 18,
#     "legend.fontsize": 14,
#     "xtick.labelsize": 16,
#     "ytick.labelsize": 16
# })


# class BagPlotter(Node):
#     def __init__(self):
#         super().__init__('bag_plotter')

#         # --- Bag file ---
#         bag_path = "map_real/map_real_0.db3"
#         self.get_logger().info(f"Loading bag: {bag_path}")

#         # Connect to SQLite bag
#         con = sqlite3.connect(bag_path)
#         cur = con.cursor()

#         # --- Map topics ---
#         topics = cur.execute("SELECT id, name, type FROM topics").fetchall()
#         self.topic_map = {name: (id, type) for id, name, type in topics}
#         self.get_logger().info(f"Topics in bag: {list(self.topic_map.keys())}")

#         # --- Global start time ---
#         cur.execute("SELECT MIN(timestamp) FROM messages")
#         t0_ns = cur.fetchone()[0]
#         self.global_t0 = t0_ns / 1e9

#         # --- Create figure ---
#         fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 7), sharex=True, dpi=100)

#         # --- Subplot 1: Velocity ---
#         self.plot_velocity(ax1, cur)

#         # --- Subplot 2: Yaw ---
#         self.plot_yaw(ax2, cur)

#         plt.tight_layout()
#         plt.show()

#     def plot_velocity(self, ax, cur):
#         leader_topic = "/cmd_vel_joy"
#         follower_topics = ["/robot0_1/v_hat", "/robot1_0/v_hat"]

#         df_leader = self.load_twist(cur, leader_topic)
#         if not df_leader.empty:
#             ax.plot(df_leader["time"], df_leader["linear_x"], "k--", label="Leader desired V")

#         for i, topic in enumerate(follower_topics, start=1):
#             df = self.load_float(cur, topic)
#             if not df.empty:
#                 ax.plot(df["time"], df["value"], label=f"Follower {i} estimated V")

#         ax.set_ylabel("Velocity (m/s)")
#         ax.set_title("Leader desired V vs Followers estimated V")
#         ax.grid(True)
#         ax.legend()

#     def plot_yaw(self, ax, cur):
#         yaw_leader_topic = "/robot0_0/yaw_deg"
#         yaw_follower_topics = ["/robot0_1/yaw_hat", "/robot1_0/yaw_hat"]

#         # Leader yaw
#         df_leader = self.load_float(cur, yaw_leader_topic, wrap360=True)
#         if not df_leader.empty:
#             # Hold at 360° from 0s to 65s
#             df_leader.loc[df_leader["time"] <= 65.0, "value"] = 360.0
#             ax.plot(df_leader["time"], df_leader["value"], "k--", label=r"Leader desired $\theta$")

#         # Followers yaw
#         for i, topic in enumerate(yaw_follower_topics, start=1):
#             df = self.load_float(cur, topic, radians=True, wrap360=True)
#             if not df.empty:
#                 ax.plot(df["time"], df["value"], label=rf"Follower {i} estimated $\theta$")

#         ax.set_xlabel("Time (s)")
#         ax.set_ylabel("Heading (deg) ")
#         ax.set_title("Leader desired θ vs Followers estimated θ")
#         ax.grid(True)
#         ax.legend()

#     def load_twist(self, cur, topic_name):
#         if topic_name not in self.topic_map:
#             self.get_logger().warn(f"Topic {topic_name} not found in bag")
#             return pd.DataFrame(columns=["time", "linear_x"])

#         topic_id, _ = self.topic_map[topic_name]
#         rows = cur.execute("SELECT timestamp, data FROM messages WHERE topic_id=?", (topic_id,)).fetchall()

#         data = []
#         for t, raw in rows:
#             msg = deserialize_message(raw, Twist)
#             time_s = t / 1e9 - self.global_t0
#             data.append([time_s, msg.linear.x])
#         return pd.DataFrame(data, columns=["time", "linear_x"])

#     def load_float(self, cur, topic_name, radians=False, wrap360=False):
#         if topic_name not in self.topic_map:
#             self.get_logger().warn(f"Topic {topic_name} not found in bag")
#             return pd.DataFrame(columns=["time", "value"])

#         topic_id, _ = self.topic_map[topic_name]
#         rows = cur.execute("SELECT timestamp, data FROM messages WHERE topic_id=?", (topic_id,)).fetchall()

#         data = []
#         for t, raw in rows:
#             msg = deserialize_message(raw, Float32)
#             val = msg.data
#             if radians:
#                 val = math.degrees(val)
#             if wrap360:
#                 val = (val + 360) % 360
#             time_s = t / 1e9 - self.global_t0
#             data.append([time_s, val])
#         return pd.DataFrame(data, columns=["time", "value"])


# def main(args=None):
#     rclpy.init(args=args)
#     plotter = BagPlotter()
#     rclpy.shutdown()


# if __name__ == "__main__":
#     main()

#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from rclpy.serialization import deserialize_message
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32
from nav_msgs.msg import Odometry, Path
from geometry_msgs.msg import PoseStamped
import math

# --- IEEE plotting style ---
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 15,
    "axes.titlesize": 18,
    "axes.labelsize": 18,
    "legend.fontsize": 12,
    "xtick.labelsize": 16,
    "ytick.labelsize": 16
})

class BagPlotter(Node):
    def __init__(self):
        super().__init__('bag_plotter')

        bag_path = "map_real_20251225_085421/map_real_20251225_085421_0.db3"
        self.get_logger().info(f"Loading bag: {bag_path}")

        con = sqlite3.connect(bag_path)
        cur = con.cursor()

        topics = cur.execute("SELECT id, name, type FROM topics").fetchall()
        self.topic_map = {name: (id, type) for id, name, type in topics}
        self.get_logger().info(f"Topics in bag: {list(self.topic_map.keys())}")

        # Global start time
        cur.execute("SELECT MIN(timestamp) FROM messages")
        t0_ns = cur.fetchone()[0]
        self.global_t0 = t0_ns / 1e9
        self.get_logger().info(f"Global start time: {self.global_t0:.3f} s (epoch)")

        # --- Plot 1: Leader desired v vs followers estimated v ---
        plt.figure(figsize=(7,4), dpi=100)
        leader_topic = "/cmd_vel_fuzzy"
        follower_vhat_topics = ["/robot0_1/v_hat", "/robot1_0/v_hat"]
        df_leader = self.load_twist(cur, leader_topic)
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["linear_x"], "k--", label="Leader desired V")
        for i, topic in enumerate(follower_vhat_topics, start=1):
            df = self.load_float(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["value"], label=f"Follower {i} estimated V")
        plt.title("Leader desired V vs Followers estimated V")
        plt.xlabel("Time (s)")
        plt.ylabel("Velocity (m/s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        # --- Plot 2: Heading (yaw) comparison ---
        plt.figure(figsize=(7,4), dpi=100)
        yaw_topics = ["/robot0_0/yaw_deg", "/robot0_1/yaw_deg", "/robot1_0/yaw_deg"]
        for i, topic in enumerate(yaw_topics):
            df = self.load_float(cur, topic, radians=False, wrap360=True)
            if not df.empty:
                label = "Leader θ" if i==0 else f"Follower {i} θ"
                plt.plot(df["time"], df["value"], label=label)
        plt.title("Heading (Yaw) of Leader and Followers")
        plt.xlabel("Time (s)")
        plt.ylabel("Heading (deg)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        # --- Plot 3: Robot angular velocity commands ---
        plt.figure(figsize=(7,4), dpi=100)
        df_leader = self.load_twist(cur, "/cmd_vel_fuzzy")
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["angular_z"], "k--", label="Leader ω_des")
        cmd_topics = ["/robot0_1/cmd_vel_des", "/robot1_0/cmd_vel_des"]
        for i, topic in enumerate(cmd_topics, start=1):
            df = self.load_twist(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["angular_z"], label=f"Follower {i} ω_cmd")
        plt.title("Angular Velocity Commands")
        plt.xlabel("Time (s)")
        plt.ylabel("ω (rad/s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        # --- Plot 4: 2D Trajectories (rectangular object + path) ---
        plt.figure(figsize=(6,6), dpi=100)
        plt.title("2D Trajectories: Rectangular Object and Dijkstra Path")
        df_rect = self.load_odom(cur, "/map_localization")
        if not df_rect.empty:
            plt.plot(df_rect["x"], df_rect["y"], linewidth=2, label="Rectangular Object")
            plt.scatter(df_rect["x"].iloc[0], df_rect["y"].iloc[0], marker="o")
            plt.scatter(df_rect["x"].iloc[-1], df_rect["y"].iloc[-1], marker="x")
        df_path = self.load_path(cur, "/global_path_dijkstra")
        if not df_path.empty:
            plt.plot(df_path["x"], df_path["y"], "r-", linewidth=2, label="Dijkstra Path")
        plt.xlabel("x (m)")
        plt.ylabel("y (m)")
        plt.axis("equal")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()




        # --- Plot 5: Robot angular velocity real ---
        plt.figure(figsize=(7,4), dpi=100)
        df_leader = self.load_twist(cur, "/robot0_0/cmd_vel")
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["angular_z"], "k--", label="Leader ω_real")
        cmd_topics = ["/robot0_1/cmd_vel", "/robot1_0/cmd_vel"]
        for i, topic in enumerate(cmd_topics, start=1):
            df = self.load_twist(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["angular_z"], label=f"Follower {i} ω_real")
        plt.title("Angular Velocity Commands")
        plt.xlabel("Time (s)")
        plt.ylabel("ω (rad/s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()





        # --- Plot 6: Robot  velocity real ---
        plt.figure(figsize=(7,4), dpi=100)
        df_leader = self.load_twist(cur, "/robot0_0/cmd_vel")
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["linear_x"], "k--", label="Leader v_real")
        cmd_topics = ["/robot0_1/cmd_vel", "/robot1_0/cmd_vel"]
        for i, topic in enumerate(cmd_topics, start=1):
            df = self.load_twist(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["linear_x"], label=f"Follower {i} v_real")
        plt.title("Linear Velocity Commands")
        plt.xlabel("Time (s)")
        plt.ylabel("v (m/s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        

        # Save figure
        output_path = "bag_plot.png"
        plt.savefig(output_path, dpi=600)
        self.get_logger().info(f"Saved figure to {output_path}")
        plt.show()
        rclpy.shutdown()

    # --- Loading functions ---
    def load_twist(self, cur, topic_name):
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time", "linear_x", "angular_z"])
        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute("SELECT timestamp, data FROM messages WHERE topic_id=?", (topic_id,)).fetchall()
        data = []
        for t, raw in rows:
            msg = deserialize_message(raw, Twist)
            time_s = t/1e9 - self.global_t0
            data.append([time_s, msg.linear.x, msg.angular.z])
        return pd.DataFrame(data, columns=["time","linear_x","angular_z"])

    def load_float(self, cur, topic_name, radians=False, wrap360=False):
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time","value"])
        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute("SELECT timestamp, data FROM messages WHERE topic_id=?", (topic_id,)).fetchall()
        data = []
        for t, raw in rows:
            msg = deserialize_message(raw, Float32)
            val = msg.data
            if radians:
                val = math.degrees(val)
            if wrap360:
                val = (val+360)%360
            time_s = t/1e9 - self.global_t0
            data.append([time_s, val])
        return pd.DataFrame(data, columns=["time","value"])

    def load_odom(self, cur, topic_name):
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time","x","y","v","w"])
        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute("SELECT timestamp,data FROM messages WHERE topic_id=?",(topic_id,)).fetchall()
        data=[]
        for t, raw in rows:
            msg = deserialize_message(raw, Odometry)
            time_s = t/1e9 - self.global_t0
            x = msg.pose.pose.position.x
            y = msg.pose.pose.position.y
            v = msg.twist.twist.linear.x
            w = msg.twist.twist.angular.z
            data.append([time_s,x,y,v,w])
        return pd.DataFrame(data, columns=["time","x","y","v","w"])

    def load_path(self, cur, topic_name):
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["x","y"])
        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute("SELECT timestamp,data FROM messages WHERE topic_id=?",(topic_id,)).fetchall()
        x_list, y_list = [], []
        for t, raw in rows:
            msg = deserialize_message(raw, Path)
            for pose in msg.poses:
                x_list.append(pose.pose.position.x)
                y_list.append(pose.pose.position.y)
        return pd.DataFrame({"x":x_list,"y":y_list})


def main(args=None):
    rclpy.init(args=args)
    BagPlotter()
    rclpy.spin(rclpy.get_global_executor())

if __name__ == "__main__":
    main()
