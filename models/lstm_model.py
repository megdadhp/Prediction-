"""
LSTM Model for Network Traffic Prediction
نموذج LSTM للتنبؤ بحركة مرور الشبكة
"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import os
import logging
from typing import Tuple, Optional
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LSTMTrafficPredictor(nn.Module):
    """
    نموذج LSTM للتنبؤ بحركة مرور الشبكة
    
    البنية:
    - طبقة LSTM متعددة الطبقات
    - طبقات Dropout للتنظيم
    - طبقات Dense للتصنيف النهائي
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int = 128,
        num_layers: int = 2,
        output_dim: int = 1,
        dropout: float = 0.2,
        bidirectional: bool = False
    ):
        """
        تهيئة النموذج
        
        Args:
            input_dim: عدد ميزات الإدخال
            hidden_dim: عدد الوحدات المخفية في LSTM
            num_layers: عدد طبقات LSTM
            output_dim: عدد مخرجات التنبؤ
            dropout: نسبة التسرب
            bidirectional: استخدام LSTM ثنائي الاتجاه
        """
        super(LSTMTrafficPredictor, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.bidirectional = bidirectional
        self.num_directions = 2 if bidirectional else 1
        
        # طبقة LSTM
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0,
            bidirectional=bidirectional
        )
        
        # طبقات Dropout والتسوية
        self.dropout = nn.Dropout(dropout)
        self.layer_norm = nn.LayerNorm(hidden_dim * self.num_directions)
        
        # الطبقات الكاملة المتصلة
        self.fc_layers = nn.Sequential(
            nn.Linear(hidden_dim * self.num_directions, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, output_dim)
        )
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        التمرير الأمامي
        
        Args:
            x: tensor بالشكل (batch_size, sequence_length, input_dim)
            
        Returns:
            tensor بالشكل (batch_size, output_dim)
        """
        batch_size = x.size(0)
        
        # تمرير عبر LSTM
        lstm_out, (hidden, cell) = self.lstm(x)
        
        # أخذ آخر مخفي
        if self.bidirectional:
            # دمج الاتجاهين
            hidden = torch.cat((hidden[-2], hidden[-1]), dim=1)
        else:
            hidden = hidden[-1]
            
        # تطبيق التسوية والتسرب
        hidden = self.layer_norm(hidden)
        hidden = self.dropout(hidden)
        
        # التمرير عبر الطبقات الكاملة
        output = self.fc_layers(hidden)
        
        return output


class TrafficPredictionModel:
    """
    مدير النموذج - يتعامل مع التدريب والتنبؤ
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int = 128,
        num_layers: int = 2,
        output_dim: int = 1,
        dropout: float = 0.2,
        learning_rate: float = 0.001,
        device: str = None
    ):
        """
        تهيئة مدير النموذج
        """
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"استخدام الجهاز: {self.device}")
        
        # إنشاء النموذج
        self.model = LSTMTrafficPredictor(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            num_layers=num_layers,
            output_dim=output_dim,
            dropout=dropout
        ).to(self.device)
        
        # المُحسِّن ودالة الخسارة
        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=learning_rate,
            weight_decay=1e-5
        )
        self.criterion = nn.HuberLoss(delta=1.0)  # أقل حساسية للقيم الشاذة
        
        # سجل التدريب
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'train_mae': [],
            'val_mae': []
        }
        
    def train(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
        epochs: int = 50,
        batch_size: int = 1024,
        patience: int = 10
    ) -> dict:
        """
        تدريب النموذج
        
        Args:
            X_train: بيانات التدريب
            y_train: أهداف التدريب
            X_val: بيانات التحقق
            y_val: أهداف التحقق
            epochs: عدد العصور
            batch_size: حجم الدفعة
            patience: التحمل المبكر
            
        Returns:
            سجل التدريب
        """
        # تحويل إلى tensors
        train_dataset = TensorDataset(
            torch.FloatTensor(X_train),
            torch.FloatTensor(y_train).reshape(-1, 1)
        )
        train_loader = DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=0
        )
        
        # إعداد التحقق
        if X_val is not None and y_val is not None:
            val_dataset = TensorDataset(
                torch.FloatTensor(X_val),
                torch.FloatTensor(y_val).reshape(-1, 1)
            )
            val_loader = DataLoader(val_dataset, batch_size=batch_size)
        else:
            val_loader = None
            
        # التدريب
        best_val_loss = float('inf')
        patience_counter = 0
        
        for epoch in range(epochs):
            # تدريب
            self.model.train()
            train_losses = []
            train_maes = []
            
            for batch_X, batch_y in train_loader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)
                
                self.optimizer.zero_grad()
                outputs = self.model(batch_X)
                loss = self.criterion(outputs, batch_y)
                loss.backward()
                
                # قص التدرجات
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                
                self.optimizer.step()
                
                train_losses.append(loss.item())
                train_maes.append(torch.abs(outputs - batch_y).mean().item())
                
            avg_train_loss = np.mean(train_losses)
            avg_train_mae = np.mean(train_maes)
            
            # تحقق
            if val_loader is not None:
                val_loss, val_mae = self.evaluate(val_loader)
                self.history['val_loss'].append(val_loss)
                self.history['val_mae'].append(val_mae)
                
                # التحكم المبكر
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                else:
                    patience_counter += 1
                    
                if patience_counter >= patience:
                    logger.info(f"توقف مبكر في العصر {epoch+1}")
                    break
            else:
                val_loss = val_mae = None
                
            self.history['train_loss'].append(avg_train_loss)
            self.history['train_mae'].append(avg_train_mae)
            
            if (epoch + 1) % 5 == 0:
                logger.info(
                    f"العصر {epoch+1}/{epochs} - "
                    f"خسارة التدريب: {avg_train_loss:.6f}, "
                    f"MAE: {avg_train_mae:.6f}"
                    + (f", خسارة التحقق: {val_loss:.6f}, MAE: {val_mae:.6f}" if val_loss else "")
                )
                
        return self.history
    
    def evaluate(self, data_loader: DataLoader) -> Tuple[float, float]:
        """تقييم النموذج"""
        self.model.eval()
        losses = []
        maes = []
        
        with torch.no_grad():
            for batch_X, batch_y in data_loader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)
                
                outputs = self.model(batch_X)
                loss = self.criterion(outputs, batch_y)
                
                losses.append(loss.item())
                maes.append(torch.abs(outputs - batch_y).mean().item())
                
        return np.mean(losses), np.mean(maes)
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        التنبؤ
        
        Args:
            X: بيانات الإدخال بالشكل (samples, sequence_length, features)
            
        Returns:
            التنبؤات
        """
        self.model.eval()
        
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X).to(self.device)
            predictions = self.model(X_tensor).cpu().numpy()
            
        return predictions.flatten()
    
    def predict_single(self, X: np.ndarray) -> float:
        """تنبؤ بعينة واحدة"""
        if len(X.shape) == 2:
            X = X.reshape(1, X.shape[0], X.shape[1])
        return self.predict(X)[0]
    
    def save_model(self, path: str):
        """حفظ النموذج"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'history': self.history,
            'config': {
                'input_dim': self.model.lstm.input_size,
                'hidden_dim': self.model.hidden_dim,
                'num_layers': self.model.num_layers,
                'dropout': self.model.dropout.p
            }
        }, path)
        
        logger.info(f"تم حفظ النموذج في {path}")
        
    def load_model(self, path: str):
        """تحميل النموذج"""
        checkpoint = torch.load(path, map_location=self.device)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.history = checkpoint.get('history', {})
        
        logger.info(f"تم تحميل النموذج من {path}")
        
    def get_model_summary(self) -> dict:
        """الحصول على ملخص النموذج"""
        total_params = sum(p.numel() for p in self.model.parameters())
        trainable_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        
        return {
            'total_parameters': total_params,
            'trainable_parameters': trainable_params,
            'model_architecture': str(self.model),
            'device': self.device
        }


class HybridTransformerLSTM(nn.Module):
    """
    نموذج هجين Transformer + LSTM (متقدم)
    """
    
    def __init__(
        self,
        input_dim: int,
        d_model: int = 128,
        nhead: int = 8,
        num_encoder_layers: int = 4,
        lstm_hidden: int = 128,
        lstm_layers: int = 2,
        output_dim: int = 1,
        dropout: float = 0.2
    ):
        super(HybridTransformerLSTM, self).__init__()
        
        # طبقة التضمين
        self.embedding = nn.Linear(input_dim, d_model)
        self.pos_encoder = PositionalEncoding(d_model, dropout)
        
        # Transformer Encoder
        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=d_model * 4,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layers,
            num_layers=num_encoder_layers
        )
        
        # LSTM
        self.lstm = nn.LSTM(
            input_size=d_model,
            hidden_size=lstm_hidden,
            num_layers=lstm_layers,
            batch_first=True,
            dropout=dropout if lstm_layers > 1 else 0
        )
        
        # الطبقات الكاملة
        self.fc = nn.Sequential(
            nn.Linear(lstm_hidden, lstm_hidden // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(lstm_hidden // 2, output_dim)
        )
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # التضمين والترميز الموضعي
        x = self.embedding(x)
        x = self.pos_encoder(x)
        
        # Transformer
        x = self.transformer_encoder(x)
        
        # LSTM
        lstm_out, (hidden, _) = self.lstm(x)
        
        # آخر مخفي
        out = self.fc(hidden[-1])
        
        return out


class PositionalEncoding(nn.Module):
    """الترميز الموضعي للـ Transformer"""
    
    def __init__(self, d_model: int, dropout: float = 0.1, max_len: int = 5000):
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-np.log(10000.0) / d_model))
        
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        
        self.register_buffer('pe', pe)
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.pe[:x.size(1), :].transpose(0, 1)
        return self.dropout(x)
