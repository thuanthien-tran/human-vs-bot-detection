"""
Bot Crawler/Scraper - Mô phỏng bot thu thập dữ liệu
Bot này sẽ crawl liên tục với tốc độ cao, truy cập URL theo pattern
"""

import requests
import time
import random
from datetime import datetime

# Cấu hình
BASE_URL = "http://localhost:3000"
DELAY_MIN = 0.1  # Giây - Bot nhanh
DELAY_MAX = 0.5
NUM_REQUESTS = 300

# User-Agent giả mạo (bot thường không có User-Agent hợp lệ)
USER_AGENTS = [
    "Mozilla/5.0 (compatible; Bot/1.0)",
    "Python-requests/2.28.0",
    "Scrapy/2.9.0",
    "curl/7.68.0"
]

# URLs để crawl (theo pattern)
URLS_TO_CRAWL = [
    "/",
    "/product/1",
    "/product/2",
    "/product/3",
    "/product/4",
    "/product/5",
    "/search?q=test1",
    "/search?q=test2",
    "/search?q=test3",
]

def crawl_url(url):
    """Crawl một URL"""
    try:
        headers = {
            'User-Agent': random.choice(USER_AGENTS)
        }
        response = requests.get(BASE_URL + url, headers=headers, timeout=5)
        print(f"[{datetime.now()}] GET {url} - Status: {response.status_code}")
        return response.status_code
    except Exception as e:
        print(f"[{datetime.now()}] Error crawling {url}: {e}")
        return None

def main():
    """Chạy bot crawler"""
    print(f"[BOT] Bat dau Bot Crawler - Se gui {NUM_REQUESTS} requests")
    print(f"[BOT] Target: {BASE_URL}")
    print(f"[BOT] Delay: {DELAY_MIN}-{DELAY_MAX} giay\n")
    
    for i in range(NUM_REQUESTS):
        # Chọn URL theo pattern (tuần tự hoặc ngẫu nhiên)
        url = URLS_TO_CRAWL[i % len(URLS_TO_CRAWL)]
        
        # Crawl URL
        crawl_url(url)
        
        # Delay ngắn (bot nhanh)
        if i < NUM_REQUESTS - 1:
            delay = random.uniform(DELAY_MIN, DELAY_MAX)
            time.sleep(delay)
    
    print(f"\n[OK] Hoan thanh! Da gui {NUM_REQUESTS} requests")

if __name__ == "__main__":
    main()
