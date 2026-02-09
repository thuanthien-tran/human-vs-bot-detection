"""
Script để thêm label vào features.csv dựa trên IP và User-Agent
"""

import pandas as pd
import json
import os

# Đường dẫn files
features_file = "output/features.csv"
log_file = "../01_web_server/logs/access.log"
labeled_logs_file = "../02_data_collection/dataset/labeled_logs.jsonl"
output_file = "output/features.csv"

print("[INFO] Dang them label vao features...")

# Load features
if not os.path.exists(features_file):
    print(f"[ERROR] File {features_file} khong ton tai!")
    exit(1)

features_df = pd.read_csv(features_file)
print(f"[INFO] Da load {len(features_df)} IPs tu features.csv")

# Load labeled logs để map IP -> label
ip_to_label = {}
ip_to_requests = {}

# Thử đọc từ labeled_logs.jsonl trước
if os.path.exists(labeled_logs_file):
    print(f"[INFO] Doc label tu: {labeled_logs_file}")
    with open(labeled_logs_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    log_entry = json.loads(line.strip())
                    ip = log_entry.get('ip')
                    label = log_entry.get('label')
                    
                    if ip and label:
                        # Nếu IP chưa có hoặc đã có nhưng muốn ưu tiên bot
                        if ip not in ip_to_label:
                            ip_to_label[ip] = label
                            ip_to_requests[ip] = 1
                        else:
                            ip_to_requests[ip] += 1
                            # Nếu có bot trong requests thì label là bot
                            if label == 'bot':
                                ip_to_label[ip] = 'bot'
                except:
                    continue
else:
    # Nếu không có labeled_logs, đọc từ access.log và tự label
    print(f"[INFO] Doc tu access.log va tu dong label...")
    with open(log_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try:
                    log_entry = json.loads(line.strip())
                    ip = log_entry.get('ip')
                    user_agent = log_entry.get('user_agent', '').lower()
                    
                    if ip:
                        # Logic label
                        if 'bot' in user_agent or 'python' in user_agent or 'scrapy' in user_agent or 'curl' in user_agent:
                            label = 'bot'
                        else:
                            label = 'human'
                        
                        if ip not in ip_to_label:
                            ip_to_label[ip] = label
                            ip_to_requests[ip] = 1
                        else:
                            ip_to_requests[ip] += 1
                            if label == 'bot':
                                ip_to_label[ip] = 'bot'
                except:
                    continue

print(f"[INFO] Da tim thay {len(ip_to_label)} IPs voi label")

# Thêm label vào features
features_df['label'] = features_df['ip'].map(ip_to_label).fillna('unknown')

# Thống kê
human_count = len(features_df[features_df['label'] == 'human'])
bot_count = len(features_df[features_df['label'] == 'bot'])
unknown_count = len(features_df[features_df['label'] == 'unknown'])

print(f"\n[INFO] Thong ke label:")
print(f"  Human: {human_count}")
print(f"  Bot: {bot_count}")
print(f"  Unknown: {unknown_count}")

# Nếu có IP unknown, thử label dựa trên features
if unknown_count > 0:
    print(f"\n[INFO] Dang label IPs unknown dua tren features...")
    for idx, row in features_df[features_df['label'] == 'unknown'].iterrows():
        ip = row['ip']
        # Label dựa trên đặc điểm bot
        if (row.get('requests_per_second', 0) > 5 or 
            row.get('failed_requests_ratio', 0) > 0.3 or
            row.get('burst_score', 0) > 0.5):
            features_df.at[idx, 'label'] = 'bot'
        else:
            features_df.at[idx, 'label'] = 'human'
    
    print(f"[OK] Da label xong IPs unknown")

# Lưu lại
features_df.to_csv(output_file, index=False)
print(f"\n[OK] Da luu features voi label vao: {output_file}")

# Thống kê cuối cùng
print(f"\n[INFO] Thong ke cuoi cung:")
print(f"  Human: {len(features_df[features_df['label'] == 'human'])}")
print(f"  Bot: {len(features_df[features_df['label'] == 'bot'])}")
