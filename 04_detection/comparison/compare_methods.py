"""
So sánh các phương pháp phát hiện Bot
Rule-based vs Machine Learning (Logistic Regression, Random Forest, SVM)
"""

import pandas as pd
import numpy as np
import sys
import os

# Add parent directories to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rule_based.detector import RuleBasedDetector
from machine_learning.train_model import BotDetectionModel
import joblib
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

class MethodComparator:
    """So sánh các phương pháp phát hiện bot"""
    
    def __init__(self, features_file):
        """
        Khởi tạo với file features
        
        Args:
            features_file: Đường dẫn đến file features CSV
        """
        self.features_file = features_file
        self.df = None
        self.results = {}
    
    def load_data(self):
        """Load dữ liệu"""
        print(f"[INFO] Dang load du lieu tu: {self.features_file}")
        self.df = pd.read_csv(self.features_file)
        
        if 'label' not in self.df.columns:
            raise ValueError("File features phai co cot 'label'")
        
        print(f"[OK] Da load {len(self.df)} samples")
        return self.df
    
    def evaluate_rule_based(self):
        """Đánh giá Rule-based detection"""
        print("\n" + "="*50)
        print("[INFO] Danh gia Rule-based Detection")
        print("="*50)
        
        detector = RuleBasedDetector()
        metrics, result_df = detector.evaluate(self.df)
        
        self.results['rule_based'] = {
            'metrics': metrics,
            'predictions': result_df['predicted_label']
        }
        
        self._print_metrics('Rule-based', metrics)
        return metrics
    
    def evaluate_ml_model(self, model_name, model_path):
        """Đánh giá ML model"""
        print("\n" + "="*50)
        print(f"[INFO] Danh gia {model_name}")
        print("="*50)
        
        # Load model
        model = joblib.load(model_path)
        scaler = joblib.load(os.path.join(os.path.dirname(model_path), 'scaler.pkl'))
        
        # Load feature columns đã train
        feature_columns_file = os.path.join(os.path.dirname(model_path), 'feature_columns.json')
        if os.path.exists(feature_columns_file):
            import json
            with open(feature_columns_file, 'r') as f:
                feature_columns = json.load(f)
        else:
            # Fallback: loại bỏ các cột không phải feature
            exclude_cols = ['ip', 'label', 'url', 'request_id']
            feature_columns = [col for col in self.df.columns if col not in exclude_cols]
            # Chỉ giữ numeric columns
            feature_columns = [col for col in feature_columns if self.df[col].dtype in ['int64', 'float64']]
        
        # Prepare features - chỉ sử dụng các features đã train
        X = self.df[feature_columns].copy()
        X = X.fillna(X.mean())
        X_scaled = scaler.transform(X)
        
        # Predict
        y_pred_proba = model.predict_proba(X_scaled)[:, 1]
        y_pred = (y_pred_proba >= 0.5).astype(int)
        
        # True labels
        y_true = (self.df['label'] == 'bot').astype(int)
        
        # Calculate metrics
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, zero_division=0)
        recall = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        
        # Tính confusion matrix với labels đầy đủ
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        
        # Xử lý confusion matrix
        if cm.shape == (2, 2):
            tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]
        elif cm.shape == (1, 1):
            if len(y_true) > 0 and y_true.iloc[0] == 0:
                tn, fp, fn, tp = cm[0][0], 0, 0, 0
            else:
                tn, fp, fn, tp = 0, 0, 0, cm[0][0]
        else:
            tn = fp = fn = tp = 0
        
        metrics = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'confusion_matrix': cm.tolist(),
            'true_negatives': int(tn),
            'false_positives': int(fp),
            'false_negatives': int(fn),
            'true_positives': int(tp)
        }
        
        self.results[model_name.lower().replace(' ', '_')] = {
            'metrics': metrics,
            'predictions': pd.Series(['bot' if p == 1 else 'human' for p in y_pred])
        }
        
        self._print_metrics(model_name, metrics)
        return metrics
    
    def _print_metrics(self, method_name, metrics):
        """In metrics ra console"""
        print(f"\n[RESULT] Ket qua {method_name}:")
        print(f"   Accuracy:  {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
        print(f"   Precision: {metrics['precision']:.4f} ({metrics['precision']*100:.2f}%)")
        print(f"   Recall:    {metrics['recall']:.4f} ({metrics['recall']*100:.2f}%)")
        print(f"   F1-score:  {metrics['f1_score']:.4f} ({metrics['f1_score']*100:.2f}%)")
        
        print(f"\n[INFO] Confusion Matrix:")
        print(f"   True Negatives:  {metrics['true_negatives']}")
        print(f"   False Positives: {metrics['false_positives']}")
        print(f"   False Negatives: {metrics['false_negatives']}")
        print(f"   True Positives:  {metrics['true_positives']}")
    
    def compare_all(self, models_dir='../machine_learning/models'):
        """So sánh tất cả các phương pháp"""
        print("\n" + "="*70)
        print("[INFO] SO SANH TAT CA CAC PHUONG PHAP")
        print("="*70)
        
        # Rule-based
        self.evaluate_rule_based()
        
        # ML Models
        model_files = {
            'Logistic Regression': 'logistic_regression.pkl',
            'Random Forest': 'random_forest.pkl',
            'SVM': 'svm.pkl'
        }
        
        for model_name, model_file in model_files.items():
            model_path = os.path.join(models_dir, model_file)
            if os.path.exists(model_path):
                try:
                    self.evaluate_ml_model(model_name, model_path)
                except Exception as e:
                    print(f"[ERROR] Khong the danh gia {model_name}: {e}")
            else:
                print(f"[WARNING] Khong tim thay model: {model_path}")
        
        # Summary table
        self._print_comparison_table()
    
    def _print_comparison_table(self):
        """In bảng so sánh"""
        print("\n" + "="*70)
        print("[INFO] BANG SO SANH TONG HOP")
        print("="*70)
        
        comparison_data = []
        for method_name, result in self.results.items():
            metrics = result['metrics']
            comparison_data.append({
                'Phuong phap': method_name.replace('_', ' ').title(),
                'Accuracy': f"{metrics['accuracy']:.4f}",
                'Precision': f"{metrics['precision']:.4f}",
                'Recall': f"{metrics['recall']:.4f}",
                'F1-score': f"{metrics['f1_score']:.4f}"
            })
        
        comparison_df = pd.DataFrame(comparison_data)
        # In bảng không có ký tự đặc biệt
        print("\n" + comparison_df.to_string(index=False))
        
        # Tìm phương pháp tốt nhất
        if len(self.results) > 0:
            print("\n[INFO] PHUONG PHAP TOT NHAT:")
            best_f1 = max(self.results.items(), key=lambda x: x[1]['metrics']['f1_score'])
            print(f"   F1-score cao nhat: {best_f1[0].replace('_', ' ').title()} ({best_f1[1]['metrics']['f1_score']:.4f})")
            
            best_accuracy = max(self.results.items(), key=lambda x: x[1]['metrics']['accuracy'])
            print(f"   Accuracy cao nhat: {best_accuracy[0].replace('_', ' ').title()} ({best_accuracy[1]['metrics']['accuracy']:.4f})")

def main():
    """Example usage"""
    # Đường dẫn đến file features - Sử dụng features_by_request.csv
    features_file = "../../03_feature_engineering/output/features_by_request.csv"
    
    # Tạo comparator
    comparator = MethodComparator(features_file)
    
    # Load data
    comparator.load_data()
    
    # So sánh tất cả
    comparator.compare_all()

if __name__ == "__main__":
    main()
