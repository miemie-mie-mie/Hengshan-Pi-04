#!/usr/bin/env python3
import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from lab_interfaces.action import CountUp


class Counter(Node):
    def __init__(self):
        super().__init__('count_server')
        self.server = ActionServer(
            self, CountUp, '/count_up', self.execute,
            goal_callback=self.check_goal, cancel_callback=self.cancel,
            callback_group=ReentrantCallbackGroup())

    def check_goal(self, goal):
        if goal.target <= 0:
            self.get_logger().info(f'Rejected target={goal.target}')
            return GoalResponse.REJECT
        self.get_logger().info(f'Accepted target={goal.target}')
        return GoalResponse.ACCEPT

    def cancel(self, handle):
        self.get_logger().info(f'Cancel requested for target={handle.request.target}')
        return CancelResponse.ACCEPT

    def execute(self, handle):
        count = 0
        while count < handle.request.target:
            # 等待下一秒时也检查取消，避免多等一整秒。
            deadline = time.monotonic() + 1.0
            while not handle.is_cancel_requested:
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                time.sleep(min(left, 0.05))
            if handle.is_cancel_requested:
                handle.canceled()
                self.get_logger().info(f'CANCELED final_count={count}')
                return CountUp.Result(final_count=count)

            count += 1
            handle.publish_feedback(CountUp.Feedback(current_count=count))
            self.get_logger().info(f'current_count={count}')

        if handle.is_cancel_requested:
            handle.canceled()
        else:
            handle.succeed()
        return CountUp.Result(final_count=count)


def main():
    rclpy.init()
    node = Counter()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        executor.shutdown()
        node.server.destroy()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
