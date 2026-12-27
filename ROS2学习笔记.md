# 衡山Π第四次考核｜ROS 2 学习笔记

张泽扬　南华大学 26 级数据科学与大数据技术专业

GitHub 仓库：[衡山Π第四次考核](https://github.com/miemie-mie-mie/Hengshan-Pi-04)

## 一、先把两个数发过去

我把 num1 和 num2 放在同一条消息里。假如分两个话题发，订阅端先收到新的 num1，过一会儿才收到新的 num2，这时拿手里的两个数相加，很可能算的是两轮数据。放在一起就省去了配对这一步。

Numbers.msg 里只有两行，分别是 `int32 num1` 和 `int32 num2`。发布端每秒发一次，num1 从 1 加到 100 后回到 1，num2 固定为 7。特意留一个数不变，这样看终端时很容易核对。比如发出 4 和 7，订阅端应该打印 `4 + 7 = 11`。

### 发布端和订阅端分别做了什么

| 代码 | 什么时候用、传什么 | 得到什么 |
| --- | --- | --- |
| rclpy.init() | 创建节点前初始化通信上下文，这里沿用命令行参数 | 无需接收返回值 |
| Node / super().__init__(name) | 创建节点对象时给父类传节点名，如 sum_sub | 初始化当前节点，后面可以用它创建订阅和定时器 |
| create_publisher(Numbers, '/numbers', 10) | 初始化时指定消息类型、话题名和历史深度 | Publisher 对象，后面用它发送消息 |
| create_timer(1.0, self.send_pair) | 传周期（秒）和函数本身，到时间由执行器调度 | Timer 对象。send_pair 没有额外入参，执行完返回 None |
| Numbers(num1=…, num2=…) / publish(msg) | 每次定时回调先构造消息，再交给发布器 | 前者返回消息对象，后者返回 None，不能据此判断对方已经算完 |
| create_subscription(Numbers, '/numbers', self.add, 10) | 初始化时指定类型、话题、回调和深度 | Subscription 对象。add(msg) 收到一条消息后计算和，返回 None |
| get_logger().info(text) | 在回调里记录一行字符串 | get_logger() 返回节点日志器，info 用于输出日志 |
| rclpy.spin(node) | 把节点交给执行器，等待消息或定时器就绪 | 持续处理回调，退出后返回 None |
| destroy_node() / rclpy.try_shutdown() | 退出时先释放节点，再按需关闭上下文 | 这里都不需要返回值 |

有两个地方容易看错。第一，10 表示采用 KEEP_LAST 时保留的历史样本深度，发消息的周期由 1.0 决定。第二，传给定时器的是 `self.send_pair`。如果写成 `self.send_pair()`，创建定时器时就会先执行一次，然后把返回值 None 传进去。

## 二、给计数器一个目标

把目标设成 10，服务端数到 3 时，客户端可以同时知道两件事：原来要求数到 10，现在已经数到 3。至于最后停在哪儿，要等任务结束才能确定。

| CountUp.action 中的顺序 | 字段 | 谁发给谁 |
| --- | --- | --- |
| Goal | int32 target | 客户端提出目标，服务端先判断接不接 |
| Result | int32 final_count | 服务端结束时返回实际计数 |
| Feedback | int32 current_count | 执行过程中，服务端每数一次发一次进度 |

文件里三段用两个 `---` 分开。写接口时 Result 排在 Feedback 前面，实际运行时先看到反馈，最后才拿到结果。SUCCEEDED 和 CANCELED 是动作状态，单看 final_count 这个整数分不出两者。

### 服务端 count_server.py

| 类或方法 | 调用时机与参数 | 返回值或作用 |
| --- | --- | --- |
| ActionServer | 初始化时传节点、CountUp、动作名 /count_up、执行回调，以及目标回调、取消回调和回调组 | 返回服务端对象，负责把请求分给相应的回调 |
| check_goal(goal) | 新目标到达时读 goal.target | 正数返回 GoalResponse.ACCEPT，其余返回 REJECT，被拒绝的目标不进入计数循环 |
| execute(handle) | 接受后由框架调度，handle 是这次任务的 ServerGoalHandle | 从 handle.request.target 取目标，完成或取消时返回 CountUp.Result |
| publish_feedback(feedback) | 每隔约一秒把当前值放进 CountUp.Feedback 再发出 | 返回 None，目标仍在执行 |
| cancel(handle) | 收到取消请求时，参数指向要取消的目标 | 返回 CancelResponse.ACCEPT，表示同意取消 |
| handle.is_cancel_requested | 等下一秒时反复读取这个布尔属性 | 为真就结束循环，保留已经数过的次数 |
| handle.canceled() / handle.succeed() | 分别在确认取消或正常完成时调用，无额外参数 | 设置终态，返回 None。实际结果由 execute 返回 |
| ReentrantCallbackGroup() / MultiThreadedExecutor(num_threads=4) | 前者允许同组回调并发，后者建四个工作线程；add_node(node) 注册节点，spin() 开始调度 | 分别得到回调组和执行器。add_node 返回是否加入成功，spin 持续处理事件 |

如果唯一的线程一直在循环里等下一秒，即使客户端发来了取消请求，服务端也可能腾不出手处理。所以这里让计数和取消能同时进行。计时用单调时钟，每次最多睡 0.05 秒就重新检查一次取消标志。这个间隔只用来检查取消，反馈仍然约一秒一次。

### 客户端 count_client.py

| 类或方法 | 调用时机与参数 | 返回值或作用 |
| --- | --- | --- |
| ActionClient(self, CountUp, '/count_up') | 节点初始化时传节点、类型、名称 | 返回客户端对象 |
| wait_for_server(timeout_sec=10.0) | 发目标前最多等 10 秒 | 布尔值，找不到服务端就报超时 |
| send_goal_async(goal, feedback_callback=self.feedback) | 发送 CountUp.Goal(target=输入值)，同时指定反馈函数 | 返回 Future，完成后用 result() 取得 ClientGoalHandle，检查 accepted |
| spin_until_future_complete(node, future, …) | 等待目标答复或最终结果时继续调度回调，可指定超时 | 返回 None，是否完成看 future.done() |
| feedback(msg) | 每条反馈到达时从 msg.feedback.current_count 取值 | 打印进度，收到第三条且带 --cancel 时申请取消，返回 None |
| cancel_goal_async() | 对已接受的目标句柄调用，无额外参数 | 返回 Future，用 add_done_callback(self.cancel_reply) 注册处理函数 |
| cancel_reply(future) | 收到取消答复时检查 future.result().goals_canceling | 打印是否进入取消流程，返回 None |
| get_result_async() | 目标被接受后立即对句柄调用 | 返回 Future。完成后读取 reply.status 和 reply.result.final_count |
| GoalStatus | 拿到结果后对照 STATUS_SUCCEEDED、STATUS_CANCELED、STATUS_ABORTED | 把状态码转换为终端上能直接读懂的文字 |

我把 0 也发给服务端，因为这道题要检验的是服务端能否拒绝非法目标。客户端只负责拦下无法用 int32 表示的输入。被拒绝时没有执行过程，也就没有所谓的“成功数到 0”。

### 验收时看哪几行

下表是根据题目整理的预期，实际运行画面放在仓库 screenshots 目录。

| 输入 | 判断依据 |
| --- | --- |
| 5 | ACCEPTED 后依次收到 1、2、3、4、5，最后显示 SUCCEEDED final_count=5 |
| 0 | REJECTED，后面没有反馈 |
| 10 --cancel | 收到第 3 次反馈后申请取消，最后显示 CANCELED，final_count 以服务端实际停止时为准 |

申请取消和取消完成之间有时间差。如果服务端已经数到 4，客户端仍然把结果写死成 3，显示出来的就是错的。代码里即使已经收到取消答复，也会继续等最终状态。

### 为什么第二题用 Action？

第一题漏掉一次加法，下一对数仍然可以独立计算。第二题如果只订阅到一个 3，之后再也没有消息，我就不知道是数完了、被取消了，还是通信断了。用 Topic 也能自己约定任务编号、确认消息和取消消息，但这些都得自己维护。Action 已经把一次任务的目标、进度和结束状态关联好了。

## 三、从 publish 到 add，中间经过了什么？

以两个进程、使用 DDS 的情况为例，我按排查问题时会接触到的接口分成六层。这是为了方便理解，具体实现还会涉及类型支持、序列化和线程调度。

| 层次 | 这一层在做什么 |
| --- | --- |
| 1. 应用程序 | send_pair 组装 Numbers，订阅端的 add 负责计算 |
| 2. 客户端库 | Python 用 rclpy，C++ 用 rclcpp，对外提供节点、发布器、订阅和执行器等接口 |
| 3. rcl | 提供多种语言共用的 C 层接口，管理节点和通信实体 |
| 4. rmw | 统一不同中间件的操作，例如创建发布端、发布和取出样本 |
| 5. DDS / RTPS | DDS 负责发现、匹配和数据分发。常见实现用 RTPS 交换发现信息和数据 |
| 6. 传输 | 跨机常用 UDP，同机在实现和配置允许时也可以用共享内存 |

接收端的 DataReader 有样本可取时，执行器通过等待机制发现订阅已就绪，取出消息并调度 add。发布端无需知道 Python 函数叫 add，更不会直接在另一台电脑上调用它。

### 为什么同一局域网里能收到？

常见的 DDS 自动发现分两步。先利用 SPDP 发现同一域里的参与者，常见配置会用到组播。之后通过 SEDP 交换端点信息，了解谁在写、谁在读、话题和类型是什么、各自的 QoS 要求如何。匹配成功后才有相应的数据传输。发现时用了组播，也不代表每条业务消息都要广播给全网。

比如发布端只提供 BEST_EFFORT，订阅端却要求 RELIABLE，两边即使都叫 /numbers 也匹配不上。反过来，可靠发布端可以满足尽力而为的订阅端。对相机画面，我会先考虑能否接受丢几帧、旧画面还有没有用，再决定可靠性和队列深度。

### Fast DDS 与 Cyclone DDS

Fast DDS 由 eProsima 开发，常见适配包是 rmw_fastrtps_cpp。Cyclone DDS 属于 Eclipse 项目，对应 rmw_cyclonedds_cpp。两个都能承担上面的发现和传输工作。换实现时应用层加法不用改，但网卡选择、发现配置和资源占用可能不同。

要比较两者，我会固定电脑、消息大小和发布频率，两端一起切换，再看接收频率、延迟和 CPU。只测每秒两个整数，几乎看不出相机连续传图时的差别。已安装对应包时可在新终端设置 `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`，切换后重启节点，并用 `ros2 daemon stop` 清掉旧的命令行守护进程。

### Action 底层有几条通信通道？

以 /count_up 为例，下面的名字都接在 `/count_up/_action/` 后面。每个目标有独立 UUID，两个客户端同时发 10 也能区分。

| 名称 | 类型 | 用处 |
| --- | --- | --- |
| send_goal | 服务 | 提交目标，回答是否接受 |
| cancel_goal | 服务 | 请求取消，返回哪些目标开始取消 |
| get_result | 服务 | 请求最终结果，任务结束后得到状态和结果 |
| feedback | 话题 | 持续传当前计数 |
| status | 话题 | 发布目标状态，便于观察任务进展 |

这也解释了为什么客户端可以一接受目标就调用 get_result_async()。先把请求发出去，等结果的这段时间仍能收反馈。

### 两台机器连不上时，我会怎么查？

1. 先在同一台机器跑通两端。用 `ros2 topic echo /numbers` 确认能看到两个字段，用 `ros2 topic hz /numbers` 看频率是否接近 1 Hz。
2. 换成两台机器，检查 ROS_DOMAIN_ID 是否一致、ROS_LOCALHOST_ONLY 是否限制了远程通信，再确认两边都加载了同一份接口。
3. 用 `ros2 topic info /numbers -v` 看发布端和订阅端数量、类型与 QoS。如果只看到自己这一端，再查虚拟机网络模式、组播和防火墙。虚拟机能上网并不能证明局域网发现正常。
4. 计数器单独用 `ros2 action info /count_up` 检查服务端。能看到服务端却在输入 0 后被拒绝，说明目标校验起了作用。

## 四、ROS 2 一定要用吗？

如果我只想从摄像头读一帧，跑一次 YOLO，再用 OpenCV 把框画出来，一个 Python 程序就够了。为了在两个函数之间传一张图，额外定义消息、编译接口、开几个终端，对这个小任务来说反而麻烦。

放到战队联调里，我更愿意用 ROS 2。比如视觉组在调检测，控制组还没拿到相机。只要约好目标坐标、时间戳、单位和坐标系，控制组就能先用一个测试节点发数据。等检测节点接上，再把测试节点换掉。遇到偶发漏检，还可以用 rosbag2 录下当时的图像和识别结果，之后对着同一段数据改算法。

对我来说，它最有用的地方是各组可以分开调试，也能把同一次问题复现出来。通信是基础，配套的接口生成、参数、启动、记录和调试工具也很重要。至于坐标系有没有用错、图像时间戳准不准，这些仍然得自己核对。

### 安装时容易混淆的版本

ROS 1 常用 Master 帮助节点找到彼此，消息一般由节点直接传输。ROS 2 从 2017 年的 Ardent 开始发布正式版本，常见 DDS 配置采用分布式发现。Noetic 是 ROS 1 的最后一个发行版，和 Humble、Jazzy 不属于同一代。

| Ubuntu | 常见对应版本 |
| --- | --- |
| 20.04 | ROS 1 Noetic，ROS 2 Foxy，均为旧版本 |
| 22.04 | ROS 2 Humble |
| 24.04 | ROS 2 Jazzy |

在 Ubuntu 里用 `lsb_release -ds` 看系统版本，加载环境后用 `echo $ROS_DISTRO` 看当前终端用的是哪一版。

### 查阅资料

- [ROS 2 发行版与目标平台，REP 2000](https://www.ros.org/reps/rep-2000.html)
- [ROS 2 Action 设计说明](https://design.ros2.org/articles/actions.html)
- [ROS 2 与 DDS](https://design.ros2.org/articles/ros_on_dds.html)
- [Python Action 服务端和客户端示例](https://docs.ros.org/en/humble/Tutorials/Intermediate/Writing-an-Action-Server-Client/Py.html)
- [QoS 兼容性](https://docs.ros.org/en/humble/Concepts/Intermediate/About-Quality-of-Service-Settings.html)

## 五、这次调试遇到的问题

第一次编译两个包都通过了，运行客户端却连目标都没发出去。回溯停在 self.handle = None，报错是 AttributeError: handle cannot be modified after node creation。这个名字已经被 Node 用来保存节点句柄。把客户端的目标句柄统一改成 self.goal_handle 后，发目标、取结果和取消才都能走通。以后碰到 Python 节点启动就退出，我会先看回溯最后指向自己代码的那一行。

另一次报错出现在已经打印出算式之后。脚本终止后台节点时，执行器抛出 ExternalShutdownException。现在三个常驻节点都捕获这个退出异常，再在 finally 里释放资源。

第一次在受限环境运行时，UDP 套接字创建受限，日志里有 Operation not permitted。同机的两个进程仍能交换消息。仅凭这次运行不能确定实际走了哪条传输路径，也不能据此判断另一台电脑能否收到。

### 桌面终端复测

回到 Ubuntu 桌面运行 bash demo.sh，两个包都编译通过了。订阅端连续打印 1 + 7 = 8、2 + 7 = 9 和 3 + 7 = 10。目标为 5 时，服务端第一次和第五次反馈的时间戳相差约 4.001 秒，中间有四个间隔，平均每次约一秒。

取消这组最值得对照两边的日志。客户端刚收到第 3 条反馈就请求取消。服务端记录请求后约 50 毫秒打印 CANCELED final_count=3。这个时间只代表这次运行，不能当成固定延迟。
