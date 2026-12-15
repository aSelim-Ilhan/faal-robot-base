#!/bin/bash

echo "=========================================="
echo " AKIBA ROBOT - NAVIGATION SYSTEM"
echo "=========================================="
echo ""

export ROS_DOMAIN_ID=10

# Port permissions
sudo chmod 666 /dev/ttyUSB1 2>/dev/null

echo "1  Starting micro-ROS Agent..."
gnome-terminal --title="micro-ROS Agent" --geometry=80x20+0+0 -- bash -c "
    export ROS_DOMAIN_ID=10;
    echo ' Starting micro-ROS Agent...';
    ros2 run micro_ros_agent micro_ros_agent serial --dev /dev/ttyACM1;
    exec bash"

sleep 2

echo "2️⃣  Starting RPLIDAR S2 M1..."
gnome-terminal --title="RPLIDAR S2 M1" --geometry=80x20+0+300 -- bash -c "
    export ROS_DOMAIN_ID=10;
    sudo chmod 666 /dev/ttyUSB0;
    echo '📡 Starting LIDAR S2 M1 scanning...';
    ros2 run rplidar_ros rplidar_node --ros-args \
      -p serial_port:=/dev/ttyUSB0 \
      -p serial_baudrate:=1000000 \
      -p frame_id:=laser_link \
      -p scan_mode:=Standard \
      -p angle_compensate:=true;
    exec bash"

sleep 2

echo "3  Starting Odometry + EKF + TF..."
gnome-terminal --title="Core System" --geometry=80x20+0+600 -- bash -c "
    export ROS_DOMAIN_ID=10;
    source ~/faal_ws/install/setup.bash;
    echo '  Starting the core system...';
    ros2 launch akiba_odometry akiba_full.launch.py;
    exec bash"

sleep 5

echo "4  Starting the Navigation Stack..."
gnome-terminal --title="Navigation Stack" --geometry=80x30+800+0 -- bash -c "
    export ROS_DOMAIN_ID=10;
    source ~/faal_ws/install/setup.bash;
    echo '  Starting Navigation (AMCL + Nav2)...';
    echo '';
    echo ' Waiting for the lifecycle manager...';
    ros2 launch akiba_odometry navigation.launch.py;
    exec bash"

sleep 8

echo "5  Starting RViz2 Navigation..."
gnome-terminal --title="RViz2 Navigation" --geometry=80x20+800+400 -- bash -c "
    export ROS_DOMAIN_ID=10;
    echo ' Starting RViz2...';
    sleep 3;
    rviz2;
    exec bash"

sleep 5



echo "6  Sending the initial pose..."
ros2 topic pub --once /initialpose geometry_msgs/msg/PoseWithCovarianceStamped "
header:
  stamp:
    sec: 0
    nanosec: 0
  frame_id: 'map'
pose:
  pose:
    position:
      x: 0.0
      y: 0.0
      z: 0.0
    orientation:
      x: 0.0
      y: 0.0
      z: 0.0
      w: 1.0
  covariance: [0.25, 0.0, 0.0, 0.0, 0.0, 0.0,
               0.0, 0.25, 0.0, 0.0, 0.0, 0.0,
               0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
               0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
               0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
               0.0, 0.0, 0.0, 0.0, 0.0, 0.06853891909122467]
" > /dev/null 2>&1

sleep 2

echo ""
echo "=========================================="
echo " NAVIGATION SYSTEM STARTED!"
echo "=========================================="
echo ""
echo " RUNNING SYSTEMS:"
echo "   1  micro-ROS Agent (STM32)"
echo "   2  RPLIDAR A1"
echo "   3  Odometry + EKF + TF"
echo "   4  Navigation Stack (AMCL + Nav2)"
echo "   5  RViz2"
echo "   6  Initial Pose (sent automatically!)"
echo ""
echo ""
echo " System ready in: ~20 seconds"
echo ""
echo " USAGE:"
echo "   1. In RViz2, set Fixed Frame to 'map'"
echo "   2. Add → Map → Topic: /map"
echo "   3. Add → LaserScan → Topic: /scan"
echo "   4. AMCL is localized! (green arrows are visible)"
echo "   5. Select '2D Goal Pose' from the toolbar"
echo "   6. Send a goal!"
echo ""
echo " TO STOP: ~/stop_navigation.sh"
echo ""
