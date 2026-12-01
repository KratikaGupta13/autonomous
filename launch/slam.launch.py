import os
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_dir = get_package_share_directory('amr')
    slam_config = os.path.join(pkg_dir, 'config', 'slam_mapping.yaml')

    # 1. Static TF (Temporary replacement for URDF)
    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_to_laser',
        arguments=['0', '0', '0.1', '0', '0', '0', 'base_link', 'laser_frame']
    )

    # 2. Hardware: Arduino Serial Bridge
    serial_bridge = Node(
        package='amr',
        executable='serial_bridge',
        name='serial_bridge',
        output='screen',
        parameters=[{'port': '/dev/ttyACM0', 'baud': 115200}]
    )

    # 3. Hardware: YDLidar X4 Pro
    ydlidar = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ydlidar_ros2_driver'), 'launch', 'ydlidar_launch.py')
        )
    )

    # 4. Odometry: RF2O Laser Odometry (Fake Wheels)
    rf2o = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('rf2o_laser_odometry'), 'launch', 'rf2o_laser_odometry.launch.py')
        ),
        launch_arguments={'laser_scan_topic': '/scan'}.items()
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
        static_tf,
        serial_bridge,
        ydlidar,
        rf2o,
        slam_toolbox
    ])
