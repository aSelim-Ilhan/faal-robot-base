**English** | [Türkçe](README.tr.md)

# FAAL Akiba — Autonomous Mobile Robot Platform

**Sanayide Dijital 2026 Competition**  
**Team:** FAAL | **Developer:** Ahmet Selim İlhan  
**Platform:** ROS2 Humble · Ubuntu 22.04 · STM32F407

> This repository is the completed and cleaned-up base version of the [AGV-GOREVLER](https://github.com/aSelim-Ilhan/AGV-GOREVLER) project.  
> It contains the navigation, odometry and localization stack that runs underneath the task execution layer in AGV-GOREVLER.

---

## Contents

- [System Architecture](#system-architecture)
- [TF Tree](#tf-tree)
- [ROS2 Topic Map](#ros2-topic-map)
- [Hardware](#hardware)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        ROS2 HUMBLE STACK                         │
│                                                                  │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────────────────┐  │
│  │ SLAM Toolbox│   │ Navigation2  │   │  robot_localization  │  │
│  │ (async map) │   │ AMCL + Nav2  │   │  EKF (odom + IMU)    │  │
│  └──────┬──────┘   └──────┬───────┘   └──────────┬───────────┘  │
│         │                 │                       │              │
│  ┌──────┴─────────────────┴───────────────────────┴───────────┐  │
│  │               akiba_odometry  package                      │  │
│  │   odometry_node · static_tf_publisher · waypoint_navigator │  │
│  └──────┬──────────────────────────────────────┬──────────────┘  │
└─────────┼──────────────────────────────────────┼────────────────┘
          │  Micro-ROS (Serial 115200)            │  USB
   ┌──────┴──────┐                        ┌──────┴──────┐
   │  STM32F407  │                        │ RPLIDAR S2  │
   │  PID Motor  │                        │  M1 (30 m)  │
   └──────┬──────┘                        └─────────────┘
          │
   ┌──────┴───────────────┐
   │ Left motor  │ Right  │   Differential Drive
   │ Encoder     │ motor  │   139,941 ticks/rev
   └─────────────┴────────┘
```

---

## TF Tree

The robot's coordinate frames and the transforms between them:

```
map
 └── odom                          (EKF → robot_localization)
      └── base_footprint           (odometry_node)
           └── base_link           (static_tf_publisher — fixed)
                └── laser_link     (static_tf_publisher — LIDAR offset)
                     x: +0.40 m (forward)
                     y: +0.10 m (left)
                     z: +0.40 m (up)
```

| Transform | Publisher | Type |
|-----------|---------|-----|
| `map → odom` | AMCL / SLAM Toolbox | Dynamic |
| `odom → base_footprint` | EKF (robot_localization) | Dynamic |
| `base_footprint → base_link` | odometry_node | Dynamic |
| `base_link → laser_link` | static_tf_publisher | Static |

> To view the live TF tree: `ros2 run tf2_tools view_frames`

---

## ROS2 Topic Map

```
STM32 (Micro-ROS)
  └─► /akiba_1/mps_info  ──► odometry_node ──► /odom
                                             └─► /tf  (base_footprint → base_link)

static_tf_publisher ──────────────────────────► /tf_static (base_link → laser_link)

RPLIDAR S2 M1 ────────────────────────────────► /scan

EKF (robot_localization)
  ├─ ◄── /odom
  └─────────────────────────────────────────► /odometry/filtered
                                             └─► /tf  (odom → base_footprint)

Navigation2 (AMCL + Planner + Controller)
  ├─ ◄── /scan
  ├─ ◄── /map
  ├─ ◄── /odometry/filtered
  └─────────────────────────────────────────► /akiba_1/cmd_vel
                                             └─► /plan, /local_plan

SLAM Toolbox
  ├─ ◄── /scan
  ├─ ◄── /tf
  └─────────────────────────────────────────► /map
                                             └─► /tf  (map → odom)

Teleop / External ────────────────────────────► /akiba_1/cmd_vel
```

---

## Hardware

### Controller
| Parameter | Value |
|-----------|-------|
| MCU | STM32F407VGT6 |
| Processor | ARM Cortex-M4 @ 168 MHz |
| Micro-ROS | Serial `/dev/ttyACM1` @ 115200 baud |
| Motor PID | Kp=25.8, Ki=10.0, Kd=0.0, Ts=0.01 |

### Sensors
| Sensor | Model | Connection | Specs |
|--------|-------|----------|---------|
| LIDAR | RPLIDAR S2 M1 | `/dev/ttyUSB0` @ 1 Mbaud | 30 m, 40k samples/s, 10 Hz |

### Mechanical
| Parameter | Value |
|-----------|-------|
| Size | 86 × 46 × 55 cm |
| Drive | Differential drive |
| Wheel diameter | 11.1 cm (`wheel_diameter: 0.111`) |
| Wheel base | 30.5 cm (`wheel_base: 0.305`) |
| Encoder resolution | 139,941 ticks/rev |
| Footprint | `[[0.43, 0.23], [0.43, -0.23], [-0.43, -0.23], [-0.43, 0.23]]` |

---

## Installation

### Dependencies

```bash
sudo apt install \
  ros-humble-navigation2 \
  ros-humble-nav2-bringup \
  ros-humble-slam-toolbox \
  ros-humble-robot-localization \
  ros-humble-rplidar-ros \
  ros-humble-micro-ros-agent \
  ros-humble-teleop-twist-keyboard
```

### Build

```bash
cd ~/faal_ws
colcon build
source install/setup.bash
```

### Persistent Environment Variables

```bash
echo "export ROS_DOMAIN_ID=10" >> ~/.bashrc
echo "source ~/faal_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### Port Permissions

```bash
sudo usermod -a -G dialout $USER
# Then log out and log back in
```

---

## Usage

### Scenario 1 — Mapping (SLAM)

```bash
~/start_akiba.sh
```

Wait for the terminal windows to open (~25 s), then:

```bash
# Visualization
rviz2
# Fixed Frame: map | Add: Map (/map), LaserScan (/scan)

# Manual driving
ros2 run teleop_twist_keyboard teleop_twist_keyboard \
  --ros-args --remap cmd_vel:=/akiba_1/cmd_vel

# Save the map
ros2 run nav2_map_server map_saver_cli \
  -f ~/faal_ws/src/akiba_odometry/map/akiba_map
```

> **Tip:** Drive slowly, close the loop (return to the starting point) and get close to the corners.

---

### Scenario 2 — Autonomous Navigation

```bash
~/start_navigation.sh
```

Then in RViz:
1. **"2D Pose Estimate"** → click where the robot is and drag to set its heading
2. **"Nav2 Goal"** → click the goal point and drag to set its heading

The robot plans a path and drives there automatically.

```bash
# To send a goal from the command line:
ros2 topic pub --once /goal_pose geometry_msgs/msg/PoseStamped \
  "{header: {frame_id: 'map'}, pose: {position: {x: 1.0, y: 0.5}, orientation: {w: 1.0}}}"
```

---

### Basic Commands

```bash
# STM32 Micro-ROS
ros2 run micro_ros_agent micro_ros_agent serial --dev /dev/ttyACM1

# RPLIDAR
ros2 run rplidar_ros rplidar_node --ros-args \
  -p serial_port:=/dev/ttyUSB0 \
  -p serial_baudrate:=1000000 \
  -p frame_id:=laser_link \
  -p scan_mode:=Standard

# View the TF tree
ros2 run tf2_tools view_frames

# Watch odometry
ros2 topic echo /odom

# Watch the EKF output
ros2 topic echo /odometry/filtered
```

---

## Configuration

### Main Parameter Files

| File | Contents |
|-------|--------|
| `config/odometry_params.yaml` | Wheel diameter, wheel base, frame names |
| `config/ekf_config.yaml` | EKF sensor weights, covariances |
| `config/nav2_params.yaml` | AMCL, DWB, planner and controller parameters |
| `config/slam_toolbox_params.yaml` | SLAM async mode parameters |

### Navigation Performance Parameters

```yaml
# nav2_params.yaml — key values
max_vel_x: 0.3          # m/s (maximum forward speed)
max_vel_theta: 1.0      # rad/s (maximum turning speed)
min_vel_x: -0.1         # reversing
inflation_radius: 0.70  # obstacle inflation distance (m)
min_particles: 500      # AMCL particle count (min)
max_particles: 2000     # AMCL particle count (max)
```

### Changing the LIDAR TF Offset

In `akiba_odometry/static_tf_publisher.py`:

```python
laser_tf.transform.translation.x = 0.40  # forward/backward (m)
laser_tf.transform.translation.y = 0.10  # left/right (m)
laser_tf.transform.translation.z = 0.40  # up/down (m)
```

---

## Troubleshooting

### LIDAR does not start
```bash
ls -l /dev/ttyUSB*
sudo chmod 666 /dev/ttyUSB0
```

### STM32 stays at "Waiting for agent..."
```bash
ls -l /dev/ttyACM*
sudo chmod 666 /dev/ttyACM1
```

### TF error — "frame 'laser_link' does not exist"
```bash
ros2 node list | grep static_tf        # is the publisher running?
ros2 run akiba_odometry static_tf_publisher   # start it manually
```

### SLAM does not build a map
```bash
ros2 run tf2_ros tf2_echo base_link laser_link  # is the TF arriving?
ros2 topic hz /scan                              # is the LIDAR publishing?
```

### AMCL does not localize
1. Give the initial pose in RViz with **"2D Pose Estimate"**
2. Move the robot a little (so the particle filter converges)
3. Check with `ros2 topic echo /amcl_pose` that the covariance drops

---

## Project Structure

```
faal_ws/
├── src/
│   └── akiba_odometry/
│       ├── akiba_odometry/
│       │   ├── odometry_node.py          # Encoder → /odom
│       │   ├── static_tf_publisher.py    # base_link → laser_link TF
│       │   └── waypoint_navigator.py     # Nav2 action client, 4 waypoints
│       ├── config/
│       │   ├── nav2_params.yaml          # AMCL, DWB, planner
│       │   ├── ekf_config.yaml           # EKF sensor fusion
│       │   ├── odometry_params.yaml      # Wheel calibration
│       │   └── slam_toolbox_params.yaml  # SLAM async mode
│       ├── launch/
│       │   ├── akiba_full.launch.py      # Odometry + EKF + TF
│       │   ├── akiba_odometry.launch.py  # Odometry only
│       │   ├── navigation.launch.py      # Full Nav2 stack
│       │   ├── slam.launch.py            # SLAM Toolbox
│       │   └── ekf.launch.py             # EKF only
│       └── map/
│           ├── my_map.pgm / .yaml        # Saved maps
│           └── my1_map.pgm / .yaml
├── start_akiba.sh                        # SLAM mode launcher
├── start_navigation.sh                   # Navigation mode launcher
└── README.md
```

---

## Links

- **AGV-GOREVLER** (task execution layer): [github.com/aSelim-Ilhan/AGV-GOREVLER](https://github.com/aSelim-Ilhan/AGV-GOREVLER)
- ROS2 Humble: https://docs.ros.org/en/humble/
- Navigation2: https://navigation.ros.org/
- SLAM Toolbox: https://github.com/SteveMacenski/slam_toolbox
- Micro-ROS: https://micro.ros.org/

---

**Developer:** Ahmet Selim İlhan — **Team:** FAAL — **Competition:** Sanayide Dijital 2026
