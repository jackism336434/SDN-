import re
from typing import Dict, List, Optional, Union
from datetime import datetime

class ValidationError(Exception):
    """验证错误异常"""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)

def validate_mac_address(mac: str) -> bool:
    """验证MAC地址格式"""
    pattern = r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$'
    return bool(re.match(pattern, mac))

def validate_ip_address(ip: str) -> bool:
    """验证IP地址格式"""
    pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(pattern, ip):
        return False
    
    # 检查每个部分是否在0-255之间
    parts = ip.split('.')
    for part in parts:
        if not 0 <= int(part) <= 255:
            return False
    
    return True

def validate_port(port: Union[str, int]) -> bool:
    """验证端口号（1-65535）"""
    try:
        port_num = int(port)
        return 1 <= port_num <= 65535
    except (ValueError, TypeError):
        return False

def validate_bandwidth(bandwidth: Union[str, int]) -> bool:
    """验证带宽值（kbps）"""
    try:
        bw = int(bandwidth)
        return 0 < bw <= 1000000  # 假设最大1Gbps
    except (ValueError, TypeError):
        return False

def validate_username(username: str) -> List[str]:
    """验证用户名"""
    errors = []
    
    if not username:
        errors.append("用户名不能为空")
    elif len(username) < 3:
        errors.append("用户名至少3个字符")
    elif len(username) > 20:
        errors.append("用户名最多20个字符")
    elif not re.match(r'^[a-zA-Z0-9_]+$', username):
        errors.append("用户名只能包含字母、数字和下划线")
    
    return errors

def validate_password(password: str) -> List[str]:
    """验证密码"""
    errors = []
    
    if not password:
        errors.append("密码不能为空")
    elif len(password) < 6:
        errors.append("密码至少6个字符")
    elif len(password) > 50:
        errors.append("密码最多50个字符")
    
    return errors

def validate_login_data(data: Dict) -> Dict[str, List[str]]:
    """验证登录数据"""
    errors = {}
    
    username_errors = validate_username(data.get('username', ''))
    if username_errors:
        errors['username'] = username_errors
    
    password_errors = validate_password(data.get('password', ''))
    if password_errors:
        errors['password'] = password_errors
    
    return errors

def validate_user_data(data: Dict) -> Dict[str, List[str]]:
    """验证用户数据"""
    errors = {}
    
    username_errors = validate_username(data.get('username', ''))
    if username_errors:
        errors['username'] = username_errors
    
    password_errors = validate_password(data.get('password', ''))
    if password_errors:
        errors['password'] = password_errors
    
    role = data.get('role', '')
    valid_roles = ['guest', 'staff', 'admin', 'video', 'iot']
    if role not in valid_roles:
        errors['role'] = [f"角色必须是以下之一: {', '.join(valid_roles)}"]
    
    bandwidth = data.get('bandwidth_limit', 10000)
    if not validate_bandwidth(bandwidth):
        errors['bandwidth_limit'] = ["带宽值无效"]
    
    mac = data.get('mac_address', '')
    if mac and not validate_mac_address(mac):
        errors['mac_address'] = ["MAC地址格式无效"]
    
    return errors

def validate_bandwidth_data(data: Dict) -> Dict[str, List[str]]:
    """验证带宽设置数据"""
    errors = {}
    
    username = data.get('username', '')
    if not username:
        errors['username'] = ["用户名不能为空"]
    
    port_no = data.get('port_no')
    if not validate_port(port_no):
        errors['port_no'] = ["端口号无效"]
    
    bandwidth = data.get('bandwidth_kbps')
    if not validate_bandwidth(bandwidth):
        errors['bandwidth_kbps'] = ["带宽值无效"]
    
    return errors

def validate_puzzle_answer(data: Dict) -> Dict[str, List[str]]:
    """验证谜题答案数据"""
    errors = {}
    
    username = data.get('username', '')
    if not username:
        errors['username'] = ["用户名不能为空"]
    
    puzzle_id = data.get('puzzle_id')
    if not puzzle_id or not isinstance(puzzle_id, int) or puzzle_id <= 0:
        errors['puzzle_id'] = ["谜题ID无效"]
    
    answer = data.get('answer', '').strip()
    if not answer:
        errors['answer'] = ["答案不能为空"]
    
    return errors

def sanitize_input(text: str, max_length: int = 1000) -> str:
    """清理输入，防止XSS攻击"""
    if not text:
        return ""
    
    # 移除HTML标签
    text = re.sub(r'<[^>]*>', '', text)
    
    # 限制长度
    if len(text) > max_length:
        text = text[:max_length]
    
    return text.strip()

def format_mac_address(mac: str) -> str:
    """格式化MAC地址为统一格式"""
    if not mac:
        return ""
    
    # 移除分隔符，转换为大写
    mac = re.sub(r'[:\-\.]', '', mac).upper()
    
    # 添加冒号分隔符
    if len(mac) == 12:
        return ':'.join([mac[i:i+2] for i in range(0, 12, 2)])
    
    return mac

def parse_ip_range(ip_range: str) -> Optional[tuple]:
    """解析IP地址范围"""
    try:
        if '-' in ip_range:
            start_ip, end_ip = ip_range.split('-', 1)
            if validate_ip_address(start_ip.strip()) and validate_ip_address(end_ip.strip()):
                return (start_ip.strip(), end_ip.strip())
        elif '/' in ip_range:
            # CIDR表示法
            parts = ip_range.split('/')
            if len(parts) == 2 and validate_ip_address(parts[0]):
                return (ip_range,)
    except Exception:
        pass
    
    return None

def is_valid_date(date_string: str, date_format: str = "%Y-%m-%d") -> bool:
    """验证日期字符串格式"""
    try:
        datetime.strptime(date_string, date_format)
        return True
    except ValueError:
        return False

def validate_time_range(start_time: str, end_time: str) -> List[str]:
    """验证时间范围"""
    errors = []
    
    time_pattern = r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$'
    
    if not re.match(time_pattern, start_time):
        errors.append("起始时间格式无效，应为HH:MM")
    
    if not re.match(time_pattern, end_time):
        errors.append("结束时间格式无效，应为HH:MM")
    
    if not errors:
        # 转换为分钟进行比较
        start_hour, start_min = map(int, start_time.split(':'))
        end_hour, end_min = map(int, end_time.split(':'))
        
        start_total = start_hour * 60 + start_min
        end_total = end_hour * 60 + end_min
        
        if start_total >= end_total:
            errors.append("起始时间必须早于结束时间")
    
    return errors