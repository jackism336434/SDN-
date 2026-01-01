# SDN-
基于身份验证的SDN带宽分配器
## 一、源码解压/获取

包含以下模块：

  `项目源码.zip`：包含所有 Python 源码，包括数据库初始化、ODL 管理器、后端接口、主程序运行模块及 Mininet 拓扑脚本。
    app.py:主程序入口
    odl_manager.py:odl带宽管理，包括创建流表，下发meter表项
    database.py:数据库管理
    routes.py:python后端接口，及前端界面

## 二、安装运行环境配置

### 1. 系统要求

- 操作系统：Ubuntu 24.04
    
- Python 版本：Python 3.7+
    
- 网络仿真工具：Mininet
    
- SDN 控制器：OpenDaylight（ODL）

- python框架：flask
### 2. 安装依赖

``` bash

# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Python3 和 pip
sudo apt install python3 python3-pip -y

# 安装 Flask 和其他依赖
pip3 install flask flask-cors requests sqlite3 hashlib

# 安装 Mininet
git clone https://github.com/mininet/mininet.git
cd mininet
sudo make install

# 安装 iperf（用于带宽测试）
sudo apt install iperf -y
```

### 3. 启动 OpenDaylight 控制器

- 下载并解压 ODL（我们这里用的是 0.6.3-Carbon 版本）
    
- 启动 ODL：

```bash
cd ~/distribution-karaf
./bin/karaf
```

- 安装必要特性：
    
```bash
feature:install odl-restconf odl-l2switch-switch odl-mdsal-apidocs odl-dlux-core
```

## 三、网络拓扑结构与各结点配置

### 拓扑结构

使用 Mininet 构建单交换机多主机拓扑，所有主机连接到一个 OpenFlow 交换机，交换机由远程 ODL 控制器控制。

```
[admin] [staff] [guest] [video] [iot] [server]
   |      |       |       |       |       |
   ----------------------------------------
                   |
                 [s1] -- OpenFlow13
                   |
               ODL Controller (127.0.0.1:6653)
```

### 各结点配置

| 主机名    | IP 地址      | MAC 地址            | 角色  | 默认带宽     | 对应端口 |
| :----- | :--------- | :---------------- | :-- | :------- | :--- |
| admin  | 10.0.0.10  | 00:00:00:00:00:10 | 管理员 | 50 Mbps  | 1    |
| staff  | 10.0.0.20  | 00:00:00:00:00:20 | 员工  | 20 Mbps  | 2    |
| guest  | 10.0.0.30  | 00:00:00:00:00:30 | 访客  | 5 Mbps   | 3    |
| video  | 10.0.0.40  | 00:00:00:00:00:40 | 视频  | 100 Mbps | 4    |
| iot    | 10.0.0.50  | 00:00:00:00:00:50 | IoT | 2 Mbps   | 5    |
| server | 10.0.0.100 | 00:00:00:00:00:99 | 服务器 | 无限制      | 6    |


## 四、实验/演示系统的主要功能和运行步骤

### 功能概览

- 用户登录与身份识别
    
- 基于端口的带宽限制设置
    
- 猜谜游戏赢取带宽奖励
    
- 实时查看用户与策略信息
    
- 网络连通性与带宽测试
    

### 启动步骤

1. **启动 ODL 控制器**
```bash
#切换到odl控制器的安装目录

./bin/karaf


```



    
2. **运行主程序**
    

```bash
python3 app.py
```

3. **启动 Mininet 拓扑**
    

```bash
sudo python3 test_network.py
```

4. **访问 Web 界面**
    

打开浏览器访问：  
[http://localhost:5000](http://localhost:5000/)


## 五、各操作期望结果

| 操作        | 输入                                | 期望结果                      |
| :-------- | :-------------------------------- | :------------------------ |
| 测试 ODL 连接 | 点击“测试ODL连接”                       | 显示“✓ ODL控制器连接成功”          |
| 用户登录      | 用户名/密码：admin/admin123             | 显示用户详情与带宽限制               |
| 设置带宽      | 用户名：admin，端口：1，带宽：10000           | 显示“✓ 带宽限制设置成功”            |
| 清除带宽      | 用户名：admin，端口：1                    | 显示“✓ 已清除端口 1 的带宽限制”       |
| 加载谜题      | 点击“加载谜题”                          | 显示所有可用谜题与奖励               |
| 提交答案      | 输入正确答案                            | 显示“✓ 恭喜！回答正确！获得 Xkbps 奖励” |
| 查看答题历史    | 点击“查看我的答题记录”                      | 显示所有答题记录与奖励               |
| 添加用户      | 输入新用户信息                           | 显示“✓ 用户 X 添加成功”           |
| 查看用户列表    | 点击“查看所有用户”                        | 显示所有用户与角色、带宽等信息           |
| 查看策略列表    | 点击“查看所有策略”                        | 显示所有已设置的带宽策略              |
| 安装默认流表    | 点击“安装默认流表”                        | 显示“✓ 默认转发规则安装成功”          |
| 带宽测试（CLI） | `admin iperf -c 10.0.0.100 -t 10` | 显示带宽测试结果，符合设定限制           |

