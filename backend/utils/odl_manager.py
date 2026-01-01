import requests
import json
import time
from typing import Dict, List, Tuple, Optional, Any
from requests.auth import HTTPBasicAuth
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ODLManager:
    """ODL控制器管理器"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:8181", 
                 username: str = "admin", password: str = "admin"):
        """
        初始化ODL管理器
        
        Args:
            base_url: ODL控制器基础URL
            username: ODL用户名
            password: ODL密码
        """
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.auth = HTTPBasicAuth(username, password)
        self.connected = False
        self.session = None
        
        # 测试连接
        self.test_connection()
    
    def _get_session(self) -> requests.Session:
        """获取或创建请求会话"""
        if self.session is None:
            self.session = requests.Session()
            self.session.auth = self.auth
            self.session.headers.update({
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            })
        return self.session
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        测试ODL控制器连接
        
        Returns:
            (success, message): 连接结果和消息
        """
        try:
            session = self._get_session()
            # 尝试获取控制器信息
            url = f"{self.base_url}/restconf/operational/odl-version:version-info"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                self.connected = True
                logger.info(f"ODL控制器连接成功: {self.base_url}")
                return True, "ODL控制器连接成功"
            else:
                self.connected = False
                logger.error(f"ODL控制器连接失败: HTTP {response.status_code}")
                return False, f"HTTP {response.status_code}: {response.text}"
                
        except requests.exceptions.ConnectionError:
            self.connected = False
            logger.error(f"无法连接到ODL控制器: {self.base_url}")
            return False, "无法连接到ODL控制器"
        except requests.exceptions.Timeout:
            self.connected = False
            logger.error("连接ODL控制器超时")
            return False, "连接超时"
        except Exception as e:
            self.connected = False
            logger.error(f"连接ODL控制器异常: {str(e)}")
            return False, f"连接异常: {str(e)}"
    
    def get_switches(self) -> List[Dict[str, Any]]:
        """
        获取所有交换机信息
        
        Returns:
            List[Dict]: 交换机信息列表
        """
        switches = []
        
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes"
            
            response = session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                nodes = data.get('nodes', {}).get('node', [])
                
                for node in nodes:
                    node_id = node.get('id', '')
                    node_info = node.get('node-connector', [])
                    
                    # 提取IP地址
                    ip_address = ''
                    for connector in node_info:
                        if connector.get('id', '').endswith('LOCAL'):
                            addresses = connector.get('address', [])
                            if addresses:
                                ip_address = addresses[0].get('ip', '')
                            break
                    
                    # 提取硬件和软件信息
                    hardware = node.get('hardware', '未知')
                    software = node.get('software', '未知')
                    manufacturer = node.get('manufacturer', '未知')
                    
                    switch_info = {
                        'id': node_id,
                        'ip': ip_address,
                        'hardware': hardware,
                        'software': software,
                        'manufacturer': manufacturer,
                        'description': node.get('description', ''),
                        'port_count': len(node_info),
                        'serial_number': node.get('serial-number', ''),
                        'last_updated': datetime.now().isoformat()
                    }
                    
                    switches.append(switch_info)
                    
                logger.info(f"发现 {len(switches)} 个交换机")
            else:
                logger.warning(f"获取交换机信息失败: HTTP {response.status_code}")
                
        except Exception as e:
            logger.error(f"获取交换机信息异常: {e}")
        
        return switches
    
    def get_switch_detail(self, switch_id: str) -> Optional[Dict[str, Any]]:
        """
        获取交换机详细信息
        
        Args:
            switch_id: 交换机ID
            
        Returns:
            Dict: 交换机详细信息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}"
            
            response = session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                node = data.get('node', [{}])[0]
                
                # 提取端口信息
                connectors = node.get('node-connector', [])
                ports = []
                
                for connector in connectors:
                    port_id = connector.get('id', '')
                    port_info = {
                        'id': port_id,
                        'name': connector.get('name', ''),
                        'state': 'up' if connector.get('state', {}).get('live', False) else 'down',
                        'current_speed': connector.get('current-speed', 0),
                        'maximum_speed': connector.get('maximum-speed', 0),
                        'mac_address': '',
                        'ip_address': ''
                    }
                    
                    # 提取地址信息
                    addresses = connector.get('address', [])
                    if addresses:
                        port_info['mac_address'] = addresses[0].get('mac', '')
                        port_info['ip_address'] = addresses[0].get('ip', '')
                    
                    # 提取端口统计
                    stats = connector.get('opendaylight-port-statistics:flow-capable-node-connector-statistics', {})
                    if stats:
                        port_info.update({
                            'bytes_received': stats.get('bytes', {}).get('received', 0),
                            'bytes_transmitted': stats.get('bytes', {}).get('transmitted', 0),
                            'packets_received': stats.get('packets', {}).get('received', 0),
                            'packets_transmitted': stats.get('packets', {}).get('transmitted', 0)
                        })
                    
                    ports.append(port_info)
                
                switch_detail = {
                    'id': node.get('id', ''),
                    'ip': '',
                    'hardware': node.get('hardware', '未知'),
                    'software': node.get('software', '未知'),
                    'manufacturer': node.get('manufacturer', '未知'),
                    'serial_number': node.get('serial-number', ''),
                    'description': node.get('description', ''),
                    'ports': ports,
                    'port_count': len(ports)
                }
                
                return switch_detail
            else:
                logger.warning(f"获取交换机详情失败: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取交换机详情异常: {e}")
            return None
    
    def get_flows(self, switch_id: str) -> Optional[List[Dict[str, Any]]]:
        """
        获取指定交换机的流表
        
        Args:
            switch_id: 交换机ID
            
        Returns:
            List[Dict]: 流表项列表
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}/table/0"
            
            response = session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                flows = []
                
                # 解析流表数据
                flow_entries = data.get('flow-node-inventory:table', [{}])[0].get('flow', [])
                
                for flow in flow_entries:
                    # 解析匹配条件
                    match_conditions = flow.get('match', {})
                    match_info = {}
                    
                    for key, value in match_conditions.items():
                        if key == 'in-port':
                            match_info['in_port'] = value
                        elif key == 'ethernet-match':
                            if 'ethernet-source' in value:
                                match_info['src_mac'] = value['ethernet-source']['address']
                            if 'ethernet-destination' in value:
                                match_info['dst_mac'] = value['ethernet-destination']['address']
                        elif key == 'ipv4-source':
                            match_info['src_ip'] = value
                        elif key == 'ipv4-destination':
                            match_info['dst_ip'] = value
                    
                    # 解析动作
                    instructions = flow.get('instructions', {}).get('instruction', [])
                    actions = []
                    
                    for instruction in instructions:
                        if 'apply-actions' in instruction:
                            apply_actions = instruction['apply-actions'].get('action', [])
                            for action in apply_actions:
                                if 'output-action' in action:
                                    actions.append({
                                        'type': 'output',
                                        'port': action['output-action'].get('output-node-connector', '')
                                    })
                                elif 'meter-action' in action:
                                    actions.append({
                                        'type': 'meter',
                                        'meter_id': action['meter-action'].get('meter-id', 0)
                                    })
                    
                    flow_info = {
                        'id': flow.get('id', ''),
                        'table_id': flow.get('table_id', 0),
                        'priority': flow.get('priority', 0),
                        'match': match_info,
                        'actions': actions,
                        'instructions': instructions,
                        'cookie': flow.get('cookie', 0),
                        'byte_count': flow.get('byte-count', 0),
                        'packet_count': flow.get('packet-count', 0),
                        'duration_sec': flow.get('duration', {}).get('second', 0),
                        'timeout': flow.get('idle-timeout', 0)
                    }
                    
                    flows.append(flow_info)
                
                logger.info(f"获取交换机 {switch_id} 的 {len(flows)} 个流表项")
                return flows
            else:
                logger.warning(f"获取流表失败: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取流表异常: {e}")
            return None
    
    def set_bandwidth_limit(self, switch_id: str, port_no: int, 
                           bandwidth_kbps: int) -> Tuple[bool, str]:
        """
        设置端口带宽限制
        
        Args:
            switch_id: 交换机ID
            port_no: 端口号
            bandwidth_kbps: 带宽限制（kbps）
            
        Returns:
            (success, message): 设置结果和消息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 1. 创建meter（带宽限制器）
            meter_id = port_no
            meter_data = {
                "meter": {
                    "meter-id": meter_id,
                    "flags": "meter-kbps",
                    "meter-band-headers": {
                        "meter-band-header": [
                            {
                                "band-id": 0,
                                "meter-band-types": {
                                    "flags": "meter-band-color-aware"
                                },
                                "drop-rate": bandwidth_kbps,
                                "drop-burst-size": 1000
                            }
                        ]
                    }
                }
            }
            
            meter_url = f"{self.base_url}/restconf/config/opendaylight-meter:meter-nodes/meter-node/{encoded_id}/meter/{meter_id}"
            response = session.put(meter_url, json=meter_data, timeout=10)
            
            if response.status_code not in [200, 201, 204]:
                logger.error(f"创建meter失败: HTTP {response.status_code}, {response.text}")
                return False, f"创建meter失败: HTTP {response.status_code}"
            
            # 2. 创建流表项应用meter
            flow_id = f"bandwidth_limit_{port_no}"
            flow_data = {
                "flow": [
                    {
                        "id": flow_id,
                        "priority": 200,
                        "table_id": 0,
                        "match": {
                            "in-port": str(port_no)
                        },
                        "instructions": {
                            "instruction": [
                                {
                                    "order": 0,
                                    "apply-actions": {
                                        "action": [
                                            {
                                                "order": 0,
                                                "meter-action": {
                                                    "meter-id": meter_id
                                                }
                                            },
                                            {
                                                "order": 1,
                                                "output-action": {
                                                    "output-node-connector": "NORMAL"
                                                }
                                            }
                                        ]
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
            
            flow_url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/{flow_id}"
            response = session.put(flow_url, json=flow_data, timeout=10)
            
            if response.status_code in [200, 201, 204]:
                logger.info(f"端口 {port_no} 带宽限制设置为 {bandwidth_kbps}kbps")
                return True, f"端口 {port_no} 带宽限制设置为 {bandwidth_kbps}kbps"
            else:
                logger.error(f"创建流表失败: HTTP {response.status_code}, {response.text}")
                return False, f"创建流表失败: HTTP {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            logger.error(f"设置带宽限制网络错误: {e}")
            return False, f"网络错误: {str(e)}"
        except Exception as e:
            logger.error(f"设置带宽限制异常: {e}")
            return False, f"设置异常: {str(e)}"
    
    def clear_bandwidth_limit(self, switch_id: str, port_no: int) -> Tuple[bool, str]:
        """
        清除端口带宽限制
        
        Args:
            switch_id: 交换机ID
            port_no: 端口号
            
        Returns:
            (success, message): 清除结果和消息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 1. 删除meter
            meter_id = port_no
            meter_url = f"{self.base_url}/restconf/config/opendaylight-meter:meter-nodes/meter-node/{encoded_id}/meter/{meter_id}"
            
            response = session.delete(meter_url, timeout=10)
            
            # 2. 删除流表项
            flow_id = f"bandwidth_limit_{port_no}"
            flow_url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/{flow_id}"
            
            response = session.delete(flow_url, timeout=10)
            
            # 即使返回404也认为是成功（可能已经不存在）
            if response.status_code in [200, 204, 404]:
                logger.info(f"端口 {port_no} 带宽限制已清除")
                return True, f"端口 {port_no} 带宽限制已清除"
            else:
                logger.warning(f"清除带宽限制返回非预期状态: HTTP {response.status_code}")
                return False, f"清除失败: HTTP {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            logger.error(f"清除带宽限制网络错误: {e}")
            return False, f"网络错误: {str(e)}"
        except Exception as e:
            logger.error(f"清除带宽限制异常: {e}")
            return False, f"清除异常: {str(e)}"
    
    def install_default_flows(self, switch_id: str) -> Tuple[bool, str]:
        """
        安装默认流表
        
        Args:
            switch_id: 交换机ID
            
        Returns:
            (success, message): 安装结果和消息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 默认table-miss流（发送到控制器）
            table_miss_flow = {
                "flow": [
                    {
                        "id": "table_miss",
                        "priority": 0,
                        "table_id": 0,
                        "match": {},
                        "instructions": {
                            "instruction": [
                                {
                                    "order": 0,
                                    "apply-actions": {
                                        "action": [
                                            {
                                                "order": 0,
                                                "output-action": {
                                                    "output-node-connector": "CONTROLLER"
                                                }
                                            }
                                        ]
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
            
            url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/table_miss"
            
            response = session.put(url, json=table_miss_flow, timeout=10)
            if response.status_code in [200, 201, 204]:
                logger.info("默认流表安装成功")
                return True, "默认流表安装成功"
            else:
                logger.error(f"安装默认流表失败: HTTP {response.status_code}, {response.text}")
                return False, f"安装默认流表失败: HTTP {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            logger.error(f"安装默认流表网络错误: {e}")
            return False, f"网络错误: {str(e)}"
        except Exception as e:
            logger.error(f"安装默认流表异常: {e}")
            return False, f"安装异常: {str(e)}"
    
    def get_topology(self) -> Optional[Dict[str, Any]]:
        """
        获取网络拓扑
        
        Returns:
            Dict: 网络拓扑信息
        """
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/network-topology:network-topology"
            
            response = session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                
                # 简化拓扑信息
                topology = {
                    'nodes': [],
                    'links': [],
                    'clusters': []
                }
                
                # 解析拓扑
                topologies = data.get('network-topology', {}).get('topology', [])
                
                for topo in topologies:
                    # 节点
                    nodes = topo.get('node', [])
                    for node in nodes:
                        node_info = {
                            'id': node.get('node-id', ''),
                            'type': 'switch' if 'openflow' in node.get('node-id', '') else 'host',
                            'supporting-node': node.get('supporting-node', [])
                        }
                        topology['nodes'].append(node_info)
                    
                    # 链接
                    links = topo.get('link', [])
                    for link in links:
                        link_info = {
                            'id': link.get('link-id', ''),
                            'source': link.get('source', {}).get('source-node', ''),
                            'destination': link.get('destination', {}).get('dest-node', ''),
                            'source_port': link.get('source', {}).get('source-tp', ''),
                            'destination_port': link.get('destination', {}).get('dest-tp', '')
                        }
                        topology['links'].append(link_info)
                
                return topology
            else:
                logger.warning(f"获取拓扑失败: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取拓扑异常: {e}")
            return None
    
    def get_network_stats(self) -> Dict[str, Any]:
        """
        获取网络统计信息
        
        Returns:
            Dict: 网络统计信息
        """
        try:
            switches = self.get_switches()
            
            stats = {
                'timestamp': time.time(),
                'switch_count': len(switches),
                'total_ports': 0,
                'total_bandwidth_applied': 0,
                'odl_connected': self.connected,
                'odl_url': self.base_url
            }
            
            # 计算总端口数
            for switch in switches:
                stats['total_ports'] += switch.get('port_count', 0)
            
            return stats
            
        except Exception as e:
            logger.error(f"获取网络统计异常: {e}")
            return {
                'timestamp': time.time(),
                'switch_count': 0,
                'total_ports': 0,
                'total_bandwidth_applied': 0,
                'odl_connected': self.connected,
                'odl_url': self.base_url
            }
    
    def get_port_stats(self, switch_id: str, port_no: int) -> Optional[Dict[str, Any]]:
        """
        获取端口统计信息
        
        Args:
            switch_id: 交换机ID
            port_no: 端口号
            
        Returns:
            Dict: 端口统计信息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            encoded_port = requests.utils.quote(f"{port_no}", safe='')
            
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}/node-connector/{encoded_port}"
            
            response = session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                connector = data.get('node-connector', [{}])[0]
                
                # 提取统计信息
                stats_data = connector.get('opendaylight-port-statistics:flow-capable-node-connector-statistics', {})
                
                port_stats = {
                    'port_id': port_no,
                    'state': 'up' if connector.get('state', {}).get('live', False) else 'down',
                    'bytes_received': stats_data.get('bytes', {}).get('received', 0),
                    'bytes_transmitted': stats_data.get('bytes', {}).get('transmitted', 0),
                    'packets_received': stats_data.get('packets', {}).get('received', 0),
                    'packets_transmitted': stats_data.get('packets', {}).get('transmitted', 0),
                    'receive_errors': stats_data.get('receive-errors', 0),
                    'transmit_errors': stats_data.get('transmit-errors', 0),
                    'receive_drops': stats_data.get('receive-drops', 0),
                    'transmit_drops': stats_data.get('transmit-drops', 0),
                    'collisions': stats_data.get('collision-count', 0)
                }
                
                return port_stats
            else:
                logger.warning(f"获取端口统计失败: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取端口统计异常: {e}")
            return None
    
    def get_odl_version(self) -> Optional[str]:
        """
        获取ODL控制器版本
        
        Returns:
            str: ODL版本号
        """
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/odl-version:version-info"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                version_info = data.get('version-info', {})
                return version_info.get('odl-version', '未知版本')
            else:
                return None
                
        except Exception as e:
            logger.error(f"获取ODL版本异常: {e}")
            return None
    
    def delete_all_flows(self, switch_id: str) -> Tuple[bool, str]:
        """
        删除所有流表项
        
        Args:
            switch_id: 交换机ID
            
        Returns:
            (success, message): 删除结果和消息
        """
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 获取当前所有流表
            flows = self.get_flows(switch_id)
            if not flows:
                return True, "没有流表项需要删除"
            
            # 删除所有流表项
            deleted_count = 0
            for flow in flows:
                flow_id = flow.get('id')
                if flow_id:
                    flow_url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/{flow_id}"
                    response = session.delete(flow_url, timeout=5)
                    
                    if response.status_code in [200, 204, 404]:
                        deleted_count += 1
            
            logger.info(f"删除了 {deleted_count} 个流表项")
            return True, f"成功删除 {deleted_count} 个流表项"
            
        except Exception as e:
            logger.error(f"删除流表异常: {e}")
            return False, f"删除流表异常: {str(e)}"
    
    def get_switch_health(self, switch_id: str) -> Dict[str, Any]:
        """
        获取交换机健康状态
        
        Args:
            switch_id: 交换机ID
            
        Returns:
            Dict: 交换机健康状态
        """
        try:
            health = {
                'switch_id': switch_id,
                'timestamp': time.time(),
                'connected': False,
                'last_seen': None,
                'port_status': {},
                'flow_count': 0
            }
            
            # 获取交换机详情
            detail = self.get_switch_detail(switch_id)
            if detail:
                health['connected'] = True
                health['port_count'] = len(detail.get('ports', []))
                
                # 统计端口状态
                up_ports = 0
                for port in detail.get('ports', []):
                    if port.get('state') == 'up':
                        up_ports += 1
                
                health['port_status'] = {
                    'total': len(detail.get('ports', [])),
                    'up': up_ports,
                    'down': len(detail.get('ports', [])) - up_ports
                }
            
            # 获取流表数量
            flows = self.get_flows(switch_id)
            if flows:
                health['flow_count'] = len(flows)
            
            return health
            
        except Exception as e:
            logger.error(f"获取交换机健康状态异常: {e}")
            return {
                'switch_id': switch_id,
                'timestamp': time.time(),
                'connected': False,
                'error': str(e)
            }