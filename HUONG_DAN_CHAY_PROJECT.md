# 📖 HƯỚNG DẪN CHẠY PROJECT TỪ A-Z
## Phát hiện và Phân tích Bot Traffic trên Website

---

## 📋 MỤC LỤC

1. [Yêu cầu hệ thống](#yêu-cầu-hệ-thống)
2. [Cài đặt môi trường](#cài-đặt-môi-trường)
3. [Khởi động Web Server](#khởi-động-web-server)
4. [Thu thập dữ liệu](#thu-thập-dữ-liệu)
5. [Label dữ liệu](#label-dữ-liệu)
6. [Trích xuất Features](#trích-xuất-features)
7. [Train Machine Learning Models](#train-machine-learning-models)
8. [Đánh giá Rule-based Detection](#đánh-giá-rule-based-detection)
9. [So sánh các phương pháp](#so-sánh-các-phương-pháp)
10. [Xử lý lỗi thường gặp](#xử-lý-lỗi-thường-gặp)

---

## 🔧 YÊU CẦU HỆ THỐNG

- **Python 3.8+** (khuyến nghị 3.10+)
- **Node.js 16+**
- **Chrome/ChromeDriver** (cho Selenium - tùy chọn)
- **Git** (khuyến nghị)

---

## 📦 CÀI ĐẶT MÔI TRƯỜNG

### Bước 1: Kiểm tra Python và Node.js

```powershell
python --version
node --version
```

### Bước 2: Cài đặt Python dependencies

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection"
pip install -r requirements.txt
```

**Lưu ý:** Nếu gặp lỗi, cài đặt từng package:
```powershell
pip install pandas numpy scikit-learn matplotlib seaborn selenium requests scrapy beautifulsoup4
```

### Bước 3: Cài đặt Node.js dependencies

```powershell
npm install
```

---

## 🌐 KHỞI ĐỘNG WEB SERVER

### Bước 1: Chạy server

Mở terminal mới và chạy:

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection"
npm start
```

Hoặc:
```powershell
node 01_web_server/server.js
```

### Bước 2: Kiểm tra server

- Server sẽ chạy tại: `http://localhost:3000`
- Mở trình duyệt và truy cập để kiểm tra
- Logs được ghi vào: `01_web_server/logs/access.log`

**⚠️ QUAN TRỌNG:** Giữ server chạy trong suốt quá trình thu thập dữ liệu!

---

## 📊 THU THẬP DỮ LIỆU

### Phần 1: Thu thập Bot Traffic

Mở terminal mới (giữ server đang chạy):

#### 1.1. Bot Crawler (đơn giản)

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\02_data_collection\bot_traffic"
python crawler_bot.py
```

**Thời gian:** ~2-3 phút  
**Số requests:** ~300

#### 1.2. Bot Brute Force

```powershell
python brute_force_bot.py
```

**Thời gian:** ~20 giây  
**Số requests:** ~200

#### 1.3. Bot Semi-Smart (nâng cao)

```powershell
python semi_smart_bot.py
```

**Thời gian:** ~5-10 phút  
**Số requests:** ~250

**Tổng Bot Traffic:** ~750 requests

---

### Phần 2: Thu thập Human Traffic

Có 2 cách:

#### Cách 1: Sử dụng Selenium (Tự động)

**Yêu cầu:** Cài đặt ChromeDriver

1. Tải ChromeDriver từ: https://chromedriver.chromium.org/
2. Đặt vào PATH hoặc cùng thư mục với script

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\02_data_collection\human_traffic"
python selenium_human.py
```

**Thời gian:** ~20-35 phút  
**Số requests:** ~500

#### Cách 2: Thu thập thủ công (Khuyến nghị)

1. Mở trình duyệt Chrome/Firefox
2. Truy cập `http://localhost:3000`
3. Click các link, tìm kiếm, xem sản phẩm
4. Làm trong 30-60 phút để có đủ dữ liệu
5. Đảm bảo có ít nhất 500 requests

**Lưu ý:** 
- Click ngẫu nhiên giữa các link
- Thời gian giữa các click không đều (2-10 giây)
- Scroll trang
- Tìm kiếm với các từ khóa khác nhau

---

## 🏷️ LABEL DỮ LIỆU

Sau khi thu thập xong, cần label dữ liệu:

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection"
python label_data.py
```

**Kết quả:**
- File được tạo: `02_data_collection/dataset/labeled_logs.jsonl`
- Script tự động label dựa trên User-Agent
- Bot: User-Agent chứa 'bot', 'python', 'scrapy', 'curl'
- Human: User-Agent chứa 'mozilla', 'chrome', 'firefox'

**Kiểm tra kết quả:**
```powershell
# Đếm số dòng trong log
(Get-Content "01_web_server\logs\access.log" | Measure-Object -Line).Lines
```

---

## 🔍 TRÍCH XUẤT FEATURES

### Bước 1: Trích xuất features cho từng request

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\03_feature_engineering"
python feature_extractor_by_request.py
```

**Kết quả:**
- File được tạo: `03_feature_engineering/output/features_by_request.csv`
- Chứa 14 features cho mỗi request
- Đã có label sẵn

**Thống kê:**
- Tổng số requests: ~1,245
- Human: ~545
- Bot: ~700

### Bước 2: Kiểm tra features

```powershell
# Xem một vài dòng đầu
Get-Content "03_feature_engineering\output\features_by_request.csv" -Head 5
```

---

## 🤖 TRAIN MACHINE LEARNING MODELS

### Bước 1: Train models

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\04_detection\machine_learning"

# Tạo thư mục models nếu chưa có
mkdir models -ErrorAction SilentlyContinue

# Train models
python train_model.py
```

**Kết quả:**
- Models được lưu vào: `04_detection/machine_learning/models/`
- `logistic_regression.pkl` - Model Logistic Regression
- `random_forest.pkl` - Model Random Forest
- `scaler.pkl` - Scaler để normalize
- `feature_columns.json` - Danh sách features

**Metrics mong đợi:**
- Logistic Regression: Accuracy ~95-100%
- Random Forest: Accuracy ~95-100%

---

## 📋 ĐÁNH GIÁ RULE-BASED DETECTION

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\04_detection\rule_based"
python detector.py
```

**Kết quả:**
- Hiển thị số requests được phát hiện là Bot/Human
- Metrics: Accuracy, Precision, Recall, F1-score
- Confusion Matrix

**Metrics mong đợi:**
- Accuracy: ~55-75%
- Precision: ~55-70%
- Recall: ~90-100%

---

## 📊 SO SÁNH CÁC PHƯƠNG PHÁP

```powershell
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection\04_detection\comparison"
python compare_methods.py
```

**Kết quả:**
- Bảng so sánh giữa:
  - Rule-based Detection
  - Logistic Regression
  - Random Forest
  - SVM (nếu có)
- Metrics cho từng phương pháp
- Phương pháp tốt nhất

---

## 🔄 QUY TRÌNH CHẠY ĐẦY ĐỦ

### Lần đầu tiên (Setup):

```powershell
# 1. Cài đặt dependencies
pip install -r requirements.txt
npm install

# 2. Khởi động server (terminal 1)
npm start

# 3. Thu thập bot traffic (terminal 2)
cd 02_data_collection\bot_traffic
python crawler_bot.py
python brute_force_bot.py
python semi_smart_bot.py

# 4. Thu thập human traffic (browser hoặc terminal 3)
cd ..\human_traffic
python selenium_human.py

# 5. Label dữ liệu
cd ..\..
python label_data.py

# 6. Trích xuất features
cd 03_feature_engineering
python feature_extractor_by_request.py

# 7. Train models
cd ..\04_detection\machine_learning
python train_model.py

# 8. Đánh giá rule-based
cd ..\rule_based
python detector.py

# 9. So sánh các phương pháp
cd ..\comparison
python compare_methods.py
```

### Các lần sau (Chỉ cần chạy lại từ bước 7):

```powershell
# Nếu đã có features_by_request.csv, chỉ cần:
cd 04_detection\machine_learning
python train_model.py

cd ..\rule_based
python detector.py

cd ..\comparison
python compare_methods.py
```

---

## ⚠️ XỬ LÝ LỖI THƯỜNG GẶP

### Lỗi 1: "ModuleNotFoundError: No module named 'xxx'"

**Giải pháp:**
```powershell
pip install xxx
```

**Các module thường thiếu:**
- `pandas` → `pip install pandas`
- `sklearn` → `pip install scikit-learn`
- `selenium` → `pip install selenium`
- `requests` → `pip install requests`

### Lỗi 2: "FileNotFoundError: access.log"

**Nguyên nhân:** Server chưa chạy hoặc chưa có traffic

**Giải pháp:**
1. Đảm bảo server đang chạy (`npm start`)
2. Truy cập `http://localhost:3000` để tạo log
3. Kiểm tra file: `01_web_server/logs/access.log`

### Lỗi 3: "UnicodeEncodeError" (Emoji)

**Nguyên nhân:** Windows terminal không hỗ trợ emoji

**Giải pháp:** Đã được sửa trong code, nếu vẫn gặp:
- Sử dụng PowerShell thay vì CMD
- Hoặc set encoding: `$env:PYTHONIOENCODING="utf-8"`

### Lỗi 4: "ChromeDriver not found"

**Giải pháp:**
1. Tải ChromeDriver từ: https://chromedriver.chromium.org/
2. Đặt vào PATH hoặc cùng thư mục với script
3. Hoặc sử dụng cách thu thập thủ công

### Lỗi 5: "Port 3000 already in use"

**Giải pháp:**
```powershell
# Tìm process đang dùng port 3000
netstat -ano | findstr :3000

# Kill process (thay PID bằng số từ lệnh trên)
taskkill /PID <PID> /F
```

### Lỗi 6: "ValueError: With n_samples=1..."

**Nguyên nhân:** Chỉ có 1 sample trong features.csv

**Giải pháp:** Sử dụng `feature_extractor_by_request.py` thay vì `feature_extractor.py`

### Lỗi 7: "IndexError: index 1 is out of bounds"

**Nguyên nhân:** Confusion matrix chỉ có 1 class

**Giải pháp:** Đã được sửa trong code, đảm bảo dùng `features_by_request.csv`

---

## 📁 CẤU TRÚC FILES QUAN TRỌNG

```
Human vs Bot Detection/
├── 01_web_server/
│   ├── server.js                    # Web server
│   └── logs/
│       └── access.log               # Log tất cả requests
│
├── 02_data_collection/
│   ├── bot_traffic/
│   │   ├── crawler_bot.py          # Bot crawler
│   │   ├── brute_force_bot.py      # Bot brute force
│   │   └── semi_smart_bot.py       # Bot semi-smart
│   ├── human_traffic/
│   │   └── selenium_human.py       # Human traffic simulation
│   └── dataset/
│       └── labeled_logs.jsonl      # Log đã label
│
├── 03_feature_engineering/
│   ├── feature_extractor_by_request.py  # Trích xuất features
│   └── output/
│       └── features_by_request.csv      # Features cho ML
│
├── 04_detection/
│   ├── machine_learning/
│   │   ├── train_model.py          # Train ML models
│   │   └── models/                 # Saved models
│   ├── rule_based/
│   │   └── detector.py             # Rule-based detection
│   └── comparison/
│       └── compare_methods.py     # So sánh các phương pháp
│
├── label_data.py                   # Script label dữ liệu
├── requirements.txt                # Python dependencies
├── package.json                    # Node.js dependencies
└── HUONG_DAN_CHAY_PROJECT.md       # File này
```

---

## ✅ CHECKLIST HOÀN THÀNH

- [ ] ✅ Cài đặt Python và Node.js
- [ ] ✅ Cài đặt dependencies (`pip install -r requirements.txt`, `npm install`)
- [ ] ✅ Khởi động web server (`npm start`)
- [ ] ✅ Thu thập bot traffic (3 loại bot)
- [ ] ✅ Thu thập human traffic (selenium hoặc thủ công)
- [ ] ✅ Label dữ liệu (`python label_data.py`)
- [ ] ✅ Trích xuất features (`python feature_extractor_by_request.py`)
- [ ] ✅ Train ML models (`python train_model.py`)
- [ ] ✅ Đánh giá rule-based (`python detector.py`)
- [ ] ✅ So sánh các phương pháp (`python compare_methods.py`)

---

## 📊 KẾT QUẢ MONG ĐỢI

### Dataset:
- Tổng requests: ≥ 1,000
- Bot traffic: ~700 (56%)
- Human traffic: ~545 (44%)

### Model Performance:
- **Logistic Regression:** Accuracy ≥ 95%
- **Random Forest:** Accuracy ≥ 95%
- **Rule-based:** Accuracy ~55-75%, Recall ≥ 90%

---

## 💡 TIPS

1. **Giữ server chạy:** Luôn giữ server chạy khi thu thập dữ liệu
2. **Backup log:** Backup file `access.log` sau khi thu thập xong
3. **Kiểm tra số lượng:** Đảm bảo có đủ requests trước khi train
4. **Thử nghiệm:** Có thể điều chỉnh parameters trong các script
5. **Documentation:** Ghi chép lại các kết quả và observations

---

## 📞 HỖ TRỢ

Nếu gặp vấn đề:
1. Kiểm tra phần "Xử lý lỗi thường gặp"
2. Kiểm tra file log để xem chi tiết lỗi
3. Đảm bảo đã cài đặt đầy đủ dependencies
4. Kiểm tra đường dẫn files

---

## 🎯 TÓM TẮT NHANH

```powershell
# Setup (1 lần)
pip install -r requirements.txt
npm install

# Chạy server (terminal 1)
npm start

# Thu thập dữ liệu (terminal 2)
cd 02_data_collection\bot_traffic
python crawler_bot.py
python brute_force_bot.py
python semi_smart_bot.py

# Label và extract features
cd ..\..
python label_data.py
cd 03_feature_engineering
python feature_extractor_by_request.py

# Train và đánh giá
cd ..\04_detection\machine_learning
python train_model.py
cd ..\rule_based
python detector.py
cd ..\comparison
python compare_methods.py
```

---

**Chúc bạn làm đồ án thành công! 🎓✨**
