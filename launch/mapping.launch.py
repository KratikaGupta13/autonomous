from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import os
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    slam_config_path = os.path.join(get_package_share_directory('amr'), 'config', 'slam_mapping.yaml')

    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_to_laser',
        arguments=['0', '0', '0.1', '0', '0', '0', 'base_link', 'laser_frame']
    )

    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_config_path]
    )

    ydlidar_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ydlidar_ros2_driver'), 'launch', 'ydlidar_launch.py')
        )
    )

    rf2o_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('rf2o_laser_odometry'), 'launch', 'rf2o_laser_odometry.launch.py')
        ),
        launch_arguments={'laser_scan_topic': '/scan'}.items()
    )

    serial_node = Node(
        package='amr',
        executable='serial_bridge',
        name='serial_bridge',
        output='screen',
        parameters=[{'port': '/dev/ttyACM0', 'baud': 115200}]
    )

    return LaunchDescription([
        static_tf,
        ydlidar_launch,
        rf2o_launch,
        slam_node,
        serial_node
    ])
