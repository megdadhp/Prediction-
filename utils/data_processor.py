"""
Big Data Preprocessing Module
معالجة البيانات الضخمة للشبكة
"""
import pandas as pd
import numpy as np
import dask.dataframe as dd
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
import pickle
import os
import logging
from typing import Tuple, List, Optional
from tqdm import tqdm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NetworkDataProcessor:
    """
    معالج البيانات الشبكية الضخمة
    يتعامل مع ملفات CSV كبيرة الحجم (50GB+) باستخدام تقنية التجزئة
    """
    
    def __init__(self, config):
        self.config = config
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_columns = config.FEATURES
        self.target_column = config.TARGET
        self.sequence_length = config.SEQUENCE_LENGTH
        
    def load_large_dataset(self, file_path: str, chunksize: int = 100000) -> pd.DataFrame:
        """
        تحميل ملف CSV ضخم باستخدام تقنية التجزئة (Chunking)
        
        Args:
            file_path: مسار ملف البيانات
            chunksize: حجم القطعة الواحدة
            
        Returns:
            DataFrame مجمع
        """
        logger.info(f"جاري تحميل البيانات من {file_path} باستخدام تقنية التجزئة...")
        
        chunks = []
        chunk_iterator = pd.read_csv(
            file_path, 
            chunksize=chunksize,
            low_memory=False,
            parse_dates=['timestamp'] if 'timestamp' in pd.read_csv(file_path, nrows=0).columns else False
        )
        
        for chunk in tqdm(chunk_iterator, desc="معالجة القطع"):
            # معالجة كل قطعة على حدة
            processed_chunk = self._process_chunk(chunk)
            chunks.append(processed_chunk)
            
        # دمج جميع القطع
        df = pd.concat(chunks, ignore_index=True)
        logger.info(f"تم تحميل {len(df)} سجل بنجاح")
        return df
    
    def _process_chunk(self, chunk: pd.DataFrame) -> pd.DataFrame:
        """معالجة قطعة واحدة من البيانات"""
        # اختيار الأعمدة المطلوبة فقط
        available_cols = [col for col in self.feature_columns if col in chunk.columns]
        if self.target_column in chunk.columns:
            available_cols.append(self.target_column)
            
        chunk = chunk[available_cols].copy()
        
        # معالجة القيم المفقودة
        chunk = self._handle_missing_values(chunk)
        
        # معالجة القيم الشاذة
        chunk = self._handle_outliers(chunk)
        
        return chunk
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """معالجة القيم المفقودة"""
        for col in df.columns:
            missing_pct = df[col].isnull().sum() / len(df) * 100
            
            if missing_pct > 5:
                # حذف العمود إذا كانت النسبة أكبر من 5%
                logger.warning(f"حذف العمود {col} بسبب نسبة قيم مفقودة عالية: {missing_pct:.2f}%")
                df = df.drop(columns=[col])
            elif missing_pct > 0:
                # استبدال بالمتوسط المتحرك
                if df[col].dtype in ['float64', 'int64']:
                    df[col] = df[col].fillna(df[col].rolling(window=10, min_periods=1).mean())
                else:
                    df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else 'unknown')
                    
        return df
    
    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """معالجة القيم الشاذة باستخدام IQR"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            # قص القيم الشاذة بدلاً من حذفها
            df[col] = df[col].clip(lower=lower_bound, upper=upper_bound)
            
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        هندسة الميزات - إنشاء ميزات جديدة
        """
        logger.info("جاري هندسة الميزات...")
        
        # التأكد من وجود الأعمدة الأساسية
        if 'total_bytes' in df.columns and 'duration_sec' in df.columns:
            df['bytes_per_second'] = df['total_bytes'] / (df['duration_sec'] + 1e-6)
            
        if 'total_packets' in df.columns and 'duration_sec' in df.columns:
            df['packets_per_second'] = df['total_packets'] / (df['duration_sec'] + 1e-6)
            
        # ميزة تدفق الفيل (Elephant Flow)
        if 'total_bytes' in df.columns:
            threshold = df['total_bytes'].quantile(0.9)
            df['is_elephant_flow'] = (df['total_bytes'] > threshold).astype(int)
            
        # ترميز المتغيرات الفئوية
        categorical_cols = ['protocol', 'switch_id', 'port_id']
        for col in categorical_cols:
            if col in df.columns:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                    df[col] = self.label_encoders[col].fit_transform(df[col].astype(str))
                else:
                    df[col] = self.label_encoders[col].transform(df[col].astype(str))
                    
        logger.info(f"عدد الميزات بعد الهندسة: {len(df.columns)}")
        return df
    
    def normalize_features(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """
        تطبيع الميزات الرقمية
        """
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        if fit:
            df[numeric_cols] = self.scaler.fit_transform(df[numeric_cols])
        else:
            df[numeric_cols] = self.scaler.transform(df[numeric_cols])
            
        return df
    
    def create_sequences(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        إنشاء تسلسلات زمنية للنموذج
        
        Args:
            df: DataFrame المعالج
            
        Returns:
            X: مصفوفة المدخلات (samples, sequence_length, features)
            y: مصفوفة المخرجات
        """
        logger.info("جاري إنشاء التسلسلات الزمنية...")
        
        # اختيار الميزات فقط
        feature_cols = [col for col in self.feature_columns if col in df.columns]
        data = df[feature_cols].values
        
        if self.target_column in df.columns:
            target = df[self.target_column].values
        else:
            target = data[:, 0]  # استخدام أول ميزة كهدف افتراضي
            
        X, y = [], []
        for i in range(len(data) - self.sequence_length):
            X.append(data[i:(i + self.sequence_length)])
            y.append(target[i + self.sequence_length])
            
        X = np.array(X)
        y = np.array(y)
        
        logger.info(f"شكل بيانات التدريب: X={X.shape}, y={y.shape}")
        return X, y
    
    def prepare_data(self, file_path: str, test_size: float = 0.2) -> Tuple:
        """
        تحضير البيانات الكامل
        
        Returns:
            X_train, X_test, y_train, y_test, scaler
        """
        # تحميل البيانات
        df = self.load_large_dataset(file_path, self.config.CHUNK_SIZE)
        
        # هندسة الميزات
        df = self.engineer_features(df)
        
        # تطبيع
        df = self.normalize_features(df, fit=True)
        
        # إنشاء تسلسلات
        X, y = self.create_sequences(df)
        
        # تقسيم البيانات
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, shuffle=False  # لا تخلط لأنها بيانات زمنية
        )
        
        logger.info(f"تم تقسيم البيانات: Train={len(X_train)}, Test={len(X_test)}")
        
        return X_train, X_test, y_train, y_test
    
    def save_preprocessor(self, path: str):
        """حفظ المعالج"""
        with open(path, 'wb') as f:
            pickle.dump({
                'scaler': self.scaler,
                'label_encoders': self.label_encoders
            }, f)
        logger.info(f"تم حفظ المعالج في {path}")
        
    def load_preprocessor(self, path: str):
        """تحميل المعالج"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.scaler = data['scaler']
            self.label_encoders = data['label_encoders']
        logger.info(f"تم تحميل المعالج من {path}")


class RealTimeDataProcessor:
    """
    معالج البيانات في الوقت الفعلي
    """
    
    def __init__(self, scaler, sequence_length: int = 10):
        self.scaler = scaler
        self.sequence_length = sequence_length
        self.buffer = []
        
    def add_sample(self, sample: dict) -> Optional[np.ndarray]:
        """
        إضافة عينة جديدة للمخزن المؤقت
        
        Args:
            sample: قاموس يحتوي على إحصائيات الشبكة
            
        Returns:
            مصفوفة التسلسل إذا اكتمل، None إذا لم يكتمل
        """
        # تحويل القاموس إلى مصفوفة
        features = np.array([
            sample.get('packets', 0),
            sample.get('bytes', 0),
            sample.get('duration', 0),
            sample.get('bytes_per_sec', 0),
            sample.get('packets_per_sec', 0),
            sample.get('protocol', 0),
            sample.get('port', 0)
        ]).reshape(1, -1)
        
        # تطبيع
        features = self.scaler.transform(features)
        
        # إضافة للمخزن
        self.buffer.append(features[0])
        
        # الاحتفاظ فقط بآخر sequence_length عينات
        if len(self.buffer) > self.sequence_length:
            self.buffer.pop(0)
            
        # إرجاع التسلسل إذا اكتمل
        if len(self.buffer) == self.sequence_length:
            return np.array(self.buffer).reshape(1, self.sequence_length, -1)
            
        return None
    
    def reset(self):
        """إعادة تعيين المخزن"""
        self.buffer = []
