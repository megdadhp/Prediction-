"""
ONOS Controller Client
عميل للتواصل مع متحكم ONOS
"""
import requests
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PortStats:
    """إحصائيات المنفذ"""
    port_id: str
    bytes_received: int
    bytes_sent: int
    packets_received: int
    packets_sent: int
    duration_sec: int
    
    @property
    def total_bytes(self) -> int:
        return self.bytes_received + self.bytes_sent
    
    @property
    def total_packets(self) -> int:
        return self.packets_received + self.packets_sent
    
    @property
    def bytes_per_second(self) -> float:
        if self.duration_sec == 0:
            return 0
        return self.total_bytes / self.duration_sec


@dataclass
class FlowStats:
    """إحصائيات التدفق"""
    flow_id: str
    packets: int
    bytes: int
    duration_sec: int
    priority: int
    
    @property
    def bytes_per_second(self) -> float:
        if self.duration_sec == 0:
            return 0
        return self.bytes / self.duration_sec


class ONOSClient:
    """
    عميل ONOS للتفاعل مع المتحكم
    """
    
    def __init__(
        self,
        host: str = 'localhost',
        port: int = 8181,
        username: str = 'onos',
        password: str = 'rocks'
    ):
        self.base_url = f"http://{host}:{port}/onos/v1"
        self.auth = (username, password)
        self.headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        self.session = requests.Session()
        self.session.auth = self.auth
        
        # تخزين الإحصائيات السابقة لحساب المعدلات
        self.previous_stats = {}
        
    def test_connection(self) -> bool:
        """اختبار الاتصال بـ ONOS"""
        try:
            response = self.session.get(
                f"{self.base_url}/devices",
                headers=self.headers,
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"فشل الاتصال بـ ONOS: {e}")
            return False
    
    def get_devices(self) -> List[Dict]:
        """الحصول على قائمة الأجهزة (المحولات)"""
        try:
            response = self.session.get(
                f"{self.base_url}/devices",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('devices', [])
        except Exception as e:
            logger.error(f"خطأ في الحصول على الأجهزة: {e}")
            return []
    
    def get_device_info(self, device_id: str) -> Optional[Dict]:
        """الحصول على معلومات جهاز محدد"""
        try:
            response = self.session.get(
                f"{self.base_url}/devices/{device_id}",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"خطأ في الحصول على معلومات الجهاز {device_id}: {e}")
            return None
    
    def get_ports(self, device_id: str) -> List[Dict]:
        """الحصول على منافذ جهاز محدد"""
        try:
            response = self.session.get(
                f"{self.base_url}/devices/{device_id}/ports",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('ports', [])
        except Exception as e:
            logger.error(f"خطأ في الحصول على منافذ الجهاز {device_id}: {e}")
            return []
    
    def get_port_stats(self, device_id: str) -> List[PortStats]:
        """الحصول على إحصائيات منافذ الجهاز"""
        try:
            response = self.session.get(
                f"{self.base_url}/statistics/ports/{device_id}",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            
            stats_data = response.json()
            port_stats = []
            
            for port in stats_data.get('ports', []):
                stats = PortStats(
                    port_id=str(port.get('port', 'unknown')),
                    bytes_received=port.get('bytesReceived', 0),
                    bytes_sent=port.get('bytesSent', 0),
                    packets_received=port.get('packetsReceived', 0),
                    packets_sent=port.get('packetsSent', 0),
                    duration_sec=port.get('durationSec', 1)
                )
                port_stats.append(stats)
                
            return port_stats
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على إحصائيات المنافذ: {e}")
            return []
    
    def get_flows(self, device_id: Optional[str] = None) -> List[Dict]:
        """الحصول على التدفقات"""
        try:
            url = f"{self.base_url}/flows"
            if device_id:
                url = f"{self.base_url}/flows/{device_id}"
                
            response = self.session.get(
                url,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('flows', [])
        except Exception as e:
            logger.error(f"خطأ في الحصول على التدفقات: {e}")
            return []
    
    def get_flow_stats(self, device_id: str) -> List[FlowStats]:
        """الحصول على إحصائيات التدفقات"""
        try:
            response = self.session.get(
                f"{self.base_url}/statistics/flows/{device_id}",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            
            stats_data = response.json()
            flow_stats = []
            
            for flow in stats_data.get('flows', []):
                stats = FlowStats(
                    flow_id=flow.get('id', 'unknown'),
                    packets=flow.get('packets', 0),
                    bytes=flow.get('bytes', 0),
                    duration_sec=flow.get('durationSec', 1),
                    priority=flow.get('priority', 0)
                )
                flow_stats.append(stats)
                
            return flow_stats
            
        except Exception as e:
            logger.error(f"خطأ في الحصول على إحصائيات التدفقات: {e}")
            return []
    
    def get_all_statistics(self) -> Dict[str, Any]:
        """الحصول على جميع الإحصائيات"""
        stats = {
            'timestamp': time.time(),
            'devices': [],
            'ports': {},
            'flows': {}
        }
        
        devices = self.get_devices()
        
        for device in devices:
            device_id = device.get('id')
            stats['devices'].append(device)
            
            # إحصائيات المنافذ
            port_stats = self.get_port_stats(device_id)
            stats['ports'][device_id] = [
                {
                    'port_id': p.port_id,
                    'bytes_received': p.bytes_received,
                    'bytes_sent': p.bytes_sent,
                    'packets_received': p.packets_received,
                    'packets_sent': p.packets_sent,
                    'bytes_per_second': p.bytes_per_second,
                    'total_bytes': p.total_bytes,
                    'total_packets': p.total_packets
                }
                for p in port_stats
            ]
            
            # إحصائيات التدفقات
            flow_stats = self.get_flow_stats(device_id)
            stats['flows'][device_id] = [
                {
                    'flow_id': f.flow_id,
                    'packets': f.packets,
                    'bytes': f.bytes,
                    'bytes_per_second': f.bytes_per_second
                }
                for f in flow_stats
            ]
            
        return stats
    
    def add_flow_rule(
        self,
        device_id: str,
        priority: int = 40000,
        timeout: int = 0,
        src_ip: Optional[str] = None,
        dst_ip: Optional[str] = None,
        src_port: Optional[int] = None,
        dst_port: Optional[int] = None,
        protocol: Optional[str] = None,
        output_port: Optional[str] = None,
        action: str = 'OUTPUT'
    ) -> bool:
        """
        إضافة قاعدة تدفق جديدة
        
        Args:
            device_id: معرف الجهاز
            priority: الأولوية
            timeout: مهمة القاعدة (0 = دائمة)
            src_ip: عنوان IP المصدر
            dst_ip: عنوان IP الوجهة
            src_port: المنفذ المصدر
            dst_port: منفذ الوجهة
            protocol: البروتوكول (TCP/UDP)
            output_port: منفذ الخرج
            action: الإجراء
            
        Returns:
            True إذا نجحت العملية
        """
        try:
            flow_rule = {
                "priority": priority,
                "timeout": timeout,
                "isPermanent": timeout == 0,
                "deviceId": device_id,
                "treatment": {
                    "instructions": [
                        {
                            "type": action,
                            "port": output_port or "CONTROLLER"
                        }
                    ]
                },
                "selector": {
                    "criteria": []
                }
            }
            
            # إضافة المعايير
            if src_ip:
                flow_rule["selector"]["criteria"].append({
                    "type": "IPV4_SRC",
                    "ip": src_ip
                })
                
            if dst_ip:
                flow_rule["selector"]["criteria"].append({
                    "type": "IPV4_DST",
                    "ip": dst_ip
                })
                
            if protocol:
                flow_rule["selector"]["criteria"].append({
                    "type": "IP_PROTO",
                    "protocol": protocol.upper()
                })
                
            if src_port:
                flow_rule["selector"]["criteria"].append({
                    "type": "TCP_SRC" if protocol == "TCP" else "UDP_SRC",
                    "tcpPort": src_port
                })
                
            if dst_port:
                flow_rule["selector"]["criteria"].append({
                    "type": "TCP_DST" if protocol == "TCP" else "UDP_DST",
                    "tcpPort": dst_port
                })
                
            response = self.session.post(
                f"{self.base_url}/flows/{device_id}",
                headers=self.headers,
                json=flow_rule,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"تمت إضافة قاعدة التدفق بنجاح للجهاز {device_id}")
                return True
            else:
                logger.error(f"فشل إضافة قاعدة التدفق: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"خطأ في إضافة قاعدة التدفق: {e}")
            return False
    
    def delete_flow(self, device_id: str, flow_id: str) -> bool:
        """حذف قاعدة تدفق"""
        try:
            response = self.session.delete(
                f"{self.base_url}/flows/{device_id}/{flow_id}",
                headers=self.headers,
                timeout=10
            )
            return response.status_code in [200, 204]
        except Exception as e:
            logger.error(f"خطأ في حذف التدفق: {e}")
            return False
    
    def get_topology(self) -> Dict:
        """الحصول على طوبولوجيا الشبكة"""
        try:
            response = self.session.get(
                f"{self.base_url}/topology",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"خطأ في الحصول على الطوبولوجيا: {e}")
            return {}
    
    def get_hosts(self) -> List[Dict]:
        """الحصول على المضيفين"""
        try:
            response = self.session.get(
                f"{self.base_url}/hosts",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('hosts', [])
        except Exception as e:
            logger.error(f"خطأ في الحصول على المضيفين: {e}")
            return []
    
    def get_links(self) -> List[Dict]:
        """الحصول على الروابط بين الأجهزة"""
        try:
            response = self.session.get(
                f"{self.base_url}/links",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json().get('links', [])
        except Exception as e:
            logger.error(f"خطأ في الحصول على الروابط: {e}")
            return []
    
    def calculate_alternative_path(
        self,
        src_device: str,
        dst_device: str,
        congested_link: str
    ) -> Optional[List[str]]:
        """
        حساب مسار بديل لتجنب الازدحام
        
        Args:
            src_device: الجهاز المصدر
            dst_device: الجهاز الوجهة
            congested_link: الرابط المزدحم
            
        Returns:
            قائمة بالأجهزة في المسار البديل
        """
        # الحصول على الطوبولوجيا
        topology = self.get_topology()
        links = self.get_links()
        
        # بناء رسم بياني للشبكة
        graph = {}
        for link in links:
            src = link.get('src', {}).get('device')
            dst = link.get('dst', {}).get('device')
            link_id = f"{src}-{dst}"
            
            if src not in graph:
                graph[src] = {}
            if dst not in graph:
                graph[dst] = {}
                
            # تعيين وزن عالٍ للرابط المزدحم
            weight = 1000 if link_id == congested_link else 1
            graph[src][dst] = weight
            graph[dst][src] = weight
            
        # خوارزمية Dijkstra
        return self._dijkstra(graph, src_device, dst_device)
    
    def _dijkstra(self, graph: Dict, start: str, end: str) -> Optional[List[str]]:
        """تنفيذ خوارزمية Dijkstra"""
        import heapq
        
        queue = [(0, start, [])]
        seen = set()
        
        while queue:
            (cost, node, path) = heapq.heappop(queue)
            
            if node in seen:
                continue
                
            path = path + [node]
            seen.add(node)
            
            if node == end:
                return path
                
            for neighbor, weight in graph.get(node, {}).items():
                if neighbor not in seen:
                    heapq.heappush(queue, (cost + weight, neighbor, path))
                    
        return None
