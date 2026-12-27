# 衡山Π第四次考核 · ROS 2

[衡山Π第四次考核](https://github.com/miemie-mie-mie/Hengshan-Pi-04) · ROS 2 Jazzy
两个包分别放消息接口和 Python 节点。lab_interfaces 负责生成 Numbers 和 CountUp，lab_nodes 用 ament_cmake 的 install(PROGRAMS ...) 安装四个脚本，运行时省略 .py。

## 一次跑完

在装有 ROS 2 的 Ubuntu 终端进入解压后能看到 demo.sh 和 src 的目录。如果压缩包在共享文件夹里，建议先解压到 Ubuntu 主目录，避免权限问题。

```bash
bash demo.sh
```

脚本按 Ubuntu 22.04 / 24.04 选择 Humble / Jazzy，也可以先手动 source。缺少 colcon 时执行 `sudo apt install python3-colcon-common-extensions`。需要完整 ROS 2 基础环境及 rosidl_default_generators、action_msgs、rclpy。已配置 rosdep 时可用 `rosdep install --from-paths src --ignore-src -r -y` 补齐依赖。

每组检查通过后按提示截图，回车继续。脚本默认使用域 42（已有 ROS_DOMAIN_ID 时沿用），关闭自己启动的节点。runs/ 保存最近一次的终端日志。失败时先看 runs/server.log。无人值守检查用 `AUTO=1 bash demo.sh`。

## 分开运行

在工作空间根目录编译一次。Ubuntu 22.04 将 jazzy 换成 humble。

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-up-to lab_nodes
source install/setup.bash
ros2 interface show lab_interfaces/action/CountUp
```

每个新终端均在根目录执行上面两条 source 命令。两个终端的 ROS_DOMAIN_ID 要相同。先在 A 运行订阅端，再在 B 启动发布端。

```bash
# A
ros2 run lab_nodes sum_sub
# B
ros2 run lab_nodes numbers_pub
```

用 Ctrl+C 停止两端。A 运行服务端，B 依次运行三个客户端命令。

```bash
# A
ros2 run lab_nodes count_server
# B
ros2 run lab_nodes count_client 5
ros2 run lab_nodes count_client 0
ros2 run lab_nodes count_client 10 --cancel
```

预期依次为反馈 1 到 5 并成功、直接拒绝、第三次反馈后申请取消并返回实际值。去掉 --cancel 则正常数到 10。按题目一次测试一个目标。

## 本机复核

张泽扬 · 南华大学 26 级数据科学与大数据技术专业

Ubuntu 24.04.4 LTS，ROS 2 Jazzy。执行 `AUTO=1 bash demo.sh` 后，脚本逐条核对至少三组加法、完整反馈序列、非法目标无反馈，以及取消答复和服务端终值。取消用例另查 server.log 确认停在哪一步。

| 用例 | 运行窗口 | 原始记录 |
| --- | --- | --- |
| 两数求和 | [Topic](screenshots/01-topic.png) | [发布](evidence/pub.log) · [订阅](evidence/sub.log) |
| 正常完成 | [5](screenshots/02-success.png) | [客户端](evidence/5.log) |
| 拒绝目标 | [0](screenshots/03-rejected.png) | [客户端](evidence/0.log) |
| 主动取消 | [10 --cancel](screenshots/04-canceled.png) | [客户端](evidence/10.log) · [服务端](evidence/server.log) |

截图直接截取 Ubuntu 桌面的 VTE 终端窗口。完整编译及运行记录见 [session.txt](evidence/session.txt)。本次测试使用同一台虚拟机上的独立进程。

[学习笔记](ROS2学习笔记.md) · [作业文档](docs/)
