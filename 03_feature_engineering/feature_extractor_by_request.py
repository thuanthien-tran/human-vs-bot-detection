"""
Feature Extractor - Trích xuất features cho TỪNG REQUEST thay vì group theo IP
Phù hợp khi tất cả requests đều từ cùng một IP (localhost)
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime
from collections import Counter
import math
import os

class FeatureExtractorByRequest:
    """Class để trích xuất features cho từng request"""
    
    def __init__(self, log_file, window_size=10):
        """
        Khởi tạo với file log
        
        Args:
            log_file: Đường dẫn đến file log (JSON lines format)
            window_size: Số requests để tính features (sliding window)
        """
        self.log_file = log_file
        self.window_size = window_size
        self.df = None
        self.features_df = None
    
    def load_logs(self):
        """Load và parse log file"""
        print(f"[INFO] Dang load log tu: {self.log_file}")
        
        logs = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        log_entry = json.loads(line.strip())
                        logs.append(log_entry)
                    except json.JSONDecodeError:
                        continue
        
        self.df = pd.DataFrame(logs)
        
        # Convert timestamp to datetime
        if 'timestamp' in self.df.columns:
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        
        # Sort by timestamp
        self.df = self.df.sort_values('timestamp').reset_index(drop=True)
        
        print(f"[OK] Da load {len(self.df)} log entries")
        return self.df
    
    def extract_features_by_window(self):
        """Trích xuất features cho từng request sử dụng sliding window"""
        if self.df is None:
            self.load_logs()
        
        print(f"[INFO] Dang trich xuat features cho tung request (window size: {self.window_size})...")
        
        features_list = []
        
        # Sử dụng sliding window để tính features
        for i in range(len(self.df)):
            # Lấy window của requests xung quanh request hiện tại
            start_idx = max(0, i - self.window_size // 2)
            end_idx = min(len(self.df), i + self.window_size // 2 + 1)
            
            window_df = self.df.iloc[start_idx:end_idx].copy()
            current_request = self.df.iloc[i]
            
            # Tính features cho request hiện tại dựa trên window
            features = self._calculate_features(window_df, current_request, i)
            features_list.append(features)
        
        self.features_df = pd.DataFrame(features_list)
        print(f"[OK] Da trich xuat features cho {len(self.features_df)} requests")
        
        return self.features_df
    
    def _calculate_features(self, window_df, current_request, idx):
        """Tính toán các features cho một request"""
        window_df = window_df.sort_values('timestamp')
        
        # 1. Requests per second trong window
        if len(window_df) > 1:
            time_span = (window_df['timestamp'].max() - window_df['timestamp'].min()).total_seconds()
            requests_per_second = len(window_df) / max(time_span, 0.1)
        else:
            requests_per_second = 0
        
        # 2. Average time interval trong window
        if len(window_df) > 1:
            time_diffs = window_df['timestamp'].diff().dt.total_seconds().dropna()
            avg_time_interval = time_diffs.mean() if len(time_diffs) > 0 else 0
            time_interval_variance = time_diffs.std() if len(time_diffs) > 1 else 0
        else:
            avg_time_interval = 0
            time_interval_variance = 0
        
        # 3. User-Agent entropy trong window
        user_agents = window_df['user_agent'].value_counts()
        user_agent_entropy = self._calculate_entropy(user_agents)
        
        # 4. Unique URLs ratio trong window
        unique_urls_ratio = window_df['url'].nunique() / len(window_df) if len(window_df) > 0 else 0
        
        # 5. Failed requests ratio trong window
        failed_requests = len(window_df[window_df['status_code'] >= 400])
        failed_requests_ratio = failed_requests / len(window_df) if len(window_df) > 0 else 0
        
        # 6. Time since first request in window
        if len(window_df) > 0:
            session_duration = (current_request['timestamp'] - window_df['timestamp'].min()).total_seconds()
        else:
            session_duration = 0
        
        # 7. Click depth (số URL unique trong window)
        click_depth = window_df['url'].nunique()
        
        # 8. Status code của request hiện tại
        status_200_ratio = 1.0 if current_request['status_code'] == 200 else 0.0
        status_404_ratio = 1.0 if current_request['status_code'] == 404 else 0.0
        status_403_ratio = 1.0 if current_request['status_code'] == 403 else 0.0
        
        # 9. Referer presence
        referer = current_request.get('referer', '')
        referer_presence = 1.0 if referer and referer != 'Direct' else 0.0
        
        # 10. Request method
        post_ratio = 1.0 if current_request['method'] == 'POST' else 0.0
        
        # 11. URL pattern regularity trong window
        url_pattern_regularity = self._calculate_url_pattern_regularity(window_df)
        
        # 12. Average response time trong window
        avg_response_time = window_df['response_time_ms'].mean() if 'response_time_ms' in window_df.columns else 0
        
        # 13. Session entropy trong window
        session_entropy = self._calculate_session_entropy(window_df)
        
        # 14. Burst score trong window
        burst_score = self._calculate_burst_score(window_df)
        
        # Label từ log entry
        label = current_request.get('label', 'unknown')
        
        return {
            'request_id': idx,
            'ip': current_request.get('ip', 'unknown'),
            'url': current_request.get('url', ''),
            'requests_per_second': requests_per_second,
            'avg_time_interval': avg_time_interval,
            'time_interval_variance': time_interval_variance,
            'user_agent_entropy': user_agent_entropy,
            'unique_urls_ratio': unique_urls_ratio,
            'failed_requests_ratio': failed_requests_ratio,
            'session_duration': session_duration,
            'click_depth': click_depth,
            'status_200_ratio': status_200_ratio,
            'status_404_ratio': status_404_ratio,
            'status_403_ratio': status_403_ratio,
            'referer_presence': referer_presence,
            'post_ratio': post_ratio,
            'url_pattern_regularity': url_pattern_regularity,
            'avg_response_time': avg_response_time,
            'session_entropy': session_entropy,
            'burst_score': burst_score,
            'label': label
        }
    
    def _calculate_entropy(self, value_counts):
        """Tính entropy của một distribution"""
        if len(value_counts) == 0:
            return 0
        
        probabilities = value_counts / value_counts.sum()
        entropy = -sum(p * math.log2(p) for p in probabilities if p > 0)
        return entropy
    
    def _calculate_url_pattern_regularity(self, group):
        """Tính tính đều đặn của URL pattern"""
        urls = group['url'].tolist()
        
        if len(urls) < 2:
            return 0
        
        sequential_count = 0
        for i in range(len(urls) - 1):
            import re
            nums1 = re.findall(r'\d+', urls[i])
            nums2 = re.findall(r'\d+', urls[i+1])
            
            if nums1 and nums2:
                try:
                    if abs(int(nums1[-1]) - int(nums2[-1])) == 1:
                        sequential_count += 1
                except:
                    pass
        
        regularity = sequential_count / (len(urls) - 1) if len(urls) > 1 else 0
        return regularity
    
    def _calculate_session_entropy(self, group):
        """Tính Session Entropy"""
        if len(group) == 0:
            return 0
        
        url_counts = group['url'].value_counts()
        url_entropy = self._calculate_entropy(url_counts)
        
        status_counts = group['status_code'].value_counts()
        status_entropy = self._calculate_entropy(status_counts)
        
        method_counts = group['method'].value_counts()
        method_entropy = self._calculate_entropy(method_counts)
        
        session_entropy = (url_entropy * 0.5 + status_entropy * 0.3 + method_entropy * 0.2)
        return session_entropy
    
    def _calculate_burst_score(self, group, burst_threshold=1.0):
        """Tính Burst Request Score"""
        if len(group) < 2:
            return 0
        
        group = group.sort_values('timestamp')
        time_diffs = group['timestamp'].diff().dt.total_seconds().dropna()
        burst_requests = (time_diffs < burst_threshold).sum()
        burst_score = burst_requests / len(time_diffs) if len(time_diffs) > 0 else 0
        return burst_score
    
    def save_features(self, output_file):
        """Lưu features vào file CSV"""
        if self.features_df is None:
            print("[ERROR] Chua co features de luu. Hay chay extract_features_by_window() truoc.")
            return
        
        self.features_df.to_csv(output_file, index=False)
        print(f"[OK] Da luu features vao: {output_file}")

def main():
    """Example usage"""
    # Đường dẫn đến file log (có label)
    log_file = "../02_data_collection/dataset/labeled_logs.jsonl"
    if not os.path.exists(log_file):
        log_file = "../01_web_server/logs/access.log"
    
    output_file = "output/features_by_request.csv"
    
    # Tạo extractor
    extractor = FeatureExtractorByRequest(log_file, window_size=10)
    
    # Load logs
    extractor.load_logs()
    
    # Extract features
    features_df = extractor.extract_features_by_window()
    
    # Hiển thị thống kê
    print("\n[INFO] Thong ke:")
    print(f"Tong so requests: {len(features_df)}")
    if 'label' in features_df.columns:
        print(f"Human: {len(features_df[features_df['label']=='human'])}")
        print(f"Bot: {len(features_df[features_df['label']=='bot'])}")
    
    # Lưu vào file
    os.makedirs("output", exist_ok=True)
    extractor.save_features(output_file)

if __name__ == "__main__":
    main()
