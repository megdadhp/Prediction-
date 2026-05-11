





#!/bin/bash

# 1. تشغيل Redis
gnome-terminal --title="1. REDIS SERVER" -- bash -c "redis-server; exec bash"
sleep 2

# 2. تشغيل ONOS
gnome-terminal --title="2. ONOS CONTROLLER" -- bash -c "cd ~/onos; ./bin/onos-service start; ./bin/onos; exec bash"
sleep 15

# 3. تشغيل Mininet
gnome-terminal --title="3. MININET TOPOLOGY" -- bash -c "sudo mn --controller remote,ip=127.0.0.1 --switch ovs,protocols=OpenFlow13 --topo single,3; exec bash"
sleep 2

# 4. تشغيل Dashboard (تأكد من اسم الملف لديك، هل هو app.py؟)
gnome-terminal --title="4. FLASK DASHBOARD" -- bash -c "python3 app.py; exec bash"
sleep 2

# 5. تشغيل الجسر البرمجي
gnome-terminal --title="5. AI BRIDGE" -- bash -c "python3 sdn_ai_bridge.py; exec bash"

echo "✅ تم تشغيل جميع المحركات!"

