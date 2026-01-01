
#!/usr/bin/env python
from mininet.net import Mininet
from mininet.node import Controller, RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink
import time
import os

class SDNBandwidthNetwork:
    def __init__(self):
        self.net = None
        self.odl_ip = '127.0.0.1'
        self.odl_port = 6653
        
    def create_network(self):
        """创建测试网络"""
        info('*** 创建SDN带宽测试网络\n')
        
        # 使用ODL作为控制器
        net = Mininet(controller=None, switch=OVSSwitch, link=TCLink)
        
        info('*** 添加ODL控制器\n')
        odl_ctrl = net.addController('c0',
                                   controller=RemoteController,
                                   ip=self.odl_ip,
                                   port=self.odl_port,
                                   protocol='tcp')
        
        info('*** 添加交换机\n')
        s1 = net.addSwitch('s1', protocols='OpenFlow13')
        
        info('*** 添加主机\n')
        # 不同身份的用户主机
        admin_host = net.addHost('admin', ip='10.0.0.10/24', mac='00:00:00:00:00:10')
        staff_host = net.addHost('staff', ip='10.0.0.20/24', mac='00:00:00:00:00:20')
        guest_host = net.addHost('guest', ip='10.0.0.30/24', mac='00:00:00:00:00:30')
        video_host = net.addHost('video', ip='10.0.0.40/24', mac='00:00:00:00:00:40')
        iot_host = net.addHost('iot', ip='10.0.0.50/24', mac='00:00:00:00:00:50')
        
        # 测试服务器
        server = net.addHost('server', ip='10.0.0.100/24', mac='00:00:00:00:00:99')
        
        info('*** 创建链路\n')
        # 所有主机连接到交换机
        net.addLink(admin_host, s1, port1=1, port2=1)
        net.addLink(staff_host, s1, port1=1, port2=2)
        net.addLink(guest_host, s1, port1=1, port2=3)
        net.addLink(video_host, s1, port1=1, port2=4)
        net.addLink(iot_host, s1, port1=1, port2=5)
        net.addLink(server, s1, port1=1, port2=6)
        
        self.net = net
        return net
    
    def start(self):
        """启动网络"""
        info('*** 启动网络\n')
        self.net.start()
        
        info('*** 等待控制器连接\n')
        time.sleep(5)
        
        info('\n*** 测试网络连通性\n')
        self.net.pingAll()
        
        info('\n*** 主机信息:\n')
        for host in self.net.hosts:
            info(f'  {host.name}: IP={host.IP()}, MAC={host.MAC()}\n')
        
        return self.net
    
    def start_iperf_server(self):
        """启动iperf服务器"""
        server = self.net.get('server')
        # 杀死可能存在的iperf进程
        server.cmd('killall iperf 2>/dev/null || true')
        # 启动iperf服务器
        server.cmd('iperf -s -D &')
        info('*** iperf服务器已启动 (在10.0.0.100:5001)\n')
        time.sleep(2)
    
    def test_bandwidth(self, host_name, duration=10):
        """测试主机带宽"""
        host = self.net.get(host_name)
        info(f'\n*** 测试 {host_name} 的带宽\n')
        
        # 使用iperf测试带宽
        cmd = f'iperf -c 10.0.0.100 -t {duration} -i 1 2>&1'
        result = host.cmd(cmd)
        info(f'{result}\n')
        
        # 提取带宽结果
        lines = result.split('\n')
        for line in lines:
            if 'Mbits/sec' in line or 'Kbits/sec' in line:
                info(f'{host_name} 带宽结果: {line.strip()}\n')
                break
    
    def run_cli(self):
        """运行CLI"""
        CLI(self.net)
    
    def stop(self):
        """停止网络"""
        info('*** 停止网络\n')
        self.net.stop()

def main():
    setLogLevel('info')
    
    # 创建测试网络
    test_net = SDNBandwidthNetwork()
    network = test_net.create_network()
    
    try:
        # 启动网络
        test_net.start()
        
        # 启动iperf服务器
        test_net.start_iperf_server()
        
        info('\n' + '='*60 + '\n')
        info('SDN带宽测试系统已就绪\n')
        info('请按以下步骤操作:\n')
        info('1. 访问 http://localhost:5000 设置带宽策略\n')
        info('2. 在Web界面中设置带宽:\n')
        info('   用户名: admin/staff/guest/video/iot\n')
        info('   端口号: 1/2/3/4/5 (分别对应上述用户)\n')
        info('   带宽: 设置限制值 (如10000=10Mbps)\n')
        info('   点击"设置带宽"\n')
        info('3. 返回此窗口测试带宽:\n')
        info('   mininet> admin iperf -c 10.0.0.100 -t 10 -i 1\n')
        info('='*60 + '\n')
        
        # 进入交互模式
        test_net.run_cli()
        
    except KeyboardInterrupt:
        info('\n*** 用户中断\n')
    except Exception as e:
        info(f'\n*** 发生错误: {e}\n')
    finally:
        test_net.stop()

if __name__ == '__main__':
    main()
