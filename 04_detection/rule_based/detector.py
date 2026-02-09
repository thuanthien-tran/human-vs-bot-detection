"""
Rule-based Bot Detection
Phát hiện bot dựa trên các quy tắc được định nghĩa trước
"""

import pandas as pd
import numpy as np

class RuleBasedDetector:
    """Rule-based detector để phát hiện bot"""
    
    def __init__(self):
        """Khởi tạo với các rules mặc định"""
        self.rules = self._initialize_rules()
    
    def _initialize_rules(self):
        """Khởi tạo các rules phát hiện bot"""
        rules = {
            'high_request_rate': {
                'threshold': 5.0,  # requests/second
                'description': 'Requests per second quá cao'
            },
            'low_time_variance': {
                'threshold': 0.5,  # variance của time interval
                'description': 'Time interval quá đều đặn (variance thấp)'
            },
            'high_failed_ratio': {
                'threshold': 0.3,  # tỷ lệ failed requests
                'description': 'Tỷ lệ failed requests cao (có thể brute force)'
            },
            'short_session': {
                'threshold': 30,  # giây
                'description': 'Session quá ngắn (< 30 giây)'
            },
            'low_url_diversity': {
                'threshold': 0.2,  # unique URLs ratio
                'description': 'Tỷ lệ URL duy nhất thấp (lặp lại nhiều)'
            },
            'low_user_agent_entropy': {
                'threshold': 0.5,  # entropy
                'description': 'User-Agent entropy thấp (giống nhau)'
            },
            'high_pattern_regularity': {
                'threshold': 0.7,  # URL pattern regularity
                'description': 'URL pattern quá đều đặn (theo pattern)'
            },
            'no_referer': {
                'threshold': 0.1,  # referer presence
                'description': 'Không có referer (direct access)'
            },
            'low_session_entropy': {
                'threshold': 2.0,  # session entropy
                'description': 'Session entropy thấp (hành vi đơn điệu)'
            },
            'high_burst_score': {
                'threshold': 0.5,  # burst score
                'description': 'Burst score cao (nhiều requests trong thời gian ngắn)'
            }
        }
        return rules
    
    def detect(self, features_df, voting_threshold=3):
        """
        Phát hiện bot dựa trên rules
        
        Args:
            features_df: DataFrame chứa features
            voting_threshold: Số rules phải match để coi là bot (mặc định: 3)
        
        Returns:
            DataFrame với cột 'predicted_label' và 'confidence'
        """
        result_df = features_df.copy()
        result_df['matched_rules'] = 0
        result_df['matched_rule_names'] = ''
        result_df['predicted_label'] = 'human'
        result_df['confidence'] = 0.0
        
        for idx, row in features_df.iterrows():
            matched_rules = []
            
            # Rule 1: High request rate
            if row.get('requests_per_second', 0) > self.rules['high_request_rate']['threshold']:
                matched_rules.append('high_request_rate')
            
            # Rule 2: Low time variance
            if row.get('time_interval_variance', float('inf')) < self.rules['low_time_variance']['threshold']:
                matched_rules.append('low_time_variance')
            
            # Rule 3: High failed requests ratio
            if row.get('failed_requests_ratio', 0) > self.rules['high_failed_ratio']['threshold']:
                matched_rules.append('high_failed_ratio')
            
            # Rule 4: Short session
            if row.get('session_duration', float('inf')) < self.rules['short_session']['threshold']:
                matched_rules.append('short_session')
            
            # Rule 5: Low URL diversity
            if row.get('unique_urls_ratio', 1) < self.rules['low_url_diversity']['threshold']:
                matched_rules.append('low_url_diversity')
            
            # Rule 6: Low User-Agent entropy
            if row.get('user_agent_entropy', float('inf')) < self.rules['low_user_agent_entropy']['threshold']:
                matched_rules.append('low_user_agent_entropy')
            
            # Rule 7: High pattern regularity
            if row.get('url_pattern_regularity', 0) > self.rules['high_pattern_regularity']['threshold']:
                matched_rules.append('high_pattern_regularity')
            
            # Rule 8: No referer
            if row.get('referer_presence', 1) < self.rules['no_referer']['threshold']:
                matched_rules.append('no_referer')
            
            # Rule 9: Low session entropy (nếu có feature này)
            if 'session_entropy' in row and row.get('session_entropy', float('inf')) < self.rules['low_session_entropy']['threshold']:
                matched_rules.append('low_session_entropy')
            
            # Rule 10: High burst score (nếu có feature này)
            if 'burst_score' in row and row.get('burst_score', 0) > self.rules['high_burst_score']['threshold']:
                matched_rules.append('high_burst_score')
            
            # Voting: Nếu số rules match >= threshold → Bot
            num_matched = len(matched_rules)
            result_df.at[idx, 'matched_rules'] = num_matched
            result_df.at[idx, 'matched_rule_names'] = ', '.join(matched_rules)
            
            if num_matched >= voting_threshold:
                result_df.at[idx, 'predicted_label'] = 'bot'
                result_df.at[idx, 'confidence'] = min(num_matched / len(self.rules), 1.0)
            else:
                result_df.at[idx, 'predicted_label'] = 'human'
                result_df.at[idx, 'confidence'] = 1.0 - (num_matched / len(self.rules))
        
        return result_df
    
    def evaluate(self, features_df, true_labels_col='label'):
        """
        Đánh giá hiệu quả của rule-based detection
        
        Args:
            features_df: DataFrame với features và true labels
            true_labels_col: Tên cột chứa true labels
        
        Returns:
            Dictionary chứa các metrics
        """
        # Detect
        result_df = self.detect(features_df)
        
        # Convert labels to binary (0 = human, 1 = bot)
        y_true = (features_df[true_labels_col] == 'bot').astype(int)
        y_pred = (result_df['predicted_label'] == 'bot').astype(int)
        
        # Calculate metrics
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
        
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, zero_division=0)
        recall = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        
        # Tính confusion matrix với labels đầy đủ để tránh lỗi
        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        
        # Xử lý confusion matrix (có thể là 1x1 hoặc 2x2)
        if cm.shape == (2, 2):
            tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]
        elif cm.shape == (1, 1):
            # Chỉ có 1 class trong predictions
            if y_true.iloc[0] == 0:  # Human
                tn, fp, fn, tp = cm[0][0], 0, 0, 0
            else:  # Bot
                tn, fp, fn, tp = 0, 0, 0, cm[0][0]
        else:
            # Trường hợp khác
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
        
        return metrics, result_df

def main():
    """Example usage"""
    # Load features - Sử dụng features_by_request.csv (nhiều samples hơn)
    features_file = "../../03_feature_engineering/output/features_by_request.csv"
    features_df = pd.read_csv(features_file)
    
    # Tạo detector
    detector = RuleBasedDetector()
    
    # Detect
    result_df = detector.detect(features_df, voting_threshold=3)
    
    print("\n[RESULT] Ket qua Rule-based Detection:")
    print(f"Tong so requests: {len(result_df)}")
    print(f"Phat hien Bot: {len(result_df[result_df['predicted_label'] == 'bot'])}")
    print(f"Phat hien Human: {len(result_df[result_df['predicted_label'] == 'human'])}")
    
    # Evaluate (nếu có true labels)
    if 'label' in features_df.columns:
        metrics, _ = detector.evaluate(features_df)
        print("\n[METRICS] Metrics:")
        print(f"Accuracy:  {metrics['accuracy']:.4f}")
        print(f"Precision: {metrics['precision']:.4f}")
        print(f"Recall:    {metrics['recall']:.4f}")
        print(f"F1-score:  {metrics['f1_score']:.4f}")
    
    # Hiển thị một vài kết quả
    print("\n[INFO] Mot vai ket qua:")
    display_cols = ['predicted_label', 'matched_rules', 'confidence']
    if 'ip' in result_df.columns:
        display_cols.insert(0, 'ip')
    if 'request_id' in result_df.columns:
        display_cols.insert(0, 'request_id')
    print(result_df[display_cols].head(10))

if __name__ == "__main__":
    main()
