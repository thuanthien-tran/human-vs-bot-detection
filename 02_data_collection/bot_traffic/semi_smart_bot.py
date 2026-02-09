"""
Semi-Smart Bot - Bot có khả năng giả lập hành vi người dùng một phần
Bot này có random delay nhưng vẫn crawl theo pattern
Đây là loại bot khó phát hiện hơn bot đơn giản
"""

import requests
import time
import random
from datetime import datetime

# Cấu hình
BASE_URL = "http://localhost:3000"
DELAY_MIN = 1.0   # Giây - Chậm hơn bot đơn giản nhưng vẫn nhanh hơn human
DELAY_MAX = 3.0
NUM_REQUESTS = 250

# User-Agent giống browser thật hơn
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

# URLs để crawl (theo pattern nhưng có thể có biến thể)
BASE_URLS = [
    "/",
    "/product/",
    "/search?q=",
    "/api/data"
]

# Search queries để tạo biến thể
SEARCH_QUERIES = ["test", "product", "item", "search", "query", "demo"]

def crawl_with_pattern():
    """Crawl với pattern nhưng có random delay"""
    session = requests.Session()
    
    # Bắt đầu từ homepage
    url = BASE_URL + "/"
    headers = {'User-Agent': random.choice(USER_AGENTS)}
    
    try:
        response = session.get(url, headers=headers, timeout=5)
        print(f"[{datetime.now()}] GET {url} - Status: {response.status_code}")
    except Exception as e:
        print(f"[{datetime.now()}] Error: {e}")
    
    # Random delay đầu tiên
    time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
    
    # Crawl các product theo pattern (1, 2, 3, ...)
    for product_id in range(1, 50):  # Crawl 50 products
        url = BASE_URL + f"/product/{product_id}"
        headers = {'User-Agent': random.choice(USER_AGENTS)}
        
        try:
            response = session.get(url, headers=headers, timeout=5)
            print(f"[{datetime.now()}] GET {url} - Status: {response.status_code}")
        except Exception as e:
            print(f"[{datetime.now()}] Error crawling {url}: {e}")
        
        # Random delay giữa các request (nhưng vẫn theo pattern)
        delay = random.uniform(DELAY_MIN, DELAY_MAX)
        time.sleep(delay)
        
        # Thỉnh thoảng truy cập search (để tạo biến thể nhỏ)
        if product_id % 10 == 0:
            query = random.choice(SEARCH_QUERIES)
            search_url = BASE_URL + f"/search?q={query}"
            headers = {'User-Agent': random.choice(USER_AGENTS)}
            
            try:
                response = session.get(search_url, headers=headers, timeout=5)
                print(f"[{datetime.now()}] GET {search_url} - Status: {response.status_code}")
            except Exception as e:
                print(f"[{datetime.now()}] Error: {e}")
            
            time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
    
    # Thỉnh thoảng quay lại homepage
    if random.random() < 0.3:
        url = BASE_URL + "/"
        headers = {'User-Agent': random.choice(USER_AGENTS)}
        try:
            response = session.get(url, headers=headers, timeout=5)
            print(f"[{datetime.now()}] GET {url} - Status: {response.status_code}")
        except Exception as e:
            print(f"[{datetime.now()}] Error: {e}")

def main():
    """Chạy semi-smart bot"""
    print(f"[BOT] Bat dau Semi-Smart Bot")
    print(f"[BOT] Target: {BASE_URL}")
    print(f"[BOT] Delay: {DELAY_MIN}-{DELAY_MAX} giay (random)")
    print(f"[BOT] Dac diem: Random delay nhung van crawl theo pattern")
    print(f"[BOT] So requests du kien: ~{NUM_REQUESTS}\n")
    
    crawl_with_pattern()
    
    print(f"\n[OK] Hoan thanh! Bot da crawl voi pattern nhung co random delay")

if __name__ == "__main__":
    main()
