import pandas as pd

# Load features
features_df = pd.read_csv('output/features.csv')

# Load labeled logs để map IP -> label
import json
ip_to_label = {}

with open('../01_web_server/logs/access.log', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            try:
                log_entry = json.loads(line.strip())
                ip = log_entry.get('ip')
                user_agent = log_entry.get('user_agent', '').lower()
                
                if ip:
                    if 'bot' in user_agent or 'python' in user_agent or 'scrapy' in user_agent:
                        ip_to_label[ip] = 'bot'
                    else:
                        ip_to_label[ip] = 'human'
            except:
                continue

# Thêm label vào features
features_df['label'] = features_df['ip'].map(ip_to_label).fillna('unknown')

# Lưu lại
features_df.to_csv('output/features.csv', index=False)
print("✅ Đã thêm label vào features!")
print(f"Human: {len(features_df[features_df['label']=='human'])}")
print(f"Bot: {len(features_df[features_df['label']=='bot'])}")