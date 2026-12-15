#!/usr/bin/env python3
"""
Akiba Robot Odometry Node
Computes and publishes odometry from motor speed data (mps_info)
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from geometry_msgs.msg import Vector3, TransformStamped
from nav_msgs.msg import Odometry
from tf2_ros import TransformBroadcaster
import math


class AkibaOdometryNode(Node):
    def __init__(self):
        super().__init__('akiba_odometry_node')
        
        # Parameters - calibrated values
        self.declare_parameter('wheel_base', 0.319
)      # Calibrated: 130°/90° correction
        self.declare_parameter('wheel_diameter', 0.111)  # Calibrated: distance correction
        self.declare_parameter('publish_tf', True)
        self.declare_parameter('base_frame', 'base_footprint')
        self.declare_parameter('odom_frame', 'odom')
        
        # Read the parameters
        self.wheel_base = self.get_parameter('wheel_base').value
        self.wheel_diameter = self.get_parameter('wheel_diameter').value
        self.publish_tf = self.get_parameter('publish_tf').value
        self.base_frame = self.get_parameter('base_frame').value
        self.odom_frame = self.get_parameter('odom_frame').value
        
        # Odometry state
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        
        # Previous timestamp
        self.last_time = None
        
        # Publishers
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        
        # TF Broadcaster
        if self.publish_tf:
            self.tf_broadcaster = TransformBroadcaster(self)
        
        # QoS Profile - BEST_EFFORT (compatible with the STM32)
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        # Subscriber
        self.create_subscription(
            Vector3,
            '/akiba_1/mps_info',
            self.mps_callback,
            qos_profile
        )
        
        self.get_logger().info('=' * 60)
        self.get_logger().info(' Akiba Odometry Node started!')
        self.get_logger().info(f'   Wheel base: {self.wheel_base}m (calibrated)')
        self.get_logger().info(f'   Wheel diameter: {self.wheel_diameter}m (calibrated)')
        self.get_logger().info(f'   Frames: {self.odom_frame} -> {self.base_frame}')
        self.get_logger().info(f'   QoS: BEST_EFFORT')
        self.get_logger().info('=' * 60)
    
    def mps_callback(self, msg):
        """
        Process the motor speeds from the STM32 and compute odometry
        msg.x: Motor 1 (right wheel) speed (m/s)
        msg.y: Motor 2 (left wheel) speed (m/s)
        msg.z: Timestamp (milliseconds)
        """
        current_time = self.get_clock().now()
        
        # On the first message, only store the time
        if self.last_time is None:
            self.last_time = current_time
            self.get_logger().info(' First MPS message received!')
            return
        
        # Compute delta time (in seconds)
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time
        
        # Filter out dt values that are too small or too large
        if dt <= 0.0 or dt > 1.0:
            self.get_logger().warn(f'Abnormal dt value: {dt}s, skipping')
            return
        
        # Motor speeds (m/s)
        v_right = msg.x  # Motor 1 (right)
        v_left = msg.y   # Motor 2 (left)
        
        # Differential-drive kinematics
        v = (v_right + v_left) / 2.0  # Average linear velocity
        omega = (v_right - v_left) / self.wheel_base  # Angular velocity
        
        # Compute the change in position
        delta_s = v * dt  # Linear displacement
        delta_theta = omega * dt  # Angular displacement
        
        # Compute the new position (midpoint method)
        theta_mid = self.theta + delta_theta / 2.0
        
        self.x += delta_s * math.cos(theta_mid)
        self.y += delta_s * math.sin(theta_mid)
        self.theta += delta_theta
        
        # Keep theta in the [-pi, pi] range
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))
        
        # Build and publish the odometry message
        self.publish_odometry(current_time, v, omega)
    
    def publish_odometry(self, current_time, v, omega):
        """Build the odometry message and TF"""
        
        # Odometry message
        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = self.odom_frame
        odom.child_frame_id = self.base_frame
        
        # Position
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        
        # Quaternion (yaw -> quaternion conversion)
        odom.pose.pose.orientation.x = 0.0
        odom.pose.pose.orientation.y = 0.0
        odom.pose.pose.orientation.z = math.sin(self.theta / 2.0)
        odom.pose.pose.orientation.w = math.cos(self.theta / 2.0)
        
        # Velocity (in the robot frame)
        odom.twist.twist.linear.x = v
        odom.twist.twist.linear.y = 0.0
        odom.twist.twist.angular.z = omega
        
        # Covariance matrices
        odom.pose.covariance = [
            0.01, 0.0,   0.0, 0.0, 0.0, 0.0,
            0.0,  0.01,  0.0, 0.0, 0.0, 0.0,
            0.0,  0.0,   1e6, 0.0, 0.0, 0.0,
            0.0,  0.0,   0.0, 1e6, 0.0, 0.0,
            0.0,  0.0,   0.0, 0.0, 1e6, 0.0,
            0.0,  0.0,   0.0, 0.0, 0.0, 0.1
        ]
        
        odom.twist.covariance = [
            0.01, 0.0,   0.0, 0.0, 0.0, 0.0,
            0.0,  0.01,  0.0, 0.0, 0.0, 0.0,
            0.0,  0.0,   1e6, 0.0, 0.0, 0.0,
            0.0,  0.0,   0.0, 1e6, 0.0, 0.0,
            0.0,  0.0,   0.0, 0.0, 1e6, 0.0,
            0.0,  0.0,   0.0, 0.0, 0.0, 0.05
        ]
        
        # Publish
        self.odom_pub.publish(odom)
        
        # Publish TF
        if self.publish_tf:
            t = TransformStamped()
            t.header.stamp = current_time.to_msg()
            t.header.frame_id = self.odom_frame
            t.child_frame_id = self.base_frame
            
            t.transform.translation.x = self.x
            t.transform.translation.y = self.y
            t.transform.translation.z = 0.0
            
            t.transform.rotation.x = 0.0
            t.transform.rotation.y = 0.0
            t.transform.rotation.z = math.sin(self.theta / 2.0)
            t.transform.rotation.w = math.cos(self.theta / 2.0)
            
            self.tf_broadcaster.sendTransform(t)


def main(args=None):
    rclpy.init(args=args)
    node = AkibaOdometryNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('\n Odometry node stopped.')
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
