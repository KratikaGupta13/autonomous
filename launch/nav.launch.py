import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import LifecycleNode, Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource

def generate_launch_description():
    pkg = get_package_share_directory('amr')
    nav2_yaml = os.path.join(pkg, 'config', 'nav2.yaml')
    slam_loc_yaml = os.path.join(pkg, 'config', 'slam_localization.yaml')

    # Argument to pass the saved map
    map_path = LaunchConfiguration('map', default=os.path.join(pkg, 'maps', 'my_house_map'))

    nav2_nodes = [
        'behavior_server',
        'controller_server',
        'planner_server',
        'velocity_smoother',
        'bt_navigator',
    ]

    # 1. Hardware & Core Sensors (Same as SLAM)
    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['0', '0', '0.1', '0', '0', '0', 'base_link', 'laser_frame']
    )
    
    serial_bridge = Node(
        package='amr', executable='serial_bridge', output='screen',
        parameters=[{'port': '/dev/ttyACM0', 'baud': 115200}]
    )

    ydlidar = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('ydlidar_ros2_driver'), 'launch', 'ydlidar_launch.py'))
    )

    rf2o = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('rf2o_laser_odometry'), 'launch', 'rf2o_laser_odometry.launch.py')),
        launch_arguments={'laser_scan_topic': '/scan'}.items()
    )

    # 2. SLAM in Localization Mode (Uses the saved map)
    slam_toolbox_loc = Node(
        package='slam_toolbox',
        executable='localization_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_loc_yaml, {'map_file_name': map_path}]
    )

    # 3. Nav2 Lifecycle Nodes (Delayed by 5 seconds so SLAM can build the TF tree first!)
    delayed_nav2 = TimerAction(
        period=5.0,
        actions=[
            LogInfo(msg='[Nav2] TF Tree established by SLAM. Starting Autonomous Navigation...'),
            
            LifecycleNode(package='nav2_behaviors', executable='behavior_server', name='behavior_server', namespace='', output='screen', parameters=[nav2_yaml]),
            LifecycleNode(package='nav2_controller', executable='controller_server', name='controller_server', namespace='', output='screen', parameters=[nav2_yaml]),
            LifecycleNode(package='nav2_planner', executable='planner_server', name='planner_server', namespace='', output='screen', parameters=[nav2_yaml]),
            LifecycleNode(package='nav2_velocity_smoother', executable='velocity_smoother', name='velocity_smoother', namespace='', output='screen', parameters=[nav2_yaml]),
            LifecycleNode(package='nav2_bt_navigator', executable='bt_navigator', name='bt_navigator', namespace='', output='screen', parameters=[nav2_yaml]),
            
            # Nav2 Lifecycle Manager
            Node(
                package='nav2_lifecycle_manager',
                executable='lifecycle_manager',
                name='lifecycle_manager_nav',
                output='screen',
                parameters=[{'use_sim_time': False, 'autostart': True, 'node_names': nav2_nodes}]
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument('map', default_value=map_path, description='Full path to posegraph map (no extension)'),
        static_tf,
        serial_bridge,
        ydlidar,
        rf2o,
        slam_toolbox_loc,
        delayed_nav2
    ])
