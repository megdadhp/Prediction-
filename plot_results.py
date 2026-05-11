import pandas as pd
import matplotlib.pyplot as plt

def plot_traffic():
    try:
        # قراءة البيانات من الملف
        df = pd.read_csv('network_traffic_dataset.csv')
        
        # تحويل السرعة من نص (10M) إلى رقم (10) للرسم
        df['Speed_Numeric'] = df['Configured_Speed'].str.replace('M', '').astype(float)
        
        # إعداد واجهة الرسم
        plt.figure(figsize=(12, 6))
        plt.plot(df['Timestamp'], df['Speed_Numeric'], marker='o', linestyle='-', color='b', label='Actual Traffic Speed')
        
        # إضافة العناوين
        plt.title('Network Traffic Real-time Monitoring & Prediction Data')
        plt.xlabel('Time (Timestamp)')
        plt.ylabel('Bandwidth Speed (Mbps)')
        plt.xticks(rotation=45)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend()
        
        # حفظ الرسم كصورة لاستخدامها في التقرير
        plt.tight_layout()
        plt.savefig('traffic_analysis_report.png')
        print("--- تم حفظ الرسم البياني باسم traffic_analysis_report.png ---")
        plt.show()

    except FileNotFoundError:
        print("خطأ: ملف network_traffic_dataset.csv غير موجود. شغل الشبكة أولاً لجمع البيانات.")

if __name__ == "__main__":
    plot_traffic()
