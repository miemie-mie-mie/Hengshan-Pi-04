#!/usr/bin/env python3
import argparse
import sys

import rclpy
from action_msgs.msg import GoalStatus
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.utilities import remove_ros_args
from lab_interfaces.action import CountUp


class CounterClient(Node):
    def __init__(self, cancel_after_three):
        super().__init__('count_client')
        self.client = ActionClient(self, CountUp, '/count_up')
        self.cancel_after_three = cancel_after_three
        self.received = 0
        self.goal_handle = None

    def feedback(self, msg):
        self.received += 1
        print(f'current_count={msg.feedback.current_count}', flush=True)
        if self.cancel_after_three and self.received == 3:
            print('Requesting cancellation', flush=True)
            future = self.goal_handle.cancel_goal_async()
            future.add_done_callback(self.cancel_reply)

    def cancel_reply(self, future):
        accepted = bool(future.result().goals_canceling)
        print(f'Cancel accepted={accepted}', flush=True)

    def run(self, target):
        if not self.client.wait_for_server(timeout_sec=10.0):
            raise TimeoutError('Cannot find /count_up')
        goal = CountUp.Goal(target=target)
        sent = self.client.send_goal_async(goal, feedback_callback=self.feedback)
        rclpy.spin_until_future_complete(self, sent, timeout_sec=10.0)
        if not sent.done():
            raise TimeoutError('No goal response')
        self.goal_handle = sent.result()
        if not self.goal_handle.accepted:
            print(f'target={target} REJECTED')
            return
        print(f'target={target} ACCEPTED', flush=True)
        result = self.goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result)
        reply = result.result()
        states = {GoalStatus.STATUS_SUCCEEDED: 'SUCCEEDED',
                  GoalStatus.STATUS_CANCELED: 'CANCELED',
                  GoalStatus.STATUS_ABORTED: 'ABORTED'}
        print(f'{states.get(reply.status, "UNKNOWN")} final_count={reply.result.final_count}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('target', type=int)
    parser.add_argument('--cancel', action='store_true', help='cancel on feedback #3')
    args = parser.parse_args(remove_ros_args(args=sys.argv)[1:])
    if not -(2**31) <= args.target < 2**31:
        parser.error('target must fit int32')
    rclpy.init()
    node = CounterClient(args.cancel)
    try:
        node.run(args.target)
    finally:
        node.client.destroy()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
