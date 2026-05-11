import os
try:
    from tensorflow.keras.models import load_model
    import numpy as np
    print("المكتبات محملة بنجاح...")
except ImportError:
    print("خطأ: مكتبة TensorFlow غير مثبتة!")
    exit()

model_path = 'models/lstm_model.h5'

if os.path.exists(model_path):
    try:
        model = load_model(model_path)
        print("✅ نجاح: تم تحميل النموذج بشكل سليم.")
        # تجربة تنبؤ وهمية
        test_input = np.array([[[100.0]]])
        prediction = model.predict(test_input, verbose=0)
        print(f"✅ تجربة التنبؤ ناجحة. القيمة الناتجة: {prediction[0][0]}")
    except Exception as e:
        print(f"❌ فشل: ملف النموذج تالف أو ليس بصيغة Keras صحيح. الخطأ: {e}")
else:
    print(f"❌ خطأ: الملف غير موجود في المسار {model_path}")
