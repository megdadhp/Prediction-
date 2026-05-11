"""
Mininet Network Simulation
محاكاة شبكة Mininet لاختبار النظام

Usage:
    sudo python mininet_simulation.py --topology tree --switches 7 --hosts 8
"""
import argparse
import time
import random
import threading
from mininet.net import Mininet
from mininet.node import Controller, RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink
from mininet.topo import Topo


class TreeTopology(Topo):
    """
    طوبولوجيا شجرة (Tree) - 3 مستويات
    Core -> Aggregation -> Edge -> Hosts
    """
    
    def __init__(self, core_switches=1, agg_switches=2, edge_switches=4, hosts_per_edge=2):
        super(TreeTopology, self).__init__()
        
        self.core_switches = core_switches
        self.agg_switches = agg_switches
        self.edge_switches = edge_switches
        self.hosts_per_edge = hosts_per_edge
        
        # إنشاء المحولات
        self.core = []
        self.aggregation = []
        self.edge = []
        self.hosts = []
        
        # Core Switches
        for i in range(core_switches):
            switch = self.addSwitch(
                f'core{i+1}',
                dpid=f'{i+1:016x}',
                cls=OVSKernelSwitch,
                protocols='OpenFlow13'
            )
            self.core.append(switch)
        
        # Aggregation Switches
        for i in range(agg_switches):
            switch = self.addSwitch(
                f'agg{i+1}',
                dpid=f'{i+10:016x}',
                cls=OVSKernelSwitch,
                protocols='OpenFlow13'
            )
            self.aggregation.append(switch)
            
            # ربط مع Core
            for core in self.core:
                self.addLink(
                    core, switch,
                    bw=1000,  # 1 Gbps
                    delay='0.5ms',
                    use_htb=True
                )
        
        # Edge Switches
        for i in range(edge_switches):
            switch = self.addSwitch(
                f'edge{i+1}',
                dpid=f'{i+20:016x}',
                cls=OVSKernelSwitch,
                protocols='OpenFlow13'
            )
            self.edge.append(switch)
            
            # ربط مع Aggregation
            agg_idx = i % len(self.aggregation)
            self.addLink(
                self.aggregation[agg_idx], switch,
                bw=1000,
                delay='1ms',
                use_htb=True
            )
            
            # إضافة Hosts
            for j in range(hosts_per_edge):
                host = self.addHost(
                    f'h{i*hosts_per_edge+j+1}',
                    ip=f'10.0.{i+1}.{j+1}/24'
                )
                self.hosts.append(host)
                
                # ربط Host مع Edge Switch
                self.addLink(
                    switch, host,
                    bw=100,  # 100 Mbps
                    delay='1ms',
                    use_htb=True
                )


class LinearTopology(Topo):
    """طوبولوجيا خطية"""
    
    def __init__(self, n_switches=4, n_hosts=4):
        super(LinearTopology, self).__init__()
        
        switches = []
        for i in range(n_switches):
            switch = self.addSwitch(
                f's{i+1}',
                dpid=f'{i+1:016x}',
                cls=OVSKernelSwitch,
                protocols='OpenFlow13'
            )
            switches.append(switch)
            
            if i > 0:
                self.addLink(switches[i-1], switch, bw=1000, delay='1ms')
        
        # إضافة hosts
        for i in range(n_hosts):
            host = self.addHost(f'h{i+1}', ip=f'10.0.0.{i+1}/24')
            self.addLink(switches[i % n_switches], host, bw=100, delay='1ms')


class MeshTopology(Topo):
    """طوبولوجيا شبكية"""
    
    def __init__(self, n_switches=4):
        super(MeshTopology, self).__init__()
        
        switches = []
        for i in range(n_switches):
            switch = self.addSwitch(
                f's{i+1}',
                dpid=f'{i+1:016x}',
                cls=OVSKernelSwitch,
                protocols='OpenFlow13'
            )
            switches.append(switch)
        
        # ربط كل switch مع الآخرين
        for i in range(n_switches):
            for j in range(i+1, n_switches):
                self.addLink(switches[i], switches[j], bw=1000, delay='1ms')
            
            # إضافة host
            host = self.addHost(f'h{i+1}', ip=f'10.0.0.{i+1}/24')
            self.addLink(switches[i], host, bw=100, delay='1ms')


def generate_traffic(net, duration=60, intensity='medium'):
    """
    توليد حركة مرور في الشبكة
    
    Args:
        net: كائن Mininet
        duration: مدة التوليد بالثواني
        intensity: شدة الحركة (low, medium, high)
    """
    info(f"*** بدء توليد حركة المرور ({intensity}) لمدة {duration} ثانية\n")
    
    hosts = net.hosts
    start_time = time.time()
    
    intensity_map = {
        'low': {'bandwidth': '1M', 'interval': 2.0},
        'medium': {'bandwidth': '5M', 'interval': 1.0},
        'high': {'bandwidth': '10M', 'interval': 0.5}
    }
    
    params = intensity_map.get(intensity, intensity_map['medium'])
    
    def traffic_flow():
        while time.time() - start_time < duration:
            # اختيار مصدر ووجهة عشوائيين
            src = random.choice(hosts)
            dst = random.choice([h for h in hosts if h != src])
            
            # توليد حركة مرور
            src.cmd(f'ping -c 3 -i 0.2 {dst.IP()} > /dev/null 2>&1 &')
            
            # iperf للحركة المستمرة
            if random.random() > 0.7:
                dst.cmd('iperf -s -D > /dev/null 2>&1')
                time.sleep(0.5)
                src.cmd(f'iperf -c {dst.IP()} -b {params["bandwidth"]} -t 5 > /dev/null 2>&1 &')
            
            time.sleep(params['interval'])
    
    # تشغيل في خيط منفصل
    traffic_thread = threading.Thread(target=traffic_flow)
    traffic_thread.daemon = True
    traffic_thread.start()
    
    return traffic_thread


def simulate_congestion(net, target_switch=None, duration=30):
    """
    محاكاة ازدحام في الشبكة
    
    Args:
        net: كائن Mininet
        target_switch: المحول المستهدف
        duration: مدة الازدحام
    """
    info(f"*** محاكاة ازدحام لمدة {duration} ثواني\n")
    
    hosts = net.hosts
    
    # توليد حركة مرور مكثفة
    for i in range(min(4, len(hosts))):
        src = hosts[i]
        for j in range(min(4, len(hosts))):
            if i != j:
                dst = hosts[j]
                src.cmd(f'iperf -c {dst.IP()} -b 50M -t {duration} -u > /dev/null 2>&1 &')
    
    info(f"*** الازدحام نشط... انتظر {duration} ثواني\n")
    time.sleep(duration)
    info("*** انتهى الازدحام\n")


def run_simulation(args):
    """تشغيل المحاكاة"""
    setLogLevel('info')
    
    info("*** إنشاء الطوبولوجيا\n")
    
    # اختيار الطوبولوجيا
    if args.topology == 'tree':
        topo = TreeTopology(
            core_switches=1,
            agg_switches=2,
            edge_switches=args.switches - 3,
            hosts_per_edge=2
        )
    elif args.topology == 'linear':
        topo = LinearTopology(n_switches=args.switches, n_hosts=args.hosts)
    elif args.topology == 'mesh':
        topo = MeshTopology(n_switches=args.switches)
    else:
        topo = TreeTopology()
    
    info("*** إنشاء الشبكة\n")
    
    # إنشاء الشبكة مع متحكم خارجي (ONOS)
    if args.remote_controller:
        net = Mininet(
            topo=topo,
            controller=lambda name: RemoteController(
                name,
                ip=args.controller_ip,
                port=args.controller_port
            ),
            link=TCLink,
            switch=OVSKernelSwitch
        )
    else:
        net = Mininet(
            topo=topo,
            controller=Controller,
            link=TCLink,
            switch=OVSKernelSwitch
        )
    
    info("*** تشغيل الشبكة\n")
    net.start()
    
    # الانتظار حتى يتصل ONOS
    info("*** انتظار اتصال المتحكم...\n")
    time.sleep(5)
    
    # اختبار الاتصال
    info("*** اختبار الاتصال بين المضيفين\n")
    net.pingAll()
    
    # توليد حركة مرور
    if args.generate_traffic:
        traffic_thread = generate_traffic(net, args.duration, args.intensity)
        
        # محاكاة ازدحام إذا طلب
        if args.simulate_congestion:
            time.sleep(10)
            simulate_congestion(net, duration=30)
    
    # تشغيل CLI إذا طلب
    if args.cli:
        info("*** تشغيل واجهة سطر الأوامر\n")
        CLI(net)
    else:
        info(f"*** انتظار {args.duration} ثواني...\n")
        time.sleep(args.duration)
    
    info("*** إيقاف الشبكة\n")
    net.stop()


def main():
    parser = argparse.ArgumentParser(description='Mininet Network Simulation')
    
    parser.add_argument(
        '--topology', '-t',
        choices=['tree', 'linear', 'mesh'],
        default='tree',
        help='نوع الطوبولوجيا'
    )
    
    parser.add_argument(
        '--switches', '-s',
        type=int,
        default=7,
        help='عدد المحولات'
    )
    
    parser.add_argument(
        '--hosts', '-H',
        type=int,
        default=8,
        help='عدد المضيفين'
    )
    
    parser.add_argument(
        '--duration', '-d',
        type=int,
        default=300,
        help='مدة المحاكاة بالثواني'
    )
    
    parser.add_argument(
        '--remote-controller',
        action='store_true',
        help='استخدام متحكم خارجي'
    )
    
    parser.add_argument(
        '--controller-ip',
        default='127.0.0.1',
        help='عنوان IP للمتحكم'
    )
    
    parser.add_argument(
        '--controller-port',
        type=int,
        default=6653,
        help='منفذ المتحكم'
    )
    
    parser.add_argument(
        '--generate-traffic',
        action='store_true',
        default=True,
        help='توليد حركة مرور'
    )
    
    parser.add_argument(
        '--intensity',
        choices=['low', 'medium', 'high'],
        default='medium',
        help='شدة حركة المرور'
    )
    
    parser.add_argument(
        '--simulate-congestion',
        action='store_true',
        help='محاكاة ازدحام'
    )
    
    parser.add_argument(
        '--cli',
        action='store_true',
        help='تشغيل واجهة سطر الأوامر'
    )
    
    args = parser.parse_args()
    
    run_simulation(args)


if __name__ == '__main__':
    main()
