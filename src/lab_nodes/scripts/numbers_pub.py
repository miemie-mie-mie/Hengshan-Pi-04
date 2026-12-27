#!/usr/bin/env python3
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from lab_interfaces.msg import Numbers


class NumberPublisher(Node):
    def __init__(self):
        super().__init__('numbers_pub')
        self.pub = self.create_publisher(Numbers, '/numbers', 10)
        self.num = 1
        self.timer = self.create_timer(1.0, self.send_pair)

    def send_pair(self):
        msg = Numbers(num1=self.num, num2=7)
        self.pub.publish(msg)
        self.get_logger().info(f'num1={msg.num1}, num2={msg.num2}')
        self.num = self.num % 100 + 1


def main():
    rclpy.init()
    node = NumberPublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
