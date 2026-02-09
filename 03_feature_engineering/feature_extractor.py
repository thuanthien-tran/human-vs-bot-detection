"""
Feature Extractor - Trích xuất đặc trưng hành vi từ log
Tính toán các features quan trọng để phân biệt Human vs Bot
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime
from collections import Counter
import math

class FeatureExtractor:
    """Class để trích xuất features từ log"""
    
    def __init__(self, log_file):
        """
        Khởi tạo với file log
        
        Args:
            log_file: Đường dẫn đến file log (JSON lines format)
        """
        self.log_file = log_file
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
        
        print(f"[OK] Da load {len(self.df)} log entries")
        return self.df
    
    def extract_features_by_ip(self):
        """Trích xuất features theo IP address"""
        if self.df is None:
            self.load_logs()
        
        print("[INFO] Dang trich xuat features theo IP...")
        
        features_list = []
        
        # Group by IP
        for ip, group in self.df.groupby('ip'):
            features = self._calculate_features(group, ip)
            features_list.append(features)
        
        self.features_df = pd.DataFrame(features_list)
        print(f"[OK] Da trich xuat features cho {len(self.features_df)} IPs")
        
        return self.features_df
    
    def _calculate_features(self, group, ip):
        """Tính toán các features cho một IP"""
        group = group.sort_values('timestamp')
        
        # 1. Requests per second
        time_span = (group['timestamp'].max() - group['timestamp'].min()).total_seconds()
        requests_per_second = len(group) / max(time_span, 1)
        
        # 2. Average time interval
        if len(group) > 1:
            time_diffs = group['timestamp'].diff().dt.total_seconds().dropna()
            avg_time_interval = time_diffs.mean()
            time_interval_variance = time_diffs.std() if len(time_diffs) > 1 else 0
        else:
            avg_time_interval = 0
            time_interval_variance = 0
        
        # 3. User-Agent entropy
        user_agents = group['user_agent'].value_counts()
        user_agent_entropy = self._calculate_entropy(user_agents)
        
        # 4. Unique URLs ratio
        unique_urls_ratio = group['url'].nunique() / len(group)
        
        # 5. Failed requests ratio
        failed_requests = len(group[group['status_code'] >= 400])
        failed_requests_ratio = failed_requests / len(group)
        
        # 6. Session duration (seconds)
        session_duration = (group['timestamp'].max() - group['timestamp'].min()).total_seconds()
        
        # 7. Click depth (max depth from homepage)
        click_depth = self._calculate_click_depth(group)
        
        # 8. Status code distribution
        status_200_ratio = len(group[group['status_code'] == 200]) / len(group)
        status_404_ratio = len(group[group['status_code'] == 404]) / len(group)
        status_403_ratio = len(group[group['status_code'] == 403]) / len(group)
        
        # 9. Referer presence
        has_referer = group['referer'].notna() & (group['referer'] != 'Direct')
        referer_presence = has_referer.sum() / len(group)
        
        # 10. Request method ratio
        get_requests = len(group[group['method'] == 'GET'])
        post_requests = len(group[group['method'] == 'POST'])
        post_ratio = post_requests / len(group) if len(group) > 0 else 0
        
        # 11. URL pattern regularity (simplified)
        url_pattern_regularity = self._calculate_url_pattern_regularity(group)
        
        # 12. Average response time
        avg_response_time = group['response_time_ms'].mean() if 'response_time_ms' in group.columns else 0
        
        # 13. Session entropy - Đo độ đa dạng của session
        session_entropy = self._calculate_session_entropy(group)
        
        # 14. Burst request score - Phát hiện các đợt request nhanh (burst)
        burst_score = self._calculate_burst_score(group)
        
        return {
            'ip': ip,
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
            'total_requests': len(group)
        }
    
    def _calculate_entropy(self, value_counts):
        """Tính entropy của một distribution"""
        if len(value_counts) == 0:
            return 0
        
        probabilities = value_counts / value_counts.sum()
        entropy = -sum(p * math.log2(p) for p in probabilities if p > 0)
        return entropy
    
    def _calculate_click_depth(self, group):
        """Tính độ sâu click từ homepage"""
        # Đơn giản: đếm số URL khác nhau đã truy cập
        # Có thể cải thiện bằng cách phân tích URL structure
        return group['url'].nunique()
    
    def _calculate_url_pattern_regularity(self, group):
        """Tính tính đều đặn của URL pattern"""
        urls = group['url'].tolist()
        
        # Đơn giản: kiểm tra xem URLs có theo pattern không
        # Ví dụ: /product/1, /product/2, /product/3 -> pattern đều đặn
        
        if len(urls) < 2:
            return 0
        
        # Kiểm tra sequential pattern
        sequential_count = 0
        for i in range(len(urls) - 1):
            # Đơn giản: kiểm tra số trong URL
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
        """
        Tính Session Entropy - Đo độ đa dạng của session
        
        Session entropy cao = hành vi đa dạng (human)
        Session entropy thấp = hành vi đơn điệu (bot)
        
        Tính entropy dựa trên:
        - URL distribution
        - Status code distribution
        - Method distribution
        """
        if len(group) == 0:
            return 0
        
        # URL entropy
        url_counts = group['url'].value_counts()
        url_entropy = self._calculate_entropy(url_counts)
        
        # Status code entropy
        status_counts = group['status_code'].value_counts()
        status_entropy = self._calculate_entropy(status_counts)
        
        # Method entropy
        method_counts = group['method'].value_counts()
        method_entropy = self._calculate_entropy(method_counts)
        
        # Trung bình entropy (có thể weighted)
        session_entropy = (url_entropy * 0.5 + status_entropy * 0.3 + method_entropy * 0.2)
        
        return session_entropy
    
    def _calculate_burst_score(self, group, burst_threshold=1.0):
        """
        Tính Burst Request Score - Phát hiện các đợt request nhanh
        
        Bot thường có burst requests (nhiều requests trong thời gian ngắn)
        Human thường có request đều đặn hơn
        
        Args:
            group: DataFrame của một IP
            burst_threshold: Ngưỡng thời gian (giây) để coi là burst (mặc định: 1 giây)
        
        Returns:
            Burst score (0-1): Tỷ lệ requests nằm trong burst
        """
        if len(group) < 2:
            return 0
        
        group = group.sort_values('timestamp')
        
        # Tính time differences giữa các requests
        time_diffs = group['timestamp'].diff().dt.total_seconds().dropna()
        
        # Đếm số requests có time difference < threshold (burst)
        burst_requests = (time_diffs < burst_threshold).sum()
        
        # Burst score = tỷ lệ requests trong burst
        burst_score = burst_requests / len(time_diffs) if len(time_diffs) > 0 else 0
        
        return burst_score
    
    def save_features(self, output_file):
        """Lưu features vào file CSV"""
        if self.features_df is None:
            print("[ERROR] Chua co features de luu. Hay chay extract_features_by_ip() truoc.")
            return
        
        self.features_df.to_csv(output_file, index=False)
        print(f"[OK] Da luu features vao: {output_file}")

def main():
    """Example usage"""
    # Đường dẫn đến file log (có thể dùng labeled_logs.jsonl hoặc access.log)
    log_file = "../01_web_server/logs/access.log"
    output_file = "output/features.csv"
    
    # Tạo extractor
    extractor = FeatureExtractor(log_file)
    
    # Load logs
    extractor.load_logs()
    
    # Extract features
    features_df = extractor.extract_features_by_ip()
    
    # Hiển thị một vài dòng đầu
    print("\n[INFO] Mot vai features dau tien:")
    print(features_df.head())
    
    # Lưu vào file
    import os
    os.makedirs("output", exist_ok=True)
    extractor.save_features(output_file)

if __name__ == "__main__":
    main()
