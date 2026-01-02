#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from rclpy.serialization import deserialize_message
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32
import math
from nav_msgs.msg import Odometry
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped
import os

# --- IEEE plotting style ---
plt.rcParams.update({
    "font.family": "serif",      # Times/Serif font
    "font.size": 15,              # base font
    "axes.titlesize": 18,
    "axes.labelsize": 18,
    "legend.fontsize": 12,
    "xtick.labelsize": 16,
    "ytick.labelsize": 16
})

class BagPlotter(Node):
    def __init__(self):
        super().__init__('bag_plotter')

        # --- Path to your bag file ---
        bag_path = "map_4_dynamic_obs_20260102_123014/map_4_dynamic_obs_20260102_123014_0.db3"
        self.get_logger().info(f"Loading bag: {bag_path}")
        # --- Output directory for figures ---
        output_dir = bag_path + "_pics"
        os.makedirs(output_dir, exist_ok=True)


        # Open bag database
        con = sqlite3.connect(bag_path)
        cur = con.cursor()

        # --- Get topics ---
        topics = cur.execute("SELECT id, name, type FROM topics").fetchall()
        self.topic_map = {name: (id, type) for id, name, type in topics}
        self.get_logger().info(f"Topics in bag: {list(self.topic_map.keys())}")

        # --- Global time zero (earliest message in bag) ---
        cur.execute("SELECT MIN(timestamp) FROM messages")
        t0_ns = cur.fetchone()[0]
        self.global_t0 = t0_ns / 1e9  # ns → s
        self.get_logger().info(f"Global start time: {self.global_t0:.3f} s (epoch)")

        # --- Create one figure with 2 subplots (stacked vertically) ---
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 7), sharex=True, dpi=100)

        # --- Subplot 1: leader cmd_vel vs follower v_hat ---
        leader_topic = "/robot0_0/cmd_vel"
        follower_vhat_topics = [
            "/robot0_1/v_hat",
            "/robot1_0/v_hat",
            "/robot1_1/v_hat",]

        # Leader (Twist)
        df_leader = self.load_twist(cur, leader_topic)

        if not df_leader.empty:
            ax1.plot(
                df_leader["time"].to_numpy().flatten(),
                df_leader["linear_x"].to_numpy().flatten(),
                "k--", 
                label="Leader desired V")

        for i, topic in enumerate(follower_vhat_topics, start=1):
            df = self.load_float(cur, topic)
            if not df.empty:
                ax1.plot(
                    df["time"].to_numpy().flatten(),
                    df["value"].to_numpy().flatten(),
                    label=f"Follower {i} estimated V")

        ax1.set_ylabel("Velocity (m/s)")
        ax1.set_title("Leader desired V vs Followers estimated V")
        ax1.grid(True)
        ax1.legend()

        # --- Subplot 2: yaw comparison ---
        yaw_leader_topic = "/robot0_0/yaw_deg"  # already in degrees
        yaw_hat_topics = [
            "/robot0_1/yaw_hat",
            "/robot1_0/yaw_hat",
            "/robot1_1/yaw_hat",
        ]

        df_leader = self.load_float(cur, yaw_leader_topic, radians=False, wrap360=True)
        if not df_leader.empty:
            ax2.plot(
                df_leader["time"].to_numpy().flatten(),
                df_leader["value"].to_numpy().flatten(),
                "k--", 
                label=r"Leader $\theta$"
            )

        for i, topic in enumerate(yaw_hat_topics, start=1):
            df = self.load_float(cur, topic, radians=True, wrap360=True)
            if not df.empty:
                ax2.plot(
                    df["time"].to_numpy().flatten(),
                    df["value"].to_numpy().flatten(),
                    label=rf"Follower {i} estimated $\theta$"
                )

        ax2.set_xlabel("Time (s)")
        ax2.set_ylabel(r"Heading (deg)")
        ax2.set_title(r"Leader $\theta$ vs Followers estimated $\theta$")
        ax2.grid(True)
        ax2.legend()

        plt.figure(figsize=(7, 4), dpi=100)
        plt.title("Actual Heading of Leader and Followers")

        yaw_topics = [
            "/robot0_0/yaw_deg",
            "/robot0_1/yaw_deg",
            "/robot1_0/yaw_deg",
            "/robot1_1/yaw_deg",
        ]

        for i, topic in enumerate(yaw_topics):
            df = self.load_float(cur, topic, radians=False, wrap360=True)
            if not df.empty:
                label = "Leader θ" if i == 0 else f"Follower {i} θ"
                plt.plot(df["time"], df["value"], label=label)

        plt.ylabel("Heading (deg)")
        plt.xlabel("Time (s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()


        plt.figure(figsize=(7, 4), dpi=100)
        plt.title("Angular Velocity Commands")

        # Leader ω from fuzzy planner
        df_leader = self.load_twist(cur, "/cmd_vel_fuzzy")
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["angular_z"], "k--", label="Leader ω_des")

        # Followers ω from cmd_vel
        cmd_topics = [
            "/robot0_1/cmd_vel",
            "/robot1_0/cmd_vel",
            "/robot1_1/cmd_vel",
        ]

        for i, topic in enumerate(cmd_topics, start=1):
            df = self.load_twist(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["angular_z"], label=f"Follower {i} ω_cmd")

        plt.ylabel("ω (rad/s)")
        plt.xlabel("Time (s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        plt.figure(figsize=(7, 4), dpi=100)
        plt.title("Actual Linear Velocity (Odometry)")

        odom_topics = [
            "/robot0_0/odom",
            "/robot0_1/odom",
            "/robot1_0/odom",
            "/robot1_1/odom",
        ]

        for i, topic in enumerate(odom_topics):
            df = self.load_odom(cur, topic)
            if not df.empty:
                label = "Leader v" if i == 0 else f"Follower {i} v"
                plt.plot(df["time"], df["v"], label=label)

        plt.ylabel("v (m/s)")
        plt.xlabel("Time (s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        plt.figure(figsize=(7, 4), dpi=100)
        plt.title("Actual Angular Velocity (Odometry)")

        for i, topic in enumerate(odom_topics):
            df = self.load_odom(cur, topic)
            if not df.empty:
                label = "Leader ω" if i == 0 else f"Follower {i} ω"
                plt.plot(df["time"], df["w"], label=label)

        plt.ylabel("ω (rad/s)")
        plt.xlabel("Time (s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        plt.figure(figsize=(6, 6), dpi=100)
        plt.title("2D Trajectories: Rectangular Object, Dynamic obs and Nav2 Path")

        # --- Rectangular object odometry ---
        df_rect = self.load_odom(cur, "/odom")
        if not df_rect.empty:
            plt.plot(
                df_rect["x"],
                df_rect["y"],
                linewidth=2,
                label="Rectangular Object Position"
            )
            plt.scatter(df_rect["x"].iloc[0], df_rect["y"].iloc[0], marker="o")  # start
            plt.scatter(df_rect["x"].iloc[-1], df_rect["y"].iloc[-1], marker="x")  # end

        # --- Dynamic obstacle odometry ---
        df_dyn = self.load_odom(cur, "/dynamic_obs/odom")
        if not df_dyn.empty:
            plt.plot(
                df_dyn["x"],
                df_dyn["y"],
                linestyle="--",
                linewidth=2,
                label="Dynamic Obstacle Path"
            )
            plt.scatter(df_dyn["x"].iloc[0], df_dyn["y"].iloc[0], marker="o")
            plt.scatter(df_dyn["x"].iloc[-1], df_dyn["y"].iloc[-1], marker="x")

        # --- Nav2 global path ---
        df_path = self.load_path(cur, "/global_path_nav2")
        if not df_path.empty:
            plt.plot(
                df_path["x"],
                df_path["y"],
                "r-",
                linewidth=2,
                label="Nav2 Global Path"
            )

        plt.xlabel("x (m)")
        plt.ylabel("y (m)")
        plt.axis("equal")          # VERY important for trajectories
        plt.grid(True)
        plt.legend()
        plt.tight_layout()




        # linear velocity command
        plt.figure(figsize=(7, 4), dpi=100)
        plt.title("Linear Velocity Commands")

        # Leader V from fuzzy planner
        df_leader = self.load_twist(cur, "/cmd_vel_fuzzy")
        if not df_leader.empty:
            plt.plot(df_leader["time"], df_leader["linear_x"], "k--", label="Leader v_des")

        # Followers V from cmd_vel
        cmd_topics = [
            "/robot0_1/cmd_vel",
            "/robot1_0/cmd_vel",
            "/robot1_1/cmd_vel",
        ]

        for i, topic in enumerate(cmd_topics, start=1):
            df = self.load_twist(cur, topic)
            if not df.empty:
                plt.plot(df["time"], df["linear_x"], label=f"Follower {i} v_cmd")

        plt.ylabel("v (m/s)")
        plt.xlabel("Time (s)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()


        
        # --- Save all open figures as SVG (dpi=600) ---
        for i, fig_num in enumerate(plt.get_fignums(), start=1):
            fig = plt.figure(fig_num)
            save_path = os.path.join(output_dir, f"figure_{i}.svg")
            fig.savefig(save_path, format="svg", dpi=600, bbox_inches="tight")

        self.get_logger().info(f"Saved {len(plt.get_fignums())} figures to {output_dir}")

        plt.show()  # optional, if you still want to see it on screen

        # Shutdown after plotting
        rclpy.shutdown()

    def load_twist(self, cur, topic_name):
        """Load geometry_msgs/Twist messages and align to global t0"""
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time", "linear_x", "angular_z"])

        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute(
            "SELECT timestamp, data FROM messages WHERE topic_id=?",
            (topic_id,)
        ).fetchall()

        data = []
        for t, raw in rows:
            msg = deserialize_message(raw, Twist)
            time_s = (t / 1e9) - self.global_t0
            data.append([
                time_s,
                msg.linear.x,
                msg.angular.z
            ])

        return pd.DataFrame(data, columns=["time", "linear_x", "angular_z"])

    def load_float(self, cur, topic_name, radians=False, wrap360=False):
        """Load std_msgs/Float32 messages and align to global t0"""
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time", "value"])

        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute(
            "SELECT timestamp, data FROM messages WHERE topic_id=?",
            (topic_id,)
        ).fetchall()

        data = []
        for t, raw in rows:
            msg = deserialize_message(raw, Float32)
            val = msg.data
            if radians:
                val = math.degrees(val)
            if wrap360:
                val = (val + 360) % 360
            time_s = (t / 1e9) - self.global_t0
            data.append([time_s, val])
        return pd.DataFrame(data, columns=["time", "value"])

    def load_odom(self, cur, topic_name):
        """Load Odometry and extract linear & angular velocity"""
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["time", "v", "w"])

        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute(
            "SELECT timestamp, data FROM messages WHERE topic_id=?",
            (topic_id,)
        ).fetchall()

        data = []
        for t, raw in rows:
            msg = deserialize_message(raw, Odometry)
            time_s = (t / 1e9) - self.global_t0
            x = msg.pose.pose.position.x
            y = msg.pose.pose.position.y
            v = msg.twist.twist.linear.x
            w = msg.twist.twist.angular.z
            data.append([time_s, x, y, v, w])

        return pd.DataFrame(data, columns=["time", "x", "y", "v", "w"])

    def load_path(self, cur, topic_name):
        """Load nav_msgs/Path and extract x, y positions"""
        if topic_name not in self.topic_map:
            self.get_logger().warn(f"Topic {topic_name} not found in bag")
            return pd.DataFrame(columns=["x", "y"])

        topic_id, _ = self.topic_map[topic_name]
        rows = cur.execute(
            "SELECT timestamp, data FROM messages WHERE topic_id=?",
            (topic_id,)
        ).fetchall()

        x_list = []
        y_list = []

        for t, raw in rows:
            msg = deserialize_message(raw, Path)
            for pose in msg.poses:
                x_list.append(pose.pose.position.x)
                y_list.append(pose.pose.position.y)

        return pd.DataFrame({"x": x_list, "y": y_list})



def main(args=None):
    rclpy.init(args=args)
    BagPlotter()
    rclpy.spin(rclpy.get_global_executor())


if __name__ == "__main__":
    main()
