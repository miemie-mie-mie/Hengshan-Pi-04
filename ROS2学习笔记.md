首先给老大我的GitHub网址 https://github.com/miemie-mie-mie/Hengshan-Pi-04

**衡山Π第四次考核**　张泽扬　南华大学26级数据科学与大数据技术专业

**task1**和**task2**的代码都在src里面，点开lab_nodes再点开scripts就可以看到四个Python文件了。还有两个文件我单独放到了lab_interfaces里面，一个是.msg，一个是.action。

进阶的取消也做了。下面先是笔记，四张运行截图都放在这个文件的最后面了，辛苦老大查阅了。

## 下面是**task1**

这道题里面最简单的一步应该就是加法了，两个数中间放一个加号就可以了。问题是我加法写在一个文件里面，两个数又在另外一个文件里面，运行的时候他怎么知道我要加的是哪两个数呢？

我这里的做法是自己写一个Numbers.msg，里面一共就两行

int32 num1

int32 num2

拿上次写的类和对象来说，Numbers就相当于那个类，Numbers(num1=1, num2=7)就是我具体创建出来的一个对象。下一秒我又创建了一个，里面装的是2和7。把这两个数放在一起发，收到哪一组就加哪一组。

**发布方和订阅方的建立**

先用rclpy.init()初始化，没另外传参数。NumberPublisher和SumSubscriber都继承了Node，super().__init__()里面分别填的是'numbers_pub'和'sum_sub'。这两个名字可以不一样，而且我这里就是不一样的。

那么哪里要一样呢？

self.create_publisher(Numbers, '/numbers', 10)

self.create_subscription(Numbers, '/numbers', self.add, 10)

前面两个参数，一个是消息的类型，一个是话题的名字。发布方得到了一个Publisher对象，订阅方得到了一个Subscription对象。订阅方还多出来一个self.add，意思就是收到以后让谁来处理。

最后那个10是保留最近多少条消息。我这里一秒发一次，写在了另外一个地方。

self.create_timer(1.0, self.send_pair)返回一个定时器Timer。前面的1.0是秒数，后面是到时间了要调用的函数。send_pair()不用另外传东西进去，创建好消息以后调用self.pub.publish(msg)发出去。这两个函数都返回None。

订阅方的add(self, msg)里面的msg就是收到的那个对象，用msg.num1+msg.num2得到和。get_logger()拿到日志器，info()里面放要打印的字符串。add也没有把和return回去，所以发布方并不知道我算出来等于几。

这两个程序里面都有rclpy.spin(node)，把节点传进去，让执行器等着处理定时器和订阅的回调。退出以后用destroy_node()销毁节点，再用rclpy.try_shutdown()关闭通信环境。

## 接下来是**task2**

假如我让一个人从1数到10，他数到3的时候，我突然跟他说算了算了，不用数了。

那么我刚才让他数到几？10。他最后数到了几？3。他有没有完成我一开始交给他的任务？没有。

**Goal**就是我让他数到的那个10，写在target里面。

**Feedback**就是他边数边告诉我，1、2、3，写在current_count里面。

**Result**就是最后到底数到了几，写在final_count里面。这一次后面两个数恰好都是3。

写CountUp.action的时候顺序是Goal、Result、Feedback，每一段之间用三个减号隔开，三个数我都用了int32。到底是数完了还是取消了，要另外看状态。

**为什么不用task1里面的Topic呢？**

假如现在只给老大看我终端里面的1、2、3，后面什么都没有了。那我一开始到底是让他数到3，还是让他数到10，中途又取消了？光看这三个数我也不知道。还有一种可能，他还在数，我这边收不到了。

用Topic当然也能做，那我还得给每一次计数编个号，告诉他我要取消的是哪一次，再让他告诉我到底取没取消成功。Action里面已经有这些东西了，直接用就可以了。

**下面是服务端count_server.py**

Counter也是Node的子类，创建ActionServer的时候，依次把当前节点self、动作类型CountUp、名字'/count_up'和self.execute传进去。goal_callback填self.check_goal，cancel_callback填self.cancel。得到的服务端对象保存在self.server里面。

**check_goal(self, goal)**，刚收到目标的时候调用。看一下goal.target，大于0返回GoalResponse.ACCEPT，小于等于0返回GoalResponse.REJECT。老大给的第二组数据是0，所以他在这里就被拒绝了，根本没轮到下面的execute。

**execute(self, handle)**，目标被接受以后执行。这里的handle是ServerGoalHandle，handle.request.target才是我要数到的数。每过一秒加一次1，把CountUp.Feedback(current_count=count)传给handle.publish_feedback()。这个方法返回None，数还要接着数。

数完了调用handle.succeed()，取消了调用handle.canceled()，两个方法都不用再传参数，都返回None。那最后那个数是怎么给过去的？是execute里面return的CountUp.Result(final_count=count)。

**cancel(self, handle)**，有人要取消这个目标的时候调用，返回CancelResponse.ACCEPT。真正让循环停下来的是execute里面读到handle.is_cancel_requested为真了。这个是属性，后面不用加括号。

**这里还有一个挺有意思的地方**

我明明是一秒数一次，代码里面怎么还有个0.05？

如果直接让他睡一整秒，刚睡着我就说不用数了，他还得等这一秒过去才知道。我用time.monotonic()算出下一次该数数的时间，每次最多睡0.05秒就起来看一下，有没有人喊停。看了二十次也只加一次1。

ReentrantCallbackGroup()得到一个允许回调并发执行的组，传给上面的callback_group。MultiThreadedExecutor(num_threads=4)创建一个有四个工作线程的执行器。add_node(node)把服务端节点加进去，返回有没有加成功，spin()开始调度。这样计数的时候还有别的线程可以处理取消请求。

## 接着是客户端count_client.py

这一次两个包都编译通过了，一运行客户端就报错了，报错的位置十分的靠前，连数字都还没发出去。

self.handle = None

AttributeError: handle cannot be modified after node creation

本来是打算空一个位置出来，等一下放目标的句柄。结果父类Node里面已经有一个handle了，而且不让我改。最后把我自己写的那几个self.handle都改成了self.goal_handle。上一次写继承的时候说子类可以继承父类的东西，这一次倒是实实在在的碰到了。

**CounterClient**创建的时候传进去一个布尔值，表示要不要收到第三次反馈以后取消。argparse从命令行读target和--cancel，run(target)里面传的是要数到的数字。运行结束或者被拒绝了，run都返回None。

**ActionClient(self, CountUp, '/count_up')**，和服务端用同一种类型和同一个名字，得到客户端对象。wait_for_server(timeout_sec=10.0)最多等服务端10秒，等到了返回True，没等到返回False。这个10秒和我要他数到10一点关系都没有。

**send_goal_async(goal, feedback_callback=self.feedback)**，goal是CountUp.Goal(target=target)。发出去以后得到一个Future，可以理解成先给我留个位置，等有了答复再去取。

rclpy.spin_until_future_complete(self, sent, timeout_sec=10.0)里面依次是节点、要等的Future和最多等多久。这个函数本身返回None。sent.done()看等没等到，sent.result()拿到ClientGoalHandle，再看他的accepted。

**get_result_async()**，目标被接受以后就可以对这个句柄调用了，不用传参数，得到的又是一个Future。这次等的是最后的结果。等的过程中还可以收到反馈。

**feedback(self, msg)**，每收到一次反馈就调用一次，打印msg.feedback.current_count，自己再记一下这是第几次。代码里面判断的是self.received == 3，老大要求的是第三次收到反馈，所以我数的是收到了几次。

带了--cancel才会调用目标句柄的cancel_goal_async()，不用传参数，返回一个Future。用add_done_callback(self.cancel_reply)登记一下，有了答复就调用cancel_reply(self, future)，看看future.result().goals_canceling里面有没有目标。两个回调都返回None。

这里我觉得最容易弄混的是，前面已经有一个result()了，怎么后面又有一个result()。前面问的是接不接，取消的时候问的是同不同意取消，最后一次才问他到底数到了几。最后这个答复里面，reply.status对照GoalStatus看状态，reply.result.final_count看数字。

## 终于到**task3**了

**我在这台电脑上发了两个数，为什么同一个局域网里面，另外一台电脑也可以收到？**

先说一下，我这次的两个程序都是在同一个Ubuntu虚拟机里面运行的。下面跨电脑这一部分写的是原理。

假如我把task1里面的发布方留在我的电脑上，订阅方放到老大的电脑上。翻一下我上面写的两个函数，里面既没有填老大的ip地址，也没有填老大的节点名字。那这两个东西是怎么找到对方的呢？

先把1和7从我写的程序里面发出去。按我这次用的python和DDS来分，我把中间经过的东西分成了六层。

**第一层，自己写的程序。**我在send_pair里面把1和7装进msg，调用publish(msg)。

**第二层，rclpy。**我用python写的节点、发布器、订阅器都是在这里用到的。换成C++，经常看到的就是rclcpp了。

**第三层，rcl。**上面两种语言写法不一样，下面有一部分共同的事情，比如创建节点和发布器，交给这一层的C接口去做。

**第四层，rmw。**发布一条消息、从订阅里面取一条消息，都有对应的接口。具体用哪一种中间件，往这一层下面看。

**第五层，DDS。**发布方这边有DataWriter，订阅方那边有DataReader。谁和谁能配到一起，数据怎么分发，就和这一部分有关了。常见的DDS实现之间用RTPS协议交换发现信息和数据。

**第六层，传输。**跨电脑常用UDP。同一台电脑上还可能用共享内存。我这次只看了终端输出，具体走的哪一种不能光凭截图确定。

**那么上面那个ip地址的问题呢？**

在常见的DDS自动发现方式下面，先通过SPDP发现同一个域里面还有哪些参与者，这一步常常用到组播。接着通过SEDP交换各自有哪些发布端和订阅端、话题叫什么、类型是什么、对通信有什么要求。这样就可以知道数据往哪里发了。

举个例子，我这边用了域42，老大那边还在默认的域0。即使两边都写的/numbers，正常情况下他也收不到。两个域调成一样了，还得看网卡选对没有，局域网允不允许组播，防火墙放不放行。

还有一个QoS，假如我说我尽量给你送过去，丢了就丢了，老大说我要求可靠传输。那也配不到一起。反过来我提供RELIABLE，他只要求BEST_EFFORT，可靠性这一项就可以配上了。

跨电脑传过去的也不是我这个python对象在内存里面的地址。两边编译过同一个Numbers.msg，有对应的类型支持，发送时可以把两个整数按规定的格式序列化成字节，接收的时候再还原。读端有了可以取的数据，执行器等到订阅就绪，取出消息，最后才轮到我写的add，算出来等于8。

**Fast DDS和Cyclone DDS**

这两个是DDS的两种实现。Fast DDS是eProsima的，对应rmw_fastrtps_cpp。Cyclone DDS是Eclipse的，对应rmw_cyclonedds_cpp。换了以后1加7还是等于8，选择哪张网卡、怎么发现对方、占多少资源就可能不一样了。

真要比较的话，我觉得拿这道题里面的两个整数一秒钟发一次，两个都能收到，也看不出来什么。换成相机，固定好分辨率和帧率，用同样的两台电脑，看一秒钟能收到几张，收到的照片又是多久以前拍的，还要看CPU占了多少。这一部分我没有做对比实验。

**那Action底下又是什么？**

上面写了半天的/count_up，拆开来看，里面有三个服务和两个话题。send_goal问接不接，cancel_goal问可不可以取消，get_result要最后的结果。这三个都是一问一答。feedback不停的发进度，status发目标的状态，这两个用的就是前面学的话题。每一次发的目标还有自己的编号，所以两次都让他数到5，也能分清是哪一次。

**ROS2真的是必须的吗？**

我觉得不是。就比如task1，我要是只想知道1加7等于几，写个print(1+7)，这次考核的第一道题差不多就可以结束了。

但是假如我负责识别车，老大负责控制车。我这边的摄像头还没装好，难道老大就一直坐在旁边等我把摄像头装好吗？先商量好发什么，坐标是相对于哪里的，单位是米还是厘米，然后我写个程序，先给他发几个坐标，他就可以开始调了。等我真的识别出来了，再把发假坐标的程序关掉，换成识别的程序。

还有一种情况，车跑了十圈，第七圈识别错了一次。现在让我再跑十圈，他不一定还会在第七圈错。要是之前用rosbag2把图像和识别结果录了下来，就可以把出错的那一段拿出来反复看。这也是我觉得ROS2好用的地方。除了通信，还有编译功能包、启动节点、查看话题、录制和回放这一类工具。

**顺便记一下版本**

我用的是Ubuntu 24.04.4，装的是ROS 2 Jazzy。Ubuntu 22.04常用Humble，Ubuntu 20.04常搭配Foxy。还有一个Noetic，也是经常和20.04放在一起说的，但是他是ROS 1的最后一个版本。ROS 1里面有Master帮忙找节点，ROS 2从2017年的Ardent开始有了正式版，常用的DDS可以分布式发现。

下面是**task1**的截图

![1](screenshots/01-topic.png)

前面三个是发出去的，后面三个是收到以后算出来的。7一直没变，所以前面的1、2、3到下面就成了8、9、10。

**task2**，先让他数到5

![2](screenshots/02-success.png)

从1数到了5。再看了一下服务端的时间，第一次反馈到第五次反馈差了4秒多一点。五个数中间有四个间隔，算上发完目标等第一个1的那一秒，刚好是五秒左右。

接下来让他数到0

![3](screenshots/03-rejected.png)

就这么一行，后面没有了。0也确实发过去了，服务端的记录里面有一句Rejected target=0。

最后是**进阶**，数到10，中途取消

![4](screenshots/04-canceled.png)

上面那个Cancel accepted=True是同意我取消，最下面那个CANCELED才是已经取消了。又去翻了一下server.log，从收到取消请求到停下来大约用了0.05秒，最后停在了3。
一开始让他数到10，最后只数到了3，这一次倒是数到10就做错了。
