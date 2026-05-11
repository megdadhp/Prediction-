from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
import time

class TrafficTopo(Topo):
    def build(self):
        # إضافة مفتاحين
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')

        # إضافة 4 أجهزة مضيفة
        h1 = self.addHost('h1', ip='10.0.0.1')
        h2 = self.addHost('h2', ip='10.0.0.2')
        h3 = self.addHost('h3', ip='10.0.0.3')
        h4 = self.addHost('h4', ip='10.0.0.4')

        # ربط الأجهزة بالمفاتيح
        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(h3, s2)
        self.addLink(h4, s2)
        
        # ربط المفاتيح ببعضها
        self.addLink(s1, s2)

def run():
    topo = TrafficTopo()
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip='127.0.0.1'),
        switch=OVSSwitch,
        autoSetMacs=True
    )
    
    net.start()
    print("\n*** تم تشغيل الشبكة. تفعيل حركة المرور التلقائية...")
    
    # 1. اختبار اتصال أولي لتعريف ONOS بالأجهزة
    net.pingAll()
    
    # 2. بدء توليد حركة مرور (Traffic) في الخلفية
    h1, h2, h3, h4 = net.get('h1', 'h2', 'h3', 'h4')
    
    print("*** h1 سيعمل كخادم (Server)...")
    h1.cmd('iperf -s &') 
    
    print("*** h2 بدأ بإرسال بيانات مكثفة إلى h1 (مدة 600 ثانية)...")
    h2.cmd('iperf -c 10.0.0.1 -t 600 -i 1 > traffic_log.txt &')
    
    print("*** h3 بدأ بعمل Ping مستمر إلى h4 لمحاكاة حركة مرور خفيفة...")
    h3.cmd('ping 10.0.0.4 > /dev/null &')

    print("\n*** البيانات تتدفق الآن! يمكنك تشغيل ملف sdn_ai_bridge.py في Terminal آخر.")
    CLI(net)
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    run()
