"""
Network Traffic Prediction - Configuration
إعدادات المشروع الرئيسية
"""
import os
from dataclasses import dataclass

@dataclass
class Config:
    """الإعدادات الأساسية للمشروع"""
    
    # === بيانات المشروع ===
    PROJECT_NAME = "Network Traffic Prediction SDN"
    VERSION = "1.0.0"
    
    # === مسارات الملفات ===
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    MODELS_DIR = os.path.join(BASE_DIR, "models")
    LOGS_DIR = os.path.join(BASE_DIR, "logs")
    
    # === إعدادات البيانات ===
    DATASET_PATH = os.path.join(DATA_DIR, "network_traffic.csv")
    CHUNK_SIZE = 100000  # حجم القطعة للبيانات الضخمة
    MAX_FILE_SIZE_GB = 50  # الحد الأقصى لحجم الملف
    
    # === إعدادات النموذج ===
    MODEL_NAME = "lstm_traffic_predictor"
    SEQUENCE_LENGTH = 10  # طول نافذة الزمن
    HIDDEN_DIM = 128  # الأبعاد المخفية
    NUM_LAYERS = 2  # عدد طبقات LSTM
    DROPOUT = 0.2
    BATCH_SIZE = 1024
    LEARNING_RATE = 0.001
    EPOCHS = 50
    
    # === إعدادات الميزات ===
    FEATURES = [
        'total_packets',
        'total_bytes', 
        'duration_sec',
        'bytes_per_second',
        'packets_per_second',
        'protocol',
        'port_id'
    ]
    TARGET = 'bytes_per_second'
    
    # === إعدادات ONOS Controller ===
    ONOS_HOST = os.getenv('ONOS_HOST', 'localhost')
    ONOS_PORT = int(os.getenv('ONOS_PORT', 8181))
    ONOS_USER = os.getenv('ONOS_USER', 'onos')
    ONOS_PASS = os.getenv('ONOS_PASS', 'rocks')
    ONOS_API_URL = f"http://{ONOS_HOST}:{ONOS_PORT}/onos/v1"
    
    # === فترات التحديث ===
    STATS_POLLING_INTERVAL = 2  # ثواني
    PREDICTION_INTERVAL = 5  # ثواني
    DECISION_WINDOW = 5  # ثواني
    
    # === عتبات القرار ===
    CONGESTION_THRESHOLD = 0.80  # 80% من السعة
    GRADIENT_THRESHOLD = 0.05  # عتبة التدرج
    
    # === إعدادات Flask ===
    FLASK_HOST = '0.0.0.0'
    FLASK_PORT = 5000
    FLASK_DEBUG = True
    SECRET_KEY = os.getenv('SECRET_KEY', 'sdn-traffic-prediction-secret-key')
    
    # === إعدادات Redis ===
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_DB = int(os.getenv('REDIS_DB', 0))
    
    # === إعدادات المحاكاة ===
    SIMULATION_DURATION = 300  # ثواني
    TOPOLOGY_TYPE = 'tree'  # tree, linear, mesh
    NUM_SWITCHES = 7
    NUM_HOSTS = 8
    
    # === إعدادات الرسوم البيانية ===
    MAX_CHART_POINTS = 100  # عدد النقاط في الرسم البياني
    UPDATE_INTERVAL_MS = 2000  # ملي ثانية
    
    # === إعدادات السجلات ===
    LOG_LEVEL = 'INFO'
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# إنشاء كائن الإعدادات
config = Config()
