from flask import Flask, render_template, jsonify
import redis
import json
import os
import threading
import sys

# استيراد الجسر الذكي (تأكد أن ملف sdn_ai_bridge.py في نفس المجلد)
try:
    from sdn_ai_bridge import bridge
except ImportError:
    print("❌ Error: sdn_ai_bridge.py not found! Make sure both files are in the same folder.")
    bridge = None

# 1. إعداد التطبيق وتحديد المسارات
base_dir = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__, 
            template_folder=os.path.join(base_dir, 'templates'),
            static_folder=os.path.join(base_dir, 'static'))

# 2. إعداد الاتصال بـ Redis
r = redis.StrictRedis(
    host='localhost', 
    port=6379, 
    decode_responses=True, 
    socket_timeout=1,
    socket_connect_timeout=1
)

# 3. الصفحة الرئيسية
@app.route('/')
def index():
    return render_template('index.html')

# 4. نقطة نهاية البيانات (API Endpoint)
@app.route('/data')
def data():
    try:
        # سحب البيانات مباشرة (الاعتماد على التوقيت في الإعدادات بدلاً من ping)
        raw_data = r.get('latest_stats')
        if raw_data:
            return jsonify(json.loads(raw_data))
            
    except (redis.ConnectionError, redis.TimeoutError):
        return jsonify({
            "actual": 0, "predicted": 0, 
            "status": "🔴 اتصال Redis مفقود", 
            "time": "N/A", "hosts": 0
        })
    except Exception as e:
        print(f"🛠️ Error: {e}")

    # بيانات Fallback في حال عدم التزامن
    return jsonify({
        "actual": 0, "predicted": 0, 
        "status": "🔄 جاري مزامنة الذكاء الاصطناعي...", 
        "time": "--:--:--", "hosts": 3
    })

# 5. تشغيل النظام المتكامل
if __name__ == '__main__':
    print("\n" + "═"*60)
    print("🌟 [Einstein Mode] Starting Integrated SDN-AI System...")
    print("═"*60)

    # تشغيل محرك الذكاء الاصطناعي في الخلفية
    if bridge:
        try:
            bridge.start()
            print("🧠 AI Prediction Engine: RUNNING")
        except Exception as e:
            print(f"❌ AI Engine failed to start: {e}")
    else:
        print("⚠️ AI Engine: NOT FOUND (Running Dashboard Only)")

    print(f"🔗 Dashboard URL: http://127.0.0.1:5000")
    print("═"*60 + "\n")
    
    # debug=False ضروري جداً لمنع تكرار تشغيل الـ Thread
    app.run(debug=False, host='0.0.0.0', port=5000)
