from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

class UserRole(Enum):
    """用户角色枚举"""
    GUEST = "guest"
    STAFF = "staff"
    ADMIN = "admin"
    VIDEO = "video"
    IOT = "iot"

class PolicyDirection(Enum):
    """策略方向枚举"""
    INGRESS = "ingress"    # 入口流量
    EGRESS = "egress"      # 出口流量
    BOTH = "both"          # 双向流量

@dataclass
class User:
    """用户模型"""
    id: int
    username: str
    password_hash: str
    role: str
    bandwidth_limit: int
    mac_address: Optional[str]
    created_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（不包含敏感信息）"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'bandwidth_limit': self.bandwidth_limit,
            'mac_address': self.mac_address,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """从字典创建用户实例"""
        return cls(
            id=data.get('id', 0),
            username=data.get('username', ''),
            password_hash=data.get('password_hash', ''),
            role=data.get('role', UserRole.GUEST.value),
            bandwidth_limit=data.get('bandwidth_limit', 10000),
            mac_address=data.get('mac_address'),
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None
        )

@dataclass
class BandwidthPolicy:
    """带宽策略模型"""
    id: int
    username: str
    switch_id: str
    port_no: int
    bandwidth_kbps: int
    direction: str
    created_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'switch_id': self.switch_id,
            'port_no': self.port_no,
            'bandwidth_kbps': self.bandwidth_kbps,
            'direction': self.direction,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BandwidthPolicy':
        """从字典创建策略实例"""
        return cls(
            id=data.get('id', 0),
            username=data.get('username', ''),
            switch_id=data.get('switch_id', ''),
            port_no=data.get('port_no', 1),
            bandwidth_kbps=data.get('bandwidth_kbps', 10000),
            direction=data.get('direction', PolicyDirection.INGRESS.value),
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None
        )

@dataclass
class Puzzle:
    """谜题模型"""
    id: int
    question: str
    answer: str
    bandwidth_reward: int
    is_active: bool
    difficulty: str
    category: str
    created_at: datetime
    
    def to_dict(self, include_answer: bool = False) -> Dict[str, Any]:
        """转换为字典"""
        data = {
            'id': self.id,
            'question': self.question,
            'bandwidth_reward': self.bandwidth_reward,
            'is_active': self.is_active,
            'difficulty': self.difficulty,
            'category': self.category,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_answer:
            data['answer'] = self.answer
        
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Puzzle':
        """从字典创建谜题实例"""
        return cls(
            id=data.get('id', 0),
            question=data.get('question', ''),
            answer=data.get('answer', ''),
            bandwidth_reward=data.get('bandwidth_reward', 1000),
            is_active=data.get('is_active', True),
            difficulty=data.get('difficulty', 'easy'),
            category=data.get('category', 'network'),
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None
        )

@dataclass
class PuzzleAttempt:
    """谜题尝试记录模型"""
    id: int
    username: str
    puzzle_id: int
    user_answer: str
    is_correct: bool
    awarded_bandwidth: int
    attempted_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'puzzle_id': self.puzzle_id,
            'user_answer': self.user_answer,
            'is_correct': self.is_correct,
            'awarded_bandwidth': self.awarded_bandwidth,
            'attempted_at': self.attempted_at.isoformat() if self.attempted_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PuzzleAttempt':
        """从字典创建尝试记录实例"""
        return cls(
            id=data.get('id', 0),
            username=data.get('username', ''),
            puzzle_id=data.get('puzzle_id', 0),
            user_answer=data.get('user_answer', ''),
            is_correct=data.get('is_correct', False),
            awarded_bandwidth=data.get('awarded_bandwidth', 0),
            attempted_at=datetime.fromisoformat(data['attempted_at']) if 'attempted_at' in data else None
        )

@dataclass
class SwitchInfo:
    """交换机信息模型"""
    id: str
    ip: str
    hardware: Optional[str]
    software: Optional[str]
    manufacturer: Optional[str]
    last_seen: Optional[datetime]
    ports: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'ip': self.ip,
            'hardware': self.hardware,
            'software': self.software,
            'manufacturer': self.manufacturer,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
            'ports': self.ports
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SwitchInfo':
        """从字典创建交换机实例"""
        return cls(
            id=data.get('id', ''),
            ip=data.get('ip', ''),
            hardware=data.get('hardware'),
            software=data.get('software'),
            manufacturer=data.get('manufacturer'),
            last_seen=datetime.fromisoformat(data['last_seen']) if 'last_seen' in data else None,
            ports=data.get('ports', [])
        )

@dataclass
class FlowTableEntry:
    """流表项模型"""
    id: str
    table_id: int
    priority: int
    match: Dict[str, Any]
    actions: List[Dict[str, Any]]
    instructions: List[Dict[str, Any]]
    cookie: int
    byte_count: int
    packet_count: int
    duration_sec: int
    timeout: int
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'table_id': self.table_id,
            'priority': self.priority,
            'match': self.match,
            'actions': self.actions,
            'instructions': self.instructions,
            'cookie': self.cookie,
            'byte_count': self.byte_count,
            'packet_count': self.packet_count,
            'duration_sec': self.duration_sec,
            'timeout': self.timeout
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowTableEntry':
        """从字典创建流表项实例"""
        return cls(
            id=data.get('id', ''),
            table_id=data.get('table_id', 0),
            priority=data.get('priority', 0),
            match=data.get('match', {}),
            actions=data.get('actions', []),
            instructions=data.get('instructions', []),
            cookie=data.get('cookie', 0),
            byte_count=data.get('byte_count', 0),
            packet_count=data.get('packet_count', 0),
            duration_sec=data.get('duration_sec', 0),
            timeout=data.get('timeout', 0)
        )

@dataclass
class SystemStats:
    """系统统计信息模型"""
    total_users: int
    active_users: int
    total_policies: int
    total_puzzles: int
    total_attempts: int
    total_bandwidth: int
    avg_bandwidth: float
    odl_status: str
    switch_count: int
    last_updated: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'total_users': self.total_users,
            'active_users': self.active_users,
            'total_policies': self.total_policies,
            'total_puzzles': self.total_puzzles,
            'total_attempts': self.total_attempts,
            'total_bandwidth': self.total_bandwidth,
            'avg_bandwidth': round(self.avg_bandwidth, 2),
            'odl_status': self.odl_status,
            'switch_count': self.switch_count,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }

@dataclass
class NetworkTopology:
    """网络拓扑模型"""
    nodes: List[Dict[str, Any]]  # 节点（交换机、主机等）
    links: List[Dict[str, Any]]  # 连接
    clusters: List[Dict[str, Any]]  # 集群
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'nodes': self.nodes,
            'links': self.links,
            'clusters': self.clusters
        }