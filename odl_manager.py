import requests
import json
from requests.auth import HTTPBasicAuth

class ODLBandwidthManager:
    def __init__(self, odl_ip='127.0.0.1', odl_port=8181, username='admin', password='admin'):
        self.base_url = f'http://{odl_ip}:{odl_port}/restconf'
        self.auth = HTTPBasicAuth(username, password)
        self.headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        self.connected = False
        self.connect()
    
    def connect(self):
        """测试ODL连接"""
        try:
            url = f'{self.base_url}/modules'
            response = requests.get(url, auth=self.auth, headers=self.headers, timeout=5)
            if response.status_code == 200:
                self.connected = True
                print("✓ ODL控制器连接成功")
                return True
        except Exception as e:
            print(f"✗ ODL控制器连接失败: {e}")
        return False
    
    def get_switches(self):
        """获取所有交换机"""
        if not self.connected:
            return []
            
        try:
            url = f'{self.base_url}/operational/opendaylight-inventory:nodes'
            response = requests.get(url, auth=self.auth, headers=self.headers, timeout=5)
            if response.status_code == 200:
                nodes = response.json().get('nodes', {}).get('node', [])
                switches = []
                for node in nodes:
                    if node['id'].startswith('openflow:'):
                        switch_info = {
                            'id': node['id'],
                            'ip': node.get('flow-node-inventory:ip-address', 'N/A')
                        }
                        switches.append(switch_info)
                return switches
        except Exception as e:
            print(f"获取交换机失败: {e}")
        return []
    
    def set_bandwidth_limit(self, switch_id, port_no, bandwidth_kbps, direction='ingress'):
        """
        设置端口带宽限制
        """
        if not self.connected:
            return False, "ODL控制器未连接"
            
        try:
            # 创建唯一的Meter ID
            meter_id = abs(hash(f"{switch_id}:{port_no}:{bandwidth_kbps}")) % 1000 + 1
            
            print(f"正在设置带宽限制: 交换机 {switch_id}, 端口 {port_no}, 带宽 {bandwidth_kbps}kbps")
            
            # 1. 创建Meter
            meter_config = {
                "flow-node-inventory:meter": {
                    "meter-id": meter_id,
                    "flags": "meter-kbps",
                    "meter-name": f"BW_LIMIT_{port_no}_{bandwidth_kbps}kbps",
                    "meter-band-headers": {
                        "meter-band-header": [{
                            "band-id": 0,
                            "meter-band-types": {"flags": "ofpmbt-drop"},
                            "drop-rate": bandwidth_kbps,
                            "drop-burst-size": 1000
                        }]
                    }
                }
            }
            
            meter_url = f'{self.base_url}/config/opendaylight-inventory:nodes/node/{switch_id}/meter/{meter_id}'
            response = requests.put(meter_url, auth=self.auth, headers=self.headers, 
                                   data=json.dumps(meter_config), timeout=5)
            
            if response.status_code not in [200, 201, 204]:
                return False, f"Meter创建失败: {response.status_code}"
            
            # 2. 创建流表项
            flow_id = f"bw_limit_{port_no}_{meter_id}"
            
            flow_config = {
                "flow": [{
                    "id": flow_id,
                    "table_id": 0,
                    "priority": 1000,
                    "hard-timeout": 0,
                    "match": {
                        "in-port": str(port_no)
                    },
                    "instructions": {
                        "instruction": [
                            {
                                "order": 0,
                                "meter": {
                                    "meter-id": meter_id
                                }
                            },
                            {
                                "order": 1,
                                "apply-actions": {
                                    "action": [{
                                        "order": 0,
                                        "output-action": {
                                            "output-node-connector": "NORMAL"
                                        }
                                    }]
                                }
                            }
                        ]
                    }
                }]
            }
            
            flow_url = f'{self.base_url}/config/opendaylight-inventory:nodes/node/{switch_id}/table/0/flow/{flow_id}'
            response = requests.put(flow_url, auth=self.auth, headers=self.headers, 
                                  data=json.dumps(flow_config), timeout=5)
            
            if response.status_code not in [200, 201, 204]:
                requests.delete(meter_url, auth=self.auth, timeout=5)
                return False, f"流表创建失败: {response.status_code}"
            
            return True, f"带宽限制设置成功: {bandwidth_kbps}kbps (端口{port_no})"
                
        except Exception as e:
            return False, f"设置带宽限制时出错: {str(e)}"
    
    def clear_bandwidth_limit(self, switch_id, port_no):
        """
        清除带宽限制
        """
        if not self.connected:
            return False, "ODL控制器未连接"
            
        try:
            success = True
            messages = []
            
            # 删除相关的流表项
            flow_url = f'{self.base_url}/config/opendaylight-inventory:nodes/node/{switch_id}/table/0'
            try:
                response = requests.get(flow_url, auth=self.auth, headers=self.headers, timeout=5)
                if response.status_code == 200:
                    flows = response.json().get('flow-node-inventory:flow', [])
                    for flow in flows:
                        flow_id = flow.get('id', '')
                        if f"bw_limit_{port_no}" in flow_id:
                            delete_url = f'{flow_url}/flow/{flow_id}'
                            delete_response = requests.delete(delete_url, auth=self.auth, timeout=5)
                            if delete_response.status_code in [200, 204]:
                                messages.append(f"✓ 删除流表 {flow_id}")
                            else:
                                success = False
                                messages.append(f"✗ 删除流表 {flow_id} 失败")
            except Exception as e:
                success = False
                messages.append(f"获取流表失败: {e}")
            
            # 删除相关的Meter
            meter_url = f'{self.base_url}/config/opendaylight-inventory:nodes/node/{switch_id}/meter/'
            try:
                response = requests.get(meter_url, auth=self.auth, headers=self.headers, timeout=5)
                if response.status_code == 200:
                    meters = response.json().get('flow-node-inventory:meter', [])
                    for meter in meters:
                        meter_name = meter.get('meter-name', '')
                        if f"BW_LIMIT_{port_no}" in meter_name:
                            meter_id = meter.get('meter-id')
                            delete_meter_url = f'{meter_url}{meter_id}'
                            delete_response = requests.delete(delete_meter_url, auth=self.auth, timeout=5)
                            if delete_response.status_code in [200, 204]:
                                messages.append(f"✓ 删除Meter {meter_id}")
                            else:
                                success = False
                                messages.append(f"✗ 删除Meter {meter_id} 失败")
            except Exception as e:
                success = False
                messages.append(f"获取Meter失败: {e}")
            
            if success:
                return True, f"已清除端口 {port_no} 的带宽限制"
            else:
                return False, f"清除带宽限制时部分失败"
                
        except Exception as e:
            return False, f"清除带宽限制时出错: {str(e)}"
    
    def install_default_flows(self, switch_id):
        """安装默认转发规则"""
        if not self.connected:
            return False, "ODL控制器未连接"
        
        try:
            flow_id = "default_forward"
            flow_config = {
                "flow": [{
                    "id": flow_id,
                    "table_id": 0,
                    "priority": 1,
                    "match": {},
                    "instructions": {
                        "instruction": [{
                            "order": 0,
                            "apply-actions": {
                                "action": [{
                                    "order": 0,
                                    "output-action": {
                                        "output-node-connector": "NORMAL"
                                    }
                                }]
                            }
                        }]
                    }
                }]
            }
            
            flow_url = f'{self.base_url}/config/opendaylight-inventory:nodes/node/{switch_id}/table/0/flow/{flow_id}'
            response = requests.put(flow_url, auth=self.auth, headers=self.headers, 
                                  data=json.dumps(flow_config), timeout=5)
            
            if response.status_code in [200, 201, 204]:
                return True, "默认转发规则安装成功"
            else:
                return False, f"默认转发规则安装失败: {response.status_code}"
        except Exception as e:
            return False, f"安装默认转发规则时出错: {str(e)}"