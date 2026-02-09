import json
import os
from datetime import datetime

# Đọc log
log_file = "01_web_server/logs/access.log"
output_dir = "02_data_collection/dataset"
labeled_file = os.path.join(output_dir, "labeled_logs.jsonl")

# Tạo thư mục output nếu chưa có
os.makedirs(output_dir, exist_ok=True)

# Định nghĩa các từ khóa để nhận diện bot
BOT_KEYWORDS = [
    'bot', 'python', 'scrapy', 'curl', 'requests', 
    'bruteforcebot', 'crawler', 'spider', 'scraper'
]

# Định nghĩa các từ khóa để nhận diện human (browser thật)
HUMAN_KEYWORDS = [
    'mozilla', 'chrome', 'firefox', 'safari', 'edge', 
    'opera', 'webkit', 'gecko'
]

def classify_traffic(log_entry):
    """Phân loại traffic dựa trên User-Agent và các đặc điểm khác"""
    user_agent = log_entry.get('user_agent', '').lower()
    
    # Kiểm tra bot keywords
    for keyword in BOT_KEYWORDS:
        if keyword in user_agent:
            return 'bot'
    
    # Kiểm tra human keywords (browser thật)
    has_browser = any(keyword in user_agent for keyword in HUMAN_KEYWORDS)
    
    # Nếu có browser keywords và không có bot keywords -> human
    if has_browser:
        return 'human'
    
    # Mặc định: nếu không rõ ràng, phân tích thêm
    # Bot thường có User-Agent ngắn hoặc không có browser signature
    if len(user_agent) < 20 or 'python' in user_agent or 'requests' in user_agent:
        return 'bot'
    
    # Mặc định là human nếu không chắc chắn
    return 'human'

# Đếm số lượng
bot_count = 0
human_count = 0
total_count = 0

print("[INFO] Bat dau label du lieu...")
print(f"[INFO] Doc log tu: {log_file}")

with open(log_file, 'r', encoding='utf-8') as f_in, \
     open(labeled_file, 'w', encoding='utf-8') as f_out:
    
    for line in f_in:
        if line.strip():
            try:
                log_entry = json.loads(line.strip())
                
                # Phân loại traffic
                label = classify_traffic(log_entry)
                log_entry['label'] = label
                
                # Đếm
                if label == 'bot':
                    bot_count += 1
                else:
                    human_count += 1
                total_count += 1
                
                # Ghi vào file
                f_out.write(json.dumps(log_entry) + '\n')
                
            except Exception as e:
                print(f"[WARNING] Loi khi xu ly dong: {e}")
                continue

print(f"\n[OK] Da label xong du lieu!")
print(f"[INFO] Tong so requests: {total_count}")
print(f"[INFO] Bot traffic: {bot_count} ({bot_count/total_count*100:.1f}%)")
print(f"[INFO] Human traffic: {human_count} ({human_count/total_count*100:.1f}%)")
print(f"[INFO] File da luu: {labeled_file}")