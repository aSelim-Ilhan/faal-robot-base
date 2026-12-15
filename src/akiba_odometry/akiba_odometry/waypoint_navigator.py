#!/usr/bin/env python3
"""
Akiba Robot - Waypoint Navigator (4 WAYPOINTS)
Go to the start point → stop at 4 waypoints → return to the start point
ORDER: 1 → 2 → 3 → 4 → Start
"""

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped
import time


class WaypointNavigator(Node):
    def __init__(self):
        super().__init__('waypoint_navigator')
        
        # Action client
        self._action_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        
        # Start point (waypoint 1)
        self.start_pose = {
            'x': 0.04,
            'y': 0.0,
            'z': 0.0,      # Straight ahead
            'w': 1.0       # Straight ahead
        }
        
        # Waypoints - CORRECT ORDER: 1, 2, 3, 4
        self.waypoints = [
            {'x': 0.71,  'y': -1.27, 'z': 0.0, 'w': 1.0},    # waypoint 1 - straight ahead ↑
            {'x': 2.99,  'y': -1.27, 'z': 0.0, 'w': 1.0},    # waypoint 2 - straight ahead ↑
            {'x': 3.15,  'y': 0.8,  'z': 0.9, 'w': -0.1},    # waypoint 3
            {'x': 1.07,  'y': 0.8,  'z': 0.9, 'w': -0.1},    # waypoint 4
        ]
        
        self.get_logger().info(' Waypoint Navigator started! (4 WAYPOINTS)')
        self.get_logger().info(f' Start point: x={self.start_pose["x"]}, y={self.start_pose["y"]}')
    
    def create_goal(self, x, y, qz, qw):
        """Build the Nav2 goal message"""
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = PoseStamped()
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.position.z = 0.0
        
        goal_msg.pose.pose.orientation.x = 0.0
        goal_msg.pose.pose.orientation.y = 0.0
        goal_msg.pose.pose.orientation.z = qz
        goal_msg.pose.pose.orientation.w = qw
        
        return goal_msg
    
    def send_goal(self, x, y, qz, qw, waypoint_name):
        """Go to the goal"""
        self.get_logger().info(f' Going to {waypoint_name}... (x={x:.2f}, y={y:.2f})')
        
        # Wait until the action server is ready
        self._action_client.wait_for_server()
        
        # Send the goal
        goal_msg = self.create_goal(x, y, qz, qw)
        send_goal_future = self._action_client.send_goal_async(
            goal_msg,
            feedback_callback=self.feedback_callback
        )
        
        # Wait for the goal to be accepted
        rclpy.spin_until_future_complete(self, send_goal_future)
        goal_handle = send_goal_future.result()
        
        if not goal_handle.accepted:
            self.get_logger().error(f' {waypoint_name} rejected!')
            return False
        
        self.get_logger().info(f' {waypoint_name} accepted, on the way...')
        
        # Wait for the result
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        
        result = result_future.result().result
        
        if result:
            self.get_logger().info(f' {waypoint_name} reached!')
            return True
        else:
            self.get_logger().error(f' {waypoint_name} failed!')
            return False
    
    def feedback_callback(self, feedback_msg):
        """Navigation feedback (optional)"""
        pass
    
    def run(self):
        """Main route loop"""
        self.get_logger().info('')
        self.get_logger().info('=' * 60)
        self.get_logger().info(' GOING TO THE START POINT')
        self.get_logger().info('=' * 60)
        self.get_logger().info('')
        
        # STEP 1: Go to the start point
        success = self.send_goal(
            self.start_pose['x'],
            self.start_pose['y'],
            self.start_pose['z'],
            self.start_pose['w'],
            'Start Point'
        )
        
        if not success:
            self.get_logger().error(' Could not reach the start point! Route cancelled.')
            return
        
        # Wait at the start (5 seconds)
        self.get_logger().info('  At the start point - waiting 5 seconds...')
        time.sleep(5.0)
        self.get_logger().info('')
        
        self.get_logger().info('=' * 60)
        self.get_logger().info(' WAYPOINT ROUTE STARTING! (1 → 2 → 3 → 4)')
        self.get_logger().info('=' * 60)
        self.get_logger().info('')
        
        # STEP 2: Stop at the 4 waypoints in order
        for i, wp in enumerate(self.waypoints, start=1):
            success = self.send_goal(
                wp['x'], wp['y'], wp['z'], wp['w'],
                f'Waypoint {i}/4'
            )
            
            if not success:
                self.get_logger().error(' Route cancelled!')
                return
            
            # Wait at the waypoint (5 seconds)
            self.get_logger().info(f'  Waypoint {i}/4 - waiting 5 seconds...')
            time.sleep(5.0)
            self.get_logger().info('')
        
        # STEP 3: Return to the start point
        self.get_logger().info('=' * 60)
        self.get_logger().info(' RETURNING TO THE START POINT')
        self.get_logger().info('=' * 60)
        self.get_logger().info('')
        
        success = self.send_goal(
            self.start_pose['x'],
            self.start_pose['y'],
            self.start_pose['z'],
            self.start_pose['w'],
            'Start Point (return)'
        )
        
        if success:
            self.get_logger().info('')
            self.get_logger().info('=' * 60)
            self.get_logger().info(' ROUTE COMPLETED!')
            self.get_logger().info('   Start → Waypoint 1 → 2 → 3 → 4 → Start')
            self.get_logger().info('=' * 60)
        else:
            self.get_logger().error(' Return to the start point failed!')


def main(args=None):
    rclpy.init(args=args)
    navigator = WaypointNavigator()
    
    try:
        navigator.run()
    except KeyboardInterrupt:
        navigator.get_logger().info('  Route stopped!')
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
