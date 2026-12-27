# 衡山Π第四次考核

张泽扬　南华大学26级数据科学与大数据技术专业

首先跟老大说一下我这次的代码都放在哪里了。

点开src以后里面有两个文件夹，四个Python文件我全放在了[这里](src/lab_nodes/scripts)。还有两个文件，一个是task1自己写的[消息](src/lab_interfaces/msg/Numbers.msg)，一个是task2的[CountUp.action](src/lab_interfaces/action/CountUp.action)，这两个我放在了另外一个文件夹里面。

[task3的笔记](ROS2学习笔记.md)也在这里面，往下翻就可以看到。要是老大已经看过我交的[那个PDF](docs/张泽扬_视觉组第四次考核.pdf)了，这个就不用再看一遍了，里面写的是一样的。

## 怎么运行呢？

我用的是Ubuntu 24.04，装的ROS 2是Jazzy。电脑上装好了ROS 2和colcon以后，把代码下载下来解压，找到demo.sh，在他旁边的空白处点右键，打开终端，输入

```bash
bash demo.sh
```

这个文件会先把两个包编译好，然后从task1一直运行到最后的进阶。中途有几次他会停在那里等我截图，直接按一下回车就可以接着往下走了。

## 下面是task1

[点这里看运行截图](screenshots/01-topic.png)

我把第二个数固定成了7，第一个数从1开始往上加。所以前面发出去的是1和7、2和7、3和7，下面算出来的就是8、9、10。

这里有个地方，光看截图的话好像是我先发了三次，发完了才开始做加法。其实我把两个程序打印出来的东西分别存了下来，最后先打印的发布方，再打印的订阅方。看一下每一行前面的时间就知道了，1和7发过去的时候，8就已经算出来了，根本没等到3和7。

## 接着是task2

[让他数到5](screenshots/02-success.png)，这个很顺利，1、2、3、4、5，数完了。

[让他数到0](screenshots/03-rejected.png)，这张图里面就一句话，target=0 REJECTED。确实就这么多，没截少。老大要求从1开始数，0在开始数之前就被拒绝了。

[最后让他数到10](screenshots/04-canceled.png)，这一次他只数到了3。因为我给客户端加了个--cancel，收到第三次反馈就让他不用数了。老大要是想看他老老实实数到10，把下面最后一行的--cancel去掉就可以了。

## 如果只想试一下最后这个取消

先在刚才那个文件夹里面开一个终端，前面跑过demo.sh的话，第二行编译的命令就可以省掉了。

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-up-to lab_nodes
source install/setup.bash
ros2 run lab_nodes count_server
```

这个终端先别关，在同一个文件夹里面再开一个终端，输入

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run lab_nodes count_client 10 --cancel
```

这时候两个窗口放在一起看就很清楚了。一个说不数了，另外一个收到以后就停了。最后看一下两边停在了几，我这次[客户端](evidence/10.log)和[服务端](evidence/server.log)都是3。

试完了回到第一个窗口按Ctrl+C就可以关掉了。辛苦老大查阅了。
