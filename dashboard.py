from flask import Flask, render_template, jsonify
import redis
import json
import os

# 1. إعداد التطبيق وتحديد المسارات بدقة
base_dir = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__, 
            template_folder=os.path.join(base_dir, 'templates'),
            static_folder=os.path.join(base_dir, 'static'))

# 2. إعداد الاتصال بـ Redis مع معالجة الأخطاء
try:
    r = redis.StrictRedis(
        host='localhost', 
        port=6379, 
        decode_responses=True, 
        socket_timeout=1,      # مهلة ثانية واحدة لمنع التعليق
        socket_connect_timeout=1
    )
except Exception as e:
    print(f"❌ Initial Redis Connection Error: {e}")

# 3. الصفحة الرئيسية
@app.route('/')
def index():
    return render_template('index.html')

# 4. نقطة نهاية البيانات (API Endpoint)
@app.route('/data')
def data():
    try:
        # التأكد من أن Redis يعمل قبل طلب البيانات
        if r.ping():
            raw_data = r.get('latest_stats')
            if raw_data:
                # تحويل النص القادم من Redis إلى JSON وإرساله للواجهة
                return jsonify(json.loads(raw_data))
            
    except (redis.ConnectionError, redis.TimeoutError) as e:
        print(f"⚠️ Redis Connection lost: {e}")
        return jsonify({
            "actual": 0, 
            "predicted": 0, 
            "status": "🔴 عذراً: قاعدة بيانات Redis غير متصلة", 
            "time": "N/A",
            "hosts": 0
        })
    except Exception as e:
        print(f"🛠️ Data Processing Error: {e}")

    # بيانات افتراضية "آمنة" في حال عدم وجود بيانات في Redis
    return jsonify({
        "actual": 0, 
        "predicted": 0, 
        "status": "🔄 جاري جلب بيانات الشبكة...", 
        "time": "00:00:00",
        "hosts": 3
    })

# 5. تشغيل السيرفر
if __name__ == '__main__':
    print("\n" + "═"*50)
    print("🚀 Intelligent SDN Dashboard is launching...")
    print("🔗 URL: http://127.0.0.1:5000")
    print("═"*50 + "\n")
    
    # نستخدم debug=False في وقت العرض لتجنب تضارب الـ Threads
    app.run(debug=False, host='0.0.0.0', port=5000)
