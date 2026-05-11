import redis
import json
import time
import requests
import numpy as np
import tensorflow as tf
import threading
from datetime import datetime
from requests.auth import HTTPBasicAuth

# ==========================================
# 1. إعدادات النظام والتواصل
# ==========================================
# الاتصال بـ Redis لتخزين البيانات اللحظية
r = redis.StrictRedis(host='localhost', port=6379, decode_responses=True)

# إعدادات متحكم ONOS
ONOS_URL = "http://localhost:8181/onos/v1/flows/"
AUTH = HTTPBasicAuth('onos', 'rocks') 

# ==========================================
# 2. تحميل محرك الذكاء الاصطناعي (Hybrid Model)
# ==========================================
try:
    # تحميل النموذج الهجين (LSTM + Transformer)
    model = tf.keras.models.load_model('hybrid_transformer_model.h5')
    print("✅ [AI Engine] Hybrid LSTM-Transformer Model Loaded Successfully!")
    model_loaded = True
except Exception as e:
    print(f"⚠️ [AI Engine] Warning: Could not load model file. Entering Mock Mode. Error: {e}")
    model_loaded = False

# ==========================================
# 3. وظيفة التحكم الذكي (ONOS API)
# ==========================================
def trigger_rerouting(switch_id, target_port):
    """إرسال أمر إعادة توجيه (Flow Rule) لمتحكم ONOS"""
    flow_rule = {
        "priority": 40000,
        "timeout": 10,
        "isPermanent": False,
        "deviceId": switch_id,
        "treatment": {"instructions": [{"type": "OUTPUT", "port": target_port}]},
        "selector": {"criteria": [{"type": "ETH_TYPE", "ethType": "0x0800"}]} # IP Traffic
    }
    try:
        response = requests.post(f"{ONOS_URL}{switch_id}", json=flow_rule, auth=AUTH)
        if response.status_code == 201:
            print(f"🚀 [SDN Action] Rerouting Command Sent to Switch: {switch_id}")
            return True
    except Exception as e:
        print(f"❌ [SDN Action] Failed to contact ONOS: {e}")
    return False

# ==========================================
# 4. الحلقة المركزية للمراقبة والتنبؤ (The Core Loop)
# ==========================================
def run_bridge():
    window_size = 10
    traffic_history = []
    
    # العتبة (Threshold): 25MB - إذا تجاوز التنبؤ هذه القيمة، تبدأ إعادة التوجيه
    threshold = 25000000 

    print("🧠 [Intelligence Bridge] Active: Monitoring & Predicting...")
    
    while True:
        # محاكاة سحب البيانات من الشبكة (أو استبدلها بـ API سحب البيانات الحقيقي)
        # هنا نولد أرقاماً بين 5MB و 40MB لتجربة كافة الحالات
        actual_traffic = np.random.randint(5000000, 40000000)
        traffic_history.append(actual_traffic)

        predicted_traffic = 0
        action_status = "MONITORING"
        network_status = "STABLE"

        if len(traffic_history) >= window_size:
            # تحضير البيانات لمدخلات النموذج الهجين
            if model_loaded:
                # تحويل البيانات لشكل (Samples, Time_Steps, Features)
                input_data = np.array(traffic_history[-window_size:]).reshape(1, window_size, 1)
                prediction = model.predict(input_data, verbose=0)
                predicted_traffic = float(prediction[0][0])
            else:
                # وضع المحاكاة الذكي في حال عدم وجود ملف النموذج
                predicted_traffic = float(actual_traffic * 1.07)
            
            # --- منطق اتخاذ القرار المبني على التنبؤ ---
            if predicted_traffic > threshold:
                action_status = "REROUTING ACTIVE"
                network_status = "HIGH LOAD"
                # تنفيذ إعادة التوجيه على المحول الرئيسي
                trigger_rerouting("of:0000000000000001", "2")
            else:
                action_status = "MONITORING"
                network_status = "STABLE"
            
            # الحفاظ على حجم نافذة البيانات (Windowing)
            if len(traffic_history) > window_size:
                traffic_history.pop(0)

        # تجهيز حزمة البيانات النهائية للـ Dashboard
        data_to_send = {
            "actual": actual_traffic,
            "predicted": round(predicted_traffic, 2),
            "status": network_status,
            "action_taken": action_status,
            "time": datetime.now().strftime("%H:%M:%S")
        }

        # حفظ البيانات في Redis ليقرأها الـ Dashboard فوراً
        r.set('latest_stats', json.dumps(data_to_send))
        
        # طباعة تقرير الحالة في الـ Terminal للمناقشة
        print(f"📊 [{data_to_send['time']}] Actual: {actual_traffic:<8} | Pred: {data_to_send['predicted']:<8} | Status: {action_status}")
        
        # التحديث كل ثانيتين (Real-time Interval)
        time.sleep(2)

# ==========================================
# 5. واجهة التشغيل المتوازي (Threading Class)
# ==========================================
class SDNAIBridge:
    def __init__(self):
        self.thread = None
        self.is_running = False

    def start(self):
        """تشغيل محرك الذكاء الاصطناعي كعملية خلفية"""
        if self.thread is None or not self.thread.is_alive():
            self.is_running = True
            self.thread = threading.Thread(target=run_bridge)
            self.thread.daemon = True # يضمن إغلاق الـ Thread عند إغلاق البرنامج الرئيسي
            self.thread.start()
            print("⚙️ [System] AI Bridge Thread Started in Background.")

# كائن الجسر الجاهز للاستخدام في ملف app.py
bridge = SDNAIBridge()

if __name__ == "__main__":
    # إذا تم تشغيل هذا الملف منفرداً، سيبدأ العمل فوراً
    run_bridge()
