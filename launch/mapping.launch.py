from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import os
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():

    # 1. The Static Transform (Replaces the URDF for now)
    # Assuming your bot is 30x30cm, the center is (0,0). 
    # Let's say the Lidar is mounted dead-center, 10cm high (z=0.1)
    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='base_to_laser',
        arguments=['0', '0', '0.1', '0', '0', '0', 'base_link', 'laser_frame']
    )

    # 2. SLAM Toolbox Node (Using your custom params)
    # Note: In a real workspace, we would use get_package_share_directory, 
    # but since we are running this directly, we point to the absolute path.
    slam_config_path = os.path.expanduser('~/amr/config/slam_params.yaml')
    
    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_config_path]
    )

    # 3. YDLidar Launch
    ydlidar_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ydlidar_ros2_driver'), 'launch', 'ydlidar_launch.py')
        )
    )

    # 4. RF2O Laser Odometry Launch (Fake Wheels)
    rf2o_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('rf2o_laser_odometry'), 'launch', 'rf2o_laser_odometry.launch.py')
        ),
        launch_arguments={'laser_scan_topic': '/scan'}.items()
    )

    return LaunchDescription([
        static_tf,
        ydlidar_launch,
        rf2o_launch,
        slam_node
    ])
