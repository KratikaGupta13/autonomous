import os
import xacro
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_dir = get_package_share_directory('amr')
    slam_config = os.path.join(pkg_dir, 'config', 'slam_mapping.yaml')
    
    # 1. Point to your new professional Xacro model instead of a static line
    xacro_file = os.path.join(pkg_dir, 'urdf', 'hospital_bot.urdf.xacro')
    robot_description_config = xacro.process_file(xacro_file)
    robot_desc = robot_descripti    on_config.toxml()

    # Robot State Publisher (Parses your Xacro and builds the full TF tree automatically)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_desc,
            'use_sim_time': False,
        }]
    )

    # 2. Hardware: Arduino Serial Bridge (Sends JSON motion commands)
    serial_bridge = Node(
        package='amr',
        executable='serial_bridge',
        name='serial_bridge',
        output='screen',
        parameters=[{'port': '/dev/ttyACM0', 'baud': 115200}]
    )

    # 3. Hardware: YDLidar X4 Pro Driver
    ydlidar = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ydlidar_ros2_driver'), 'launch', 'ydlidar_launch.py')
        )
    )

    # 4. Odometry: RF2O Laser Odometry (Generates /odom using Lidar scan-matching)
    rf2o = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('rf2o_laser_odometry'), 'launch', 'rf2o_laser_odometry.launch.py')
        ),
        launch_arguments={
            'laser_scan_topic': '/scan',
            'odom_topic': '/odom',
            'base_frame_id': 'base_footprint',
            'odom_frame_id': 'odom',
            'pub_odometry_tf': 'true'
        }.items()
    )

    # 5. SLAM Toolbox: Async Mapping Mode
    slam_toolbox = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_config]
    )

    return LaunchDescription([
        robot_state_publisher,  # <--- Replaced static_tf with your real URDF/Xacro model!
        serial_bridge,
        ydlidar,
        rf2o,
        slam_toolbox
    ])