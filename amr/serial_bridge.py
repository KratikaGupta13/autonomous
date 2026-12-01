import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import serial
import json

class SerialBridge(Node):
    def __init__(self):
        super().__init__('serial_bridge')

        # Serial Port Configuration (Arduino Mega usually connects as ttyACM0 or ttyUSB0)
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baud', 115200)
        
        port = self.get_parameter('port').value
        baud = self.get_parameter('baud').value

        # Robot Dimensions (30cm x 30cm)
        self.wheel_base = 0.30  # distance between left and right wheels in meters
        self.max_speed = 0.4    # rough max speed in m/s at 255 PWM

        try:
            self.ser = serial.Serial(port, baud, timeout=0.1)
            self.get_logger().info(f'Successfully connected to Arduino on {port}')
        except serial.SerialException as e:
            self.get_logger().error(f'Cannot open {port}: {e}')
            raise

        # Subscribe to Nav2 / Teleop velocity commands
        self.cmd_sub = self.create_subscription(Twist, '/cmd_vel', self.cmd_cb, 10)

        self.get_logger().info('JSON Serial Bridge Ready!')

    def cmd_cb(self, msg: Twist):
        lin_x = msg.linear.x
        ang_z = msg.angular.z

        # Skid-steer Kinematics (Left wheels get same speed, Right wheels get same speed)
        v_left  = lin_x - (ang_z * self.wheel_base / 2.0)
        v_right = lin_x + (ang_z * self.wheel_base / 2.0)

        # Map velocity (m/s) to PWM (-255 to 255)
        pwm_l = int((v_left / self.max_speed) * 255)
        pwm_r = int((v_right / self.max_speed) * 255)

        # Constrain to safe motor limits
        pwm_l = max(min(pwm_l, 255), -255)
        pwm_r = max(min(pwm_r, 255), -255)

        # Create the exact JSON format your Arduino expects
        command = {
            "fl": pwm_l,
            "rl": pwm_l,
            "fr": pwm_r,
            "rr": pwm_r
        }

        # Send it over USB
        try:
            json_str = json.dumps(command) + '\n'
            self.ser.write(json_str.encode('utf-8'))
            self.ser.flush()
            # Uncomment the next line if you want to see the JSON in the terminal:
            # self.get_logger().info(f'Sent: {json_str.strip()}')
        except Exception as e:
            self.get_logger().error(f'Serial write failed: {e}')

def main():
    rclpy.init()
    node = SerialBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Send a final Stop command when shutting down
        stop_cmd = json.dumps({"fl": 0, "rl": 0, "fr": 0, "rr": 0}) + '\n'
        try:
            node.ser.write(stop_cmd.encode('utf-8'))
        except:
            pass
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
