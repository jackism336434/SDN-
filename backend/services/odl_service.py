import requests
from requests.auth import HTTPBasicAuth
from typing import Dict, List, Optional, Tuple, Any
import json
import time
import logging
from models.models import SwitchInfo, FlowTableEntry, NetworkTopology

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ODLService:
    """ODL控制器服务"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:8181", 
                 username: str = "admin", password: str = "admin"):
        self.base_url = base_url.rstrip('/')
        self.auth = HTTPBasicAuth(username, password)
        self.connected = False
        self.session = None
        
    def _get_session(self):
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
        """测试与ODL控制器的连接"""
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                self.connected = True
                return True, "连接成功"
            else:
                self.connected = False
                return False, f"HTTP {response.status_code}: {response.text}"
                
        except requests.exceptions.ConnectionError:
            self.connected = False
            return False, "无法连接到ODL控制器"
        except requests.exceptions.Timeout:
            self.connected = False
            return False, "连接超时"
        except Exception as e:
            self.connected = False
            return False, f"连接异常: {str(e)}"
    
    def get_odl_version(self) -> Optional[str]:
        """获取ODL控制器版本"""
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/odl-version:version-info"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('version-info', {}).get('odl-version', '未知')
        except Exception as e:
            logger.error(f"获取ODL版本失败: {e}")
        
        return None
    
    def get_switches(self) -> List[Dict[str, Any]]:
        """获取所有交换机信息"""
        switches = []
        
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                nodes = data.get('nodes', {}).get('node', [])
                
                for node in nodes:
                    node_id = node.get('id', '')
                    node_info = node.get('node-connector', [])
                    
                    # 提取IP地址
                    ip = ''
                    for connector in node_info:
                        if connector.get('id', '').endswith('LOCAL'):
                            addresses = connector.get('address', [])
                            if addresses:
                                ip = addresses[0].get('ip', '')
                            break
                    
                    switch_info = {
                        'id': node_id,
                        'ip': ip,
                        'hardware': node.get('hardware', '未知'),
                        'software': node.get('software', '未知'),
                        'manufacturer': node.get('manufacturer', '未知'),
                        'description': node.get('description', ''),
                        'port_count': len(node_info)
                    }
                    
                    switches.append(switch_info)
                    
            logger.info(f"发现 {len(switches)} 个交换机")
            
        except Exception as e:
            logger.error(f"获取交换机信息失败: {e}")
        
        return switches
    
    def get_flows(self, switch_id: str) -> Optional[List[Dict[str, Any]]]:
        """获取指定交换机的流表"""
        try:
            session = self._get_session()
            # URL编码交换机ID
            encoded_id = requests.utils.quote(switch_id, safe='')
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}/table/0"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                flows = []
                
                # 解析流表数据
                flow_entries = data.get('flow-node-inventory:table', [{}])[0].get('flow', [])
                
                for flow in flow_entries:
                    flow_info = {
                        'id': flow.get('id', ''),
                        'table_id': flow.get('table_id', 0),
                        'priority': flow.get('priority', 0),
                        'match': flow.get('match', {}),
                        'instructions': flow.get('instructions', {}).get('instruction', []),
                        'cookie': flow.get('cookie', 0),
                        'byte_count': flow.get('byte-count', 0),
                        'packet_count': flow.get('packet-count', 0),
                        'duration_sec': flow.get('duration', {}).get('second', 0),
                        'timeout': flow.get('idle-timeout', 0)
                    }
                    flows.append(flow_info)
                
                return flows
            else:
                logger.warning(f"获取流表失败: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"获取流表异常: {e}")
            return None
    
    def set_bandwidth_limit(self, switch_id: str, port_no: int, 
                           bandwidth_kbps: int) -> Tuple[bool, str]:
        """设置带宽限制"""
        try:
            session = self._get_session()
            
            # 构建流表项
            flow_id = f"bandwidth_limit_{port_no}"
            
            # 带宽限制流表规则
            flow_data = {
                "flow": [
                    {
                        "id": flow_id,
                        "priority": 100,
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
                                                "output-action": {
                                                    "output-node-connector": "CONTROLLER"
                                                }
                                            },
                                            {
                                                "order": 1,
                                                "meter-action": {
                                                    "meter-id": port_no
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
            
            # 创建meter（用于带宽限制）
            meter_data = {
                "meter": {
                    "meter-id": port_no,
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
            
            # 发送meter配置
            encoded_id = requests.utils.quote(switch_id, safe='')
            meter_url = f"{self.base_url}/restconf/config/opendaylight-meter:meter-nodes/meter-node/{encoded_id}/meter/{port_no}"
            
            response = session.put(meter_url, json=meter_data, timeout=10)
            if response.status_code not in [200, 201, 204]:
                return False, f"设置meter失败: HTTP {response.status_code}"
            
            # 发送流表配置
            flow_url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/{flow_id}"
            
            response = session.put(flow_url, json=flow_data, timeout=10)
            if response.status_code in [200, 201, 204]:
                logger.info(f"端口 {port_no} 带宽限制设置为 {bandwidth_kbps}kbps")
                return True, f"端口 {port_no} 带宽限制设置为 {bandwidth_kbps}kbps"
            else:
                return False, f"设置流表失败: HTTP {response.status_code}"
                
        except Exception as e:
            logger.error(f"设置带宽限制异常: {e}")
            return False, f"设置带宽限制异常: {str(e)}"
    
    def clear_bandwidth_limit(self, switch_id: str, port_no: int) -> Tuple[bool, str]:
        """清除带宽限制"""
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 删除meter
            meter_url = f"{self.base_url}/restconf/config/opendaylight-meter:meter-nodes/meter-node/{encoded_id}/meter/{port_no}"
            response = session.delete(meter_url, timeout=10)
            
            # 删除流表
            flow_id = f"bandwidth_limit_{port_no}"
            flow_url = f"{self.base_url}/restconf/config/opendaylight-inventory:nodes/node/{encoded_id}/table/0/flow/{flow_id}"
            response = session.delete(flow_url, timeout=10)
            
            logger.info(f"端口 {port_no} 带宽限制已清除")
            return True, f"端口 {port_no} 带宽限制已清除"
            
        except Exception as e:
            logger.error(f"清除带宽限制异常: {e}")
            return False, f"清除带宽限制异常: {str(e)}"
    
    def install_default_flows(self, switch_id: str) -> Tuple[bool, str]:
        """安装默认流表规则"""
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            # 默认的table-miss流（发送到控制器）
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
                return False, f"安装默认流表失败: HTTP {response.status_code}"
                
        except Exception as e:
            logger.error(f"安装默认流表异常: {e}")
            return False, f"安装默认流表异常: {str(e)}"
    
    def get_topology(self) -> Optional[Dict[str, Any]]:
        """获取网络拓扑"""
        try:
            session = self._get_session()
            url = f"{self.base_url}/restconf/operational/network-topology:network-topology"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
            else:
                return None
                
        except Exception as e:
            logger.error(f"获取拓扑失败: {e}")
            return None
    
    def get_network_stats(self) -> Dict[str, Any]:
        """获取网络统计信息"""
        try:
            switches = self.get_switches()
            stats = {
                'switch_count': len(switches),
                'switches': switches,
                'total_ports': sum(s.get('port_count', 0) for s in switches),
                'timestamp': time.time(),
                'odl_version': self.get_odl_version(),
                'connected': self.connected
            }
            return stats
        except Exception as e:
            logger.error(f"获取网络统计失败: {e}")
            return {
                'switch_count': 0,
                'switches': [],
                'total_ports': 0,
                'timestamp': time.time(),
                'odl_version': None,
                'connected': self.connected
            }
    
    def get_port_stats(self, switch_id: str, port_no: int) -> Optional[Dict[str, Any]]:
        """获取端口统计信息"""
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            encoded_port = requests.utils.quote(f"{encoded_id}:{port_no}", safe='')
            
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}/node-connector/{encoded_port}"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
            else:
                return None
                
        except Exception as e:
            logger.error(f"获取端口统计失败: {e}")
            return None
    
    def get_switch_detail(self, switch_id: str) -> Optional[Dict[str, Any]]:
        """获取交换机详细信息"""
        try:
            session = self._get_session()
            encoded_id = requests.utils.quote(switch_id, safe='')
            
            url = f"{self.base_url}/restconf/operational/opendaylight-inventory:nodes/node/{encoded_id}"
            
            response = session.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                
                # 提取详细信息
                node = data.get('node', [{}])[0]
                connectors = node.get('node-connector', [])
                
                switch_detail = {
                    'id': node.get('id', ''),
                    'ip': '',
                    'hardware': node.get('hardware', '未知'),
                    'software': node.get('software', '未知'),
                    'manufacturer': node.get('manufacturer', '未知'),
                    'serial_number': node.get('serial-number', ''),
                    'description': node.get('description', ''),
                    'ports': []
                }
                
                # 处理每个端口
                for connector in connectors:
                    port_info = {
                        'id': connector.get('id', ''),
                        'name': connector.get('name', ''),
                        'state': connector.get('state', {}).get('live', False),
                        'current_speed': connector.get('current-speed', 0),
                        'maximum_speed': connector.get('maximum-speed', 0),
                        'mac_address': connector.get('address', [{}])[0].get('mac', '') if connector.get('address') else '',
                        'ip_address': connector.get('address', [{}])[0].get('ip', '') if connector.get('address') else ''
                    }
                    
                    # 获取端口统计
                    stats = connector.get('opendaylight-port-statistics:flow-capable-node-connector-statistics', {})
                    if stats:
                        port_info.update({
                            'bytes_received': stats.get('bytes', {}).get('received', 0),
                            'bytes_transmitted': stats.get('bytes', {}).get('transmitted', 0),
                            'packets_received': stats.get('packets', {}).get('received', 0),
                            'packets_transmitted': stats.get('packets', {}).get('transmitted', 0)
                        })
                    
                    switch_detail['ports'].append(port_info)
                
                return switch_detail
            else:
                return None
                
        except Exception as e:
            logger.error(f"获取交换机详情失败: {e}")
            return None