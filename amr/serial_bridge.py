import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import serial
import json

class SerialBridge(Node):
    def __init__(self):
        super().__init__('serial_bridge')
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baud', 115200)
        
        port = self.get_parameter('port').value
        baud = self.get_parameter('baud').value
        
        self.wheel_base = 0.30
        
        # 1. FIX THE SPEED: Increase this number to make the robot drive slower.
        # (A max_speed of 1.0 means a 0.2m/s command only sends 20% power).
        self.max_speed = 1.0 

        # 2. FIX THE DRIFT: Calibration Multipliers (1.0 = 100% power)
        # If the robot drifts LEFT, the RIGHT wheels are pushing too hard. Lower the right_trim (e.g., 0.85)
        # If the robot drifts RIGHT, the LEFT wheels are pushing too hard. Lower the left_trim (e.g., 0.85)
        self.left_trim = 1.0
        self.right_trim = 1.0

        try:
            self.ser = serial.Serial(port, baud, timeout=0.1)
            self.get_logger().info(f'Connected to Arduino on {port}')
        except serial.SerialException as e:
            self.get_logger().error(f'Cannot open {port}: {e}')
            raise

        self.cmd_sub = self.create_subscription(Twist, '/cmd_vel', self.cmd_cb, 10)

     def cmd_cb(self, msg: Twist):
        lin_x = msg.linear.x
        lin_y = msg.linear.y
        ang_z = msg.angular.z

        K = 0.30 

        v_fl = lin_x - lin_y - (ang_z * K)
        v_fr = lin_x + lin_y + (ang_z * K)
        v_rl = lin_x + lin_y - (ang_z * K)
        v_rr = lin_x - lin_y + (ang_z * K)

        # Apply the calibration trims here!
        v_fl = v_fl * self.left_trim
        v_rl = v_rl * self.left_trim
        v_fr = v_fr * self.right_trim
        v_rr = v_rr * self.right_trim

        pwm_fl = int((v_fl / self.max_speed) * 255)
        pwm_fr = int((v_fr / self.max_speed) * 255)
        pwm_rl = int((v_rl / self.max_speed) * 255)
        pwm_rr = int((v_rr / self.max_speed) * 255)

        pwm_fl = max(min(pwm_fl, 255), -255)
        pwm_fr = max(min(pwm_fr, 255), -255)
        pwm_rl = max(min(pwm_rl, 255), -255)
        pwm_rr = max(min(pwm_rr, 255), -255)

        command = {"fl": pwm_fl, "rl": pwm_rl, "fr": pwm_fr, "rr": pwm_rr}

        try:
            json_str = json.dumps(command) + '\n'
            self.ser.write(json_str.encode('utf-8'))
            self.ser.flush()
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
        stop_cmd = json.dumps({"fl": 0, "rl": 0, "fr": 0, "rr": 0}) + '\n'
        try:
            node.ser.write(stop_cmd.encode('utf-8'))
        except:
            pass
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
