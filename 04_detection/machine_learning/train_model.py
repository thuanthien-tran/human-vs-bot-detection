"""
Train Machine Learning Model để phát hiện Bot
Sử dụng Random Forest, Logistic Regression, SVM
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
import joblib
import os

class BotDetectionModel:
    """Class để train và đánh giá mô hình phát hiện bot"""
    
    def __init__(self):
        self.models = {}
        self.scaler = StandardScaler()
        self.feature_columns = None
    
    def load_data(self, features_file, labels_file=None):
        """
        Load dữ liệu features
        
        Args:
            features_file: File CSV chứa features
            labels_file: File CSV chứa labels (nếu tách riêng)
        """
        print(f"[INFO] Dang load du lieu tu: {features_file}")
        
        self.df = pd.read_csv(features_file)
        
        # Nếu có file labels riêng
        if labels_file:
            labels_df = pd.read_csv(labels_file)
            # Merge với features
            self.df = pd.merge(self.df, labels_df, on='ip', how='inner')
        
        # Kiểm tra có cột label không
        if 'label' not in self.df.columns:
            print("⚠️  Cảnh báo: Không tìm thấy cột 'label'. Cần label dữ liệu trước.")
            return False
        
        print(f"[OK] Da load {len(self.df)} samples")
        print(f"   Human: {len(self.df[self.df['label'] == 'human'])}")
        print(f"   Bot: {len(self.df[self.df['label'] == 'bot'])}")
        
        return True
    
    def prepare_features(self):
        """Chuẩn bị features cho training"""
        # Loại bỏ các cột không phải feature (bao gồm cả string columns)
        exclude_cols = ['ip', 'label', 'url', 'request_id']
        self.feature_columns = [col for col in self.df.columns if col not in exclude_cols]
        
        X = self.df[self.feature_columns].copy()
        y = self.df['label'].copy()
        
        # Convert label thành số (0 = human, 1 = bot)
        y = (y == 'bot').astype(int)
        
        # Chỉ giữ các cột numeric
        numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
        X = X[numeric_cols]
        self.feature_columns = numeric_cols
        
        # Handle missing values
        X = X.fillna(X.mean())
        
        # Normalize features
        X_scaled = self.scaler.fit_transform(X)
        
        return X_scaled, y
    
    def train_random_forest(self, X, y, test_size=0.2):
        """Train Random Forest model"""
        print("\n[INFO] Training Random Forest...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Hyperparameter tuning
        param_grid = {
            'n_estimators': [50, 100, 200],
            'max_depth': [10, 20, None],
            'min_samples_split': [2, 5, 10]
        }
        
        rf = RandomForestClassifier(random_state=42)
        grid_search = GridSearchCV(rf, param_grid, cv=5, scoring='f1', n_jobs=-1)
        grid_search.fit(X_train, y_train)
        
        best_rf = grid_search.best_estimator_
        self.models['random_forest'] = best_rf
        
        # Evaluate
        y_pred = best_rf.predict(X_test)
        self._evaluate_model('Random Forest', y_test, y_pred)
        
        return best_rf
    
    def train_logistic_regression(self, X, y, test_size=0.2):
        """Train Logistic Regression model"""
        print("\n[INFO] Training Logistic Regression...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Train
        lr = LogisticRegression(random_state=42, max_iter=1000)
        lr.fit(X_train, y_train)
        self.models['logistic_regression'] = lr
        
        # Evaluate
        y_pred = lr.predict(X_test)
        self._evaluate_model('Logistic Regression', y_test, y_pred)
        
        return lr
    
    def train_svm(self, X, y, test_size=0.2):
        """Train SVM model"""
        print("\n[INFO] Training SVM...")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Train (SVM có thể chậm với dataset lớn)
        svm = SVC(kernel='rbf', random_state=42, probability=True)
        svm.fit(X_train, y_train)
        self.models['svm'] = svm
        
        # Evaluate
        y_pred = svm.predict(X_test)
        self._evaluate_model('SVM', y_test, y_pred)
        
        return svm
    
    def _evaluate_model(self, model_name, y_true, y_pred):
        """Đánh giá mô hình"""
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, zero_division=0)
        recall = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        
        print(f"\n[RESULT] Ket qua {model_name}:")
        print(f"   Accuracy:  {accuracy:.4f}")
        print(f"   Precision: {precision:.4f}")
        print(f"   Recall:    {recall:.4f}")
        print(f"   F1-score:  {f1:.4f}")
        
        print(f"\n[INFO] Confusion Matrix:")
        cm = confusion_matrix(y_true, y_pred)
        print(f"   True Negatives:  {cm[0][0]}")
        print(f"   False Positives: {cm[0][1]}")
        print(f"   False Negatives: {cm[1][0]}")
        print(f"   True Positives:  {cm[1][1]}")
    
    def save_models(self, output_dir='models'):
        """Lưu các mô hình đã train"""
        os.makedirs(output_dir, exist_ok=True)
        
        for model_name, model in self.models.items():
            filename = os.path.join(output_dir, f'{model_name}.pkl')
            joblib.dump(model, filename)
            print(f"[OK] Da luu {model_name} vao: {filename}")
        
        # Lưu scaler
        scaler_file = os.path.join(output_dir, 'scaler.pkl')
        joblib.dump(self.scaler, scaler_file)
        print(f"[OK] Da luu scaler vao: {scaler_file}")
        
        # Lưu feature columns
        import json
        features_file = os.path.join(output_dir, 'feature_columns.json')
        with open(features_file, 'w') as f:
            json.dump(self.feature_columns, f)
        print(f"[OK] Da luu feature columns vao: {features_file}")

def main():
    """Example usage"""
    # Đường dẫn đến file features (đã có label)
    # Từ 04_detection/machine_learning cần lên 2 cấp để đến root
    # Sử dụng features_by_request.csv (nhiều samples hơn)
    features_file = "../../03_feature_engineering/output/features_by_request.csv"
    
    # Tạo model trainer
    trainer = BotDetectionModel()
    
    # Load data
    if not trainer.load_data(features_file):
        print("[ERROR] Khong the load du lieu. Hay kiem tra lai file va label.")
        return
    
    # Prepare features
    X, y = trainer.prepare_features()
    
    # Train các models
    trainer.train_logistic_regression(X, y)
    trainer.train_random_forest(X, y)
    # trainer.train_svm(X, y)  # Uncomment nếu muốn train SVM (có thể chậm)
    
    # Lưu models
    trainer.save_models()

if __name__ == "__main__":
    main()
