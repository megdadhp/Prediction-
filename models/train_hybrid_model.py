import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
import matplotlib.pyplot as plt

# 1. توليد بيانات تحاكي حركة مرور الشبكة (بيانات تدريب)
def generate_traffic_data(n_points=2000):
    time = np.arange(n_points)
    # حركة مرور عادية مع بعض التذبذبات و"انفجارات" (Spikes) مفاجئة
    base_traffic = 500 + 200 * np.sin(time / 10) 
    noise = np.random.normal(0, 50, n_points)
    spikes = np.random.choice([0, 800, 1500], size=n_points, p=[0.95, 0.03, 0.02])
    data = base_traffic + noise + spikes
    return data.reshape(-1, 1)

# 2. تجهيز البيانات بنظام "النافذة المنزلقة" (Sliding Window)
def create_dataset(data, window_size=10):
    X, y = [], []
    for i in range(len(data) - window_size):
        X.append(data[i:i+window_size])
        y.append(data[i+window_size])
    return np.array(X), np.array(y)

# 3. بناء هيكل الموديل الهجين (LSTM + Transformer)
def build_hybrid_model(input_shape):
    inputs = layers.Input(shape=input_shape)
    
    # طبقة LSTM لالتقاط التسلسل الزمني
    x = layers.LSTM(64, return_sequences=True)(inputs)
    
    # طبقة Transformer (Multi-Head Attention)
    # هنا تكمن قوة الموديل في "الانتباه" للحظات الازدحام
    attention_output = layers.MultiHeadAttention(num_heads=4, key_dim=64)(x, x)
    x = layers.Add()([x, attention_output]) # Residual connection
    x = layers.LayerNormalization()(x)
    
    x = layers.Flatten()(x)
    x = layers.Dense(32, activation='relu')(x)
    outputs = layers.Dense(1)(x)
    
    model = models.Model(inputs=inputs, outputs=outputs)
    model.compile(optimizer='adam', loss='mse', metrics=['mae'])
    return model

# التنفيذ
data = generate_traffic_data()
window_size = 10
X, y = create_dataset(data, window_size)

# تقسيم البيانات (80% تدريب، 20% اختبار)
split = int(0.8 * len(X))
X_train, X_test = X[:split], X[split:]
y_train, y_test = y[:split], y[split:]

print("جاري بناء وتدريب النموذج الهجين LSTM-Transformer...")
model = build_hybrid_model((window_size, 1))
history = model.fit(X_train, y_train, epochs=20, batch_size=32, validation_data=(X_test, y_test), verbose=1)

# 4. حفظ الموديل لاستخدامه في المشروع
model.save('hybrid_transformer_model.h5')
print("\n✅ تم حفظ الموديل بنجاح باسم: hybrid_transformer_model.h5")

# رسم نتائج التدريب للتأكد
plt.plot(history.history['loss'], label='Training Loss')
plt.plot(history.history['val_loss'], label='Validation Loss')
plt.title('Model Training Progress')
plt.legend()
plt.show()
