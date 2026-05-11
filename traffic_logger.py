import os
import random
import time
import pandas as pd
from datetime import datetime
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
import threading

class ScenarioTopo(Topo):
    def build(self):
        s1 = self.addSwitch('s1')
        h1 = self.addHost('h1', ip='10.0.0.1')
        h2 = self.addHost('h2', ip='10.0.0.2')
        self.addLink(h1, s1)
        self.addLink(h2, s1)

def save_traffic_data(timestamp, speed, duration):
    data = {
        'Timestamp': [timestamp],
        'Configured_Speed': [speed],
        'Duration_Sec': [duration]
    }
    df = pd.DataFrame(data)
    df.to_csv('network_traffic_dataset.csv', mode='a', index=False, header=not os.path.exists('network_traffic_dataset.csv'))

def generate_dynamic_traffic(net):
    # ننتظر قليلاً للتأكد من أن الشبكة استقرت والـ CLI بدأت
    time.sleep(10) 
    
    h1 = net.get('h1')
    h2 = net.get('h2')
    
    # تشغيل السيرفر في الخلفية باستخدام السكريب وليس مباشرة لتجنب قفل الـ Shell
    h1.cmd('iperf -s &')
    
    speeds = ["1M", "5M", "20M", "50M"]
    
    print("\n[AI Traffic Generator] Started generating traffic patterns...")
    
    while True:
        try:
            target_speed = random.choice(speeds)
            duration = random.randint(5, 15)
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            save_traffic_data(current_time, target_speed, duration)
            
            # نستخدم sendCmd و waitOutput بدلاً من cmd العادية لتجنب AssertionError
            # أو نستخدم الكود أدناه كأمر خلفية نظيف
            h2.sendCmd(f'iperf -c 10.0.0.1 -t {duration} -b {target_speed}')
            print(f"\n[Logging] Sent: {target_speed} for {duration}s")
            
            # ننتظر انتهاء الأمر قبل إرسال الجديد
            h2.waitOutput() 
            time.sleep(2)
            
        except Exception as e:
            print(f"Traffic Thread Error: {e}")
            break

def run():
    # تنظيف مسبق لأي إعدادات قديمة
    os.system('mn -c')
    
    net = Mininet(topo=ScenarioTopo(), 
                  controller=lambda name: RemoteController(name, ip='127.0.0.1'), 
                  switch=OVSSwitch, 
                  autoSetMacs=True)
    
    net.start()
    
    # تشغيل خيط توليد البيانات
    traffic_thread = threading.Thread(target=generate_dynamic_traffic, args=(net,))
    traffic_thread.daemon = True
    traffic_thread.start()
    
    print("\n*** Network is ready. Wait 10 seconds for AI traffic to start...")
    CLI(net)
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    run()
