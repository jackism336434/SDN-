from database import get_db_connection
from utils.odl_manager import ODLManager

class BandwidthService:
    def __init__(self):
        self.odl_manager = ODLManager()
    
    def set_manual_bandwidth(self, username, port_no, bandwidth_kbps):
        """设置手动带宽"""
        try:
            switches = self.odl_manager.get_switches()
            if not switches:
                return {'success': False, 'error': '未找到交换机'}
            
            switch_id = switches[0]['id']
            
            # 设置带宽
            success, message = self.odl_manager.set_bandwidth_limit(
                switch_id, int(port_no), int(bandwidth_kbps)
            )
            
            if success:
                self._save_policy(username, switch_id, port_no, bandwidth_kbps)
                return {'success': True, 'message': message}
            else:
                return {'success': False, 'error': message}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _save_policy(self, username, switch_id, port_no, bandwidth_kbps):
        """保存策略到数据库"""
        conn = get_db_connection()
        c = conn.cursor()
        try:
            c.execute('DELETE FROM policies WHERE username = ? AND port_no = ?', 
                     (username, port_no))
            c.execute('''
                INSERT INTO policies (username, switch_id, port_no, bandwidth_kbps, direction) 
                VALUES (?, ?, ?, ?, ?)
            ''', (username, switch_id, port_no, bandwidth_kbps, 'ingress'))
            conn.commit()
        finally:
            conn.close()
    
    def get_all_policies(self):
        """获取所有策略"""
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('''
            SELECT username, switch_id, port_no, bandwidth_kbps, direction, created_at 
            FROM policies ORDER BY created_at DESC
        ''')
        policies = []
        for row in c.fetchall():
            policies.append({
                'username': row[0],
                'switch_id': row[1],
                'port_no': row[2],
                'bandwidth_kbps': row[3],
                'direction': row[4],
                'created_at': row[5]
            })
        conn.close()
        return policies