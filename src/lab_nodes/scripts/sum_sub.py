#!/usr/bin/env python3
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from lab_interfaces.msg import Numbers


class SumSubscriber(Node):
    def __init__(self):
        super().__init__('sum_sub')
        self.sub = self.create_subscription(Numbers, '/numbers', self.add, 10)

    def add(self, msg):
        total = msg.num1 + msg.num2
        self.get_logger().info(f'{msg.num1} + {msg.num2} = {total}')


def main():
    rclpy.init()
    node = SumSubscriber()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
