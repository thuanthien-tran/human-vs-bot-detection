"""
Mô phỏng Human Traffic bằng Selenium
Script này sẽ mô phỏng hành vi người dùng thật: click ngẫu nhiên, scroll, pause
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
from datetime import datetime

# Cấu hình - Tối ưu để chạy nhanh hơn
BASE_URL = "http://localhost:3000"
NUM_SESSIONS = 50  # Số session để mô phỏng (giảm từ 100 để nhanh hơn)
ACTIONS_PER_SESSION = 10  # Số hành động mỗi session (tăng để có nhiều requests)

def human_like_delay():
    """Delay giống người dùng thật (1-3 giây) - Giảm để nhanh hơn"""
    return random.uniform(1, 3)

def scroll_page(driver):
    """Scroll trang giống người dùng - Tối ưu để nhanh hơn"""
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
    time.sleep(random.uniform(0.3, 1))  # Giảm delay
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(random.uniform(0.3, 1))  # Giảm delay

def simulate_human_session(driver, session_num):
    """Mô phỏng một session của người dùng"""
    print(f"\n[HUMAN] Session {session_num}: Bat dau")
    
    # Truy cập trang chủ
    driver.get(BASE_URL)
    print(f"[{datetime.now()}] Truy cập trang chủ")
    time.sleep(human_like_delay())
    
    # Scroll trang
    scroll_page(driver)
    
    # Thực hiện các hành động ngẫu nhiên - Thêm nhiều actions để có nhiều requests
    actions = [
        ("click", "link", "Đăng nhập", "/login"),
        ("click", "link", "Tìm kiếm", "/search?q=test"),
        ("navigate", "direct", "Product 1", "/product/1"),
        ("navigate", "direct", "Product 2", "/product/2"),
        ("navigate", "direct", "Product 3", "/product/3"),
        ("navigate", "direct", "Product 4", "/product/4"),
        ("navigate", "direct", "Product 5", "/product/5"),
        ("navigate", "direct", "Search 1", "/search?q=product"),
        ("navigate", "direct", "Search 2", "/search?q=item"),
        ("navigate", "direct", "API", "/api/data"),
        ("navigate", "direct", "Home", "/"),
    ]
    
    for i in range(ACTIONS_PER_SESSION):
        action = random.choice(actions)
        action_type, element_type, description, url = action
        
        if action_type == "click":
            try:
                # Tìm và click link
                if "Đăng nhập" in description:
                    link = driver.find_element(By.LINK_TEXT, "Đăng nhập")
                elif "Tìm kiếm" in description:
                    link = driver.find_element(By.PARTIAL_LINK_TEXT, "Tìm kiếm")
                elif "Sản phẩm" in description:
                    link = driver.find_element(By.PARTIAL_LINK_TEXT, description)
                else:
                    continue
                
                link.click()
                print(f"[{datetime.now()}] Click: {description}")
                time.sleep(human_like_delay())
                
                # Scroll sau khi click
                scroll_page(driver)
                
            except Exception as e:
                print(f"[{datetime.now()}] Không tìm thấy link: {description}")
        
        elif action_type == "navigate":
            driver.get(BASE_URL + url)
            print(f"[{datetime.now()}] Navigate: {url}")
            time.sleep(human_like_delay())
            # Scroll nhẹ sau khi navigate
            if random.random() > 0.5:  # 50% khả năng scroll
                scroll_page(driver)
    
    print(f"[OK] Session {session_num}: Hoan thanh")

def main():
    """Chạy mô phỏng human traffic"""
    print(f"[HUMAN] Bat dau mo phong Human Traffic")
    print(f"[HUMAN] Target: {BASE_URL}")
    print(f"[HUMAN] So session: {NUM_SESSIONS}")
    print(f"[HUMAN] Hanh dong moi session: {ACTIONS_PER_SESSION}\n")
    
    # Setup Chrome driver (cần cài đặt ChromeDriver)
    options = webdriver.ChromeOptions()
    # options.add_argument('--headless')  # Uncomment để chạy không hiển thị browser
    driver = webdriver.Chrome(options=options)
    
    try:
        for session in range(1, NUM_SESSIONS + 1):
            simulate_human_session(driver, session)
            
            # Nghỉ giữa các session (người dùng thật không truy cập liên tục) - Giảm để nhanh hơn
            if session < NUM_SESSIONS:
                pause_time = random.uniform(5, 15)  # Giảm từ 30-120 xuống 5-15 giây
                print(f"[PAUSE] Nghi {pause_time:.1f} giay truoc session tiep theo...")
                time.sleep(pause_time)
        
        print(f"\n[OK] Hoan thanh tat ca {NUM_SESSIONS} sessions!")
        print(f"[INFO] Tong so requests: ~{NUM_SESSIONS * ACTIONS_PER_SESSION} requests")
        
    except Exception as e:
        print(f"[ERROR] Loi: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    print("[NOTE] Luu y: Can cai dat ChromeDriver va Selenium")
    print("   pip install selenium")
    print("   Tai ChromeDriver tu: https://chromedriver.chromium.org/\n")
    
    main()
