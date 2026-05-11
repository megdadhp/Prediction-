#!/bin/bash


# 1. تشغيل Redis في الخلفية
gnome-terminal --title="1. REDIS SERVER" -- bash -c "redis-server; exec bash"
sleep 2

# 2. تشغيل ONOS Controller
gnome-terminal --title="2. ONOS CONTROLLER" -- bash -c "cd ~/onos; ./bin/onos-service start; ./bin/onos; exec bash"
sleep 15

# 3. تشغيل Mininet (سيطلب كلمة السر)
gnome-terminal --title="3. MININET TOPOLOGY" -- bash -c "sudo mn --controller remote,ip=127.0.0.1 --switch ovs,protocols=OpenFlow13 --topo single,3; exec bash"
sleep 2

# 4. تشغيل خادم الويب (Dashboard)
gnome-terminal --title="4. FLASK DASHBOARD" -- bash -c "python3 app.py; exec bash"
sleep 2

# 5. تشغيل جسر الذكاء الاصطناعي والقرار
gnome-terminal --title="5. AI BRIDGE & LOGIC" -- bash -c "python3 sdn_ai_bridge.py; exec bash"

echo "✅ تم فتح جميع النوافذ بنجاح! جاهز للعرض."
