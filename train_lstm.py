"""
LSTM Model Training Script
سكربت تدريب نموذج LSTM

Usage:
    python train_lstm.py --data data/network_traffic.csv --epochs 50 --output models/lstm_model.pth
"""
import argparse
import logging
import os
import time
import numpy as np
import torch
import matplotlib.pyplot as plt
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from config import config
from utils.data_processor import NetworkDataProcessor
from models.lstm_model import TrafficPredictionModel

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_arguments():
    """تحليل معاملات سطر الأوامر"""
    parser = argparse.ArgumentParser(
        description='Train LSTM Model for Network Traffic Prediction',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
    # تدريب أساسي
    python train_lstm.py --data data/traffic.csv
    
    # تدريب متقدم
    python train_lstm.py --data data/traffic.csv --epochs 100 --hidden 256 --layers 3
    
    # استئناف تدريب
    python train_lstm.py --data data/traffic.csv --resume models/checkpoint.pth
        '''
    )
    
    parser.add_argument(
        '--data', '-d',
        type=str,
        default=config.DATASET_PATH,
        help='مسار ملف البيانات'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=os.path.join(config.MODELS_DIR, 'lstm_model.pth'),
        help='مسار حفظ النموذج'
    )
    
    parser.add_argument(
        '--epochs', '-e',
        type=int,
        default=config.EPOCHS,
        help='عدد عصور التدريب'
    )
    
    parser.add_argument(
        '--batch-size', '-b',
        type=int,
        default=config.BATCH_SIZE,
        help='حجم الدفعة'
    )
    
    parser.add_argument(
        '--hidden-dim', '-hd',
        type=int,
        default=config.HIDDEN_DIM,
        help='عدد الوحدات المخفية'
    )
    
    parser.add_argument(
        '--num-layers', '-nl',
        type=int,
        default=config.NUM_LAYERS,
        help='عدد طبقات LSTM'
    )
    
    parser.add_argument(
        '--learning-rate', '-lr',
        type=float,
        default=config.LEARNING_RATE,
        help='معدل التعلم'
    )
    
    parser.add_argument(
        '--sequence-length', '-sl',
        type=int,
        default=config.SEQUENCE_LENGTH,
        help='طول تسلسل الإدخال'
    )
    
    parser.add_argument(
        '--dropout',
        type=float,
        default=config.DROPOUT,
        help='معدل التسرب'
    )
    
    parser.add_argument(
        '--test-size',
        type=float,
        default=0.2,
        help='نسبة بيانات الاختبار'
    )
    
    parser.add_argument(
        '--resume',
        type=str,
        default=None,
        help='استئناف من نقطة تفتيش'
    )
    
    parser.add_argument(
        '--plot',
        action='store_true',
        help='رسم النتائج'
    )
    
    parser.add_argument(
        '--save-preprocessor',
        type=str,
        default=os.path.join(config.MODELS_DIR, 'preprocessor.pkl'),
        help='حفظ المعالج'
    )
    
    return parser.parse_args()


def train_model(args):
    """تدريب النموذج"""
    logger.info("=" * 60)
    logger.info("بدء تدريب نموذج LSTM للتنبؤ بحركة مرور الشبكة")
    logger.info("=" * 60)
    
    # التحقق من وجود البيانات
    if not os.path.exists(args.data):
        logger.error(f"ملف البيانات غير موجود: {args.data}")
        logger.info("جاري إنشاء بيانات تجريبية...")
        create_sample_data(args.data)
    
    # إعداد المعالج
    logger.info("جاري تحضير البيانات...")
    processor = NetworkDataProcessor(config)
    
    # تحميل ومعالجة البيانات
    X_train, X_test, y_train, y_test = processor.prepare_data(
        args.data,
        test_size=args.test_size
    )
    
    logger.info(f"بيانات التدريب: {X_train.shape}")
    logger.info(f"بيانات الاختبار: {X_test.shape}")
    
    # حفظ المعالج
    os.makedirs(os.path.dirname(args.save_preprocessor), exist_ok=True)
    processor.save_preprocessor(args.save_preprocessor)
    logger.info(f"تم حفظ المعالج في: {args.save_preprocessor}")
    
    # إنشاء النموذج
    logger.info("جاري إنشاء النموذج...")
    model = TrafficPredictionModel(
        input_dim=X_train.shape[2],
        hidden_dim=args.hidden_dim,
        num_layers=args.num_layers,
        dropout=args.dropout,
        learning_rate=args.learning_rate
    )
    
    # طباعة ملخص النموذج
    summary = model.get_model_summary()
    logger.info("ملخص النموذج:")
    logger.info(f"  إجمالي المعاملات: {summary['total_parameters']:,}")
    logger.info(f"  المعاملات القابلة للتدريب: {summary['trainable_parameters']:,}")
    logger.info(f"  الجهاز: {summary['device']}")
    
    # استئناف التدريب إذا طلب
    if args.resume and os.path.exists(args.resume):
        logger.info(f"استئناف من: {args.resume}")
        model.load_model(args.resume)
    
    # التدريب
    logger.info("بدء التدريب...")
    start_time = time.time()
    
    history = model.train(
        X_train=X_train,
        y_train=y_train,
        X_val=X_test,
        y_val=y_test,
        epochs=args.epochs,
        batch_size=args.batch_size,
        patience=15
    )
    
    training_time = time.time() - start_time
    logger.info(f"انتهى التدريب في {training_time:.2f} ثانية")
    
    # التقييم
    logger.info("جاري تقييم النموذج...")
    predictions = model.predict(X_test)
    
    # حساب المقاييس
    mae = mean_absolute_error(y_test, predictions)
    mse = mean_squared_error(y_test, predictions)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test, predictions)
    mape = np.mean(np.abs((y_test - predictions) / (y_test + 1e-8))) * 100
    
    logger.info("=" * 60)
    logger.info("نتائج التقييم:")
    logger.info(f"  MAE:  {mae:.6f}")
    logger.info(f"  MSE:  {mse:.6f}")
    logger.info(f"  RMSE: {rmse:.6f}")
    logger.info(f"  R²:   {r2:.6f}")
    logger.info(f"  MAPE: {mape:.2f}%")
    logger.info("=" * 60)
    
    # حفظ النموذج
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    model.save_model(args.output)
    logger.info(f"تم حفظ النموذج في: {args.output}")
    
    # حفظ المقاييس
    metrics = {
        'mae': mae,
        'mse': mse,
        'rmse': rmse,
        'r2': r2,
        'mape': mape,
        'training_time': training_time,
        'epochs_trained': len(history['train_loss']),
        'final_train_loss': history['train_loss'][-1],
        'final_val_loss': history['val_loss'][-1] if history['val_loss'] else None
    }
    
    metrics_path = args.output.replace('.pth', '_metrics.json')
    import json
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    logger.info(f"تم حفظ المقاييس في: {metrics_path}")
    
    # الرسم
    if args.plot:
        plot_results(history, y_test, predictions, args.output)
    
    return model, metrics


def plot_results(history, y_test, predictions, output_path):
    """رسم نتائج التدريب"""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle('LSTM Model Training Results', fontsize=16)
    
    # رسم خسارة التدريب
    ax1 = axes[0, 0]
    ax1.plot(history['train_loss'], label='Training Loss', color='blue')
    if history['val_loss']:
        ax1.plot(history['val_loss'], label='Validation Loss', color='orange')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.set_title('Training History')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # رسم MAE
    ax2 = axes[0, 1]
    ax2.plot(history['train_mae'], label='Training MAE', color='green')
    if history['val_mae']:
        ax2.plot(history['val_mae'], label='Validation MAE', color='red')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('MAE')
    ax2.set_title('Mean Absolute Error')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # رسم التنبؤات مقابل الواقع
    ax3 = axes[1, 0]
    sample_size = min(500, len(y_test))
    ax3.plot(y_test[:sample_size], label='Actual', color='blue', alpha=0.7)
    ax3.plot(predictions[:sample_size], label='Predicted', color='red', alpha=0.7)
    ax3.set_xlabel('Time Step')
    ax3.set_ylabel('Traffic (bytes/s)')
    ax3.set_title('Predictions vs Actual')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # رسم scatter plot
    ax4 = axes[1, 1]
    ax4.scatter(y_test[:sample_size], predictions[:sample_size], alpha=0.5, s=10)
    ax4.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 
             'r--', lw=2, label='Perfect Prediction')
    ax4.set_xlabel('Actual')
    ax4.set_ylabel('Predicted')
    ax4.set_title('Prediction Accuracy')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    plot_path = output_path.replace('.pth', '_results.png')
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    logger.info(f"تم حفظ الرسومات في: {plot_path}")
    plt.show()


def create_sample_data(output_path):
    """إنشاء بيانات تجريبية للاختبار"""
    import pandas as pd
    
    logger.info("إنشاء بيانات تجريبية...")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # إنشاء بيانات زمنية
    n_samples = 10000
    timestamps = pd.date_range('2024-01-01', periods=n_samples, freq='1S')
    
    # إنشاء نمط زمني مع اتجاه
    t = np.linspace(0, 4 * np.pi, n_samples)
    base_traffic = 500000 + 200000 * np.sin(t) + 100000 * np.sin(8 * t)
    
    # إضافة ضوضاء
    noise = np.random.normal(0, 50000, n_samples)
    traffic = base_traffic + noise
    
    # إضافة ارتفاعات عشوائية
    spikes = np.random.choice([0, 1], n_samples, p=[0.95, 0.05])
    traffic += spikes * np.random.uniform(200000, 500000, n_samples)
    
    # التأكد من عدم وجود قيم سالبة
    traffic = np.maximum(traffic, 0)
    
    # إنشاء DataFrame
    df = pd.DataFrame({
        'timestamp': timestamps,
        'switch_id': np.random.choice(['sw1', 'sw2', 'sw3'], n_samples),
        'port_id': np.random.choice(['1', '2', '3', '4'], n_samples),
        'protocol': np.random.choice(['TCP', 'UDP', 'ICMP'], n_samples),
        'total_packets': (traffic / 1500).astype(int),
        'total_bytes': traffic.astype(int),
        'duration_sec': np.ones(n_samples),
        'src_ip': [f'10.0.{i%256}.{i//256}' for i in range(n_samples)],
        'dst_ip': [f'10.1.{i%256}.{i//256}' for i in range(n_samples)]
    })
    
    df.to_csv(output_path, index=False)
    logger.info(f"تم إنشاء {n_samples} سجل في {output_path}")


if __name__ == '__main__':
    args = parse_arguments()
    train_model(args)
