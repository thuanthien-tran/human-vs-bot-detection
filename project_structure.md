# CẤU TRÚC DỰ ÁN

## Tổng quan cấu trúc thư mục

```
Human vs Bot Detection/
│
├── README.md                          # Roadmap và hướng dẫn tổng quan
├── project_structure.md               # File này - mô tả cấu trúc dự án
│
├── 01_web_server/                     # Giai đoạn 1: Website thử nghiệm
│   ├── server.js                      # Node.js Express server
│   ├── routes/                        # Các route của website
│   │   ├── index.js                   # Trang chủ
│   │   ├── login.js                   # Trang đăng nhập
│   │   ├── search.js                  # Trang tìm kiếm
│   │   └── product.js                 # Trang sản phẩm
│   ├── middleware/                    # Middleware
│   │   └── logger.js                  # Logging middleware
│   ├── public/                        # Static files
│   └── logs/                          # Thư mục chứa log
│       └── access.log                 # Access log file
│
├── 02_data_collection/                # Giai đoạn 2: Thu thập dữ liệu
│   ├── human_traffic/                 # Script mô phỏng human traffic
│   │   ├── selenium_human.py         # Selenium script
│   │   └── manual_traffic.md         # Hướng dẫn thu thập thủ công
│   │
│   ├── bot_traffic/                   # Script tạo bot traffic
│   │   ├── crawler_bot.py            # Bot crawler/scraper
│   │   ├── brute_force_bot.py        # Bot brute force
│   │   └── spam_bot.py               # Bot spam traffic
│   │
│   └── dataset/                       # Dataset đã thu thập
│       ├── raw_logs/                  # Log thô
│       ├── labeled_data.csv           # Dữ liệu đã label
│       └── README.md                  # Mô tả dataset
│
├── 03_feature_engineering/            # Giai đoạn 3: Trích xuất đặc trưng
│   ├── log_parser.py                  # Parse log file
│   ├── feature_extractor.py           # Trích xuất features
│   ├── feature_analysis.py            # Phân tích features
│   ├── utils/                         # Utilities
│   │   ├── helpers.py                # Helper functions
│   │   └── constants.py              # Constants
│   └── output/                        # Kết quả
│       ├── features.csv               # Feature vectors
│       └── feature_stats.json         # Thống kê features
│
├── 04_detection/                      # Giai đoạn 4: Phát hiện Bot
│   ├── rule_based/                    # Rule-based detection
│   │   ├── rules.py                  # Định nghĩa rules
│   │   ├── detector.py               # Rule-based detector
│   │   └── test_rules.py            # Test rules
│   │
│   ├── machine_learning/              # ML detection
│   │   ├── data_preprocessing.py     # Preprocessing
│   │   ├── train_model.py            # Training
│   │   ├── predict.py                # Prediction
│   │   ├── models/                   # Saved models
│   │   │   ├── logistic_regression.pkl
│   │   │   ├── random_forest.pkl
│   │   │   └── svm.pkl
│   │   └── evaluation.py             # Model evaluation
│   │
│   └── comparison/                    # So sánh các phương pháp
│       └── compare_methods.py        # So sánh rule-based vs ML
│
├── 05_evaluation/                     # Giai đoạn 5: Đánh giá
│   ├── metrics.py                     # Tính toán metrics
│   ├── confusion_matrix.py            # Vẽ confusion matrix
│   ├── roc_curve.py                   # Vẽ ROC curve
│   ├── false_analysis.py              # Phân tích False Positive/Negative
│   └── results/                       # Kết quả đánh giá
│       ├── metrics.json               # Các metrics
│       ├── confusion_matrix.png       # Confusion matrix
│       └── roc_curve.png              # ROC curve
│
├── 06_visualization/                  # Giai đoạn 6: Visualization
│   ├── dashboard.py                   # Dashboard chính
│   ├── plots/                         # Các biểu đồ
│   │   ├── feature_distribution.py   # Phân phối features
│   │   ├── method_comparison.py      # So sánh phương pháp
│   │   └── traffic_analysis.py       # Phân tích traffic
│   └── output/                        # Hình ảnh output
│       └── *.png                      # Các biểu đồ
│
├── 07_report/                         # Giai đoạn 7: Báo cáo
│   ├── bao_cao_do_an.docx            # Báo cáo Word
│   ├── bao_cao_do_an.pdf             # Báo cáo PDF
│   ├── slides/                        # Slide thuyết trình
│   │   └── presentation.pptx
│   └── appendix/                      # Phụ lục
│       ├── code_listing/              # Code listing
│       └── dataset_info/              # Thông tin dataset
│
├── requirements.txt                   # Python dependencies
├── package.json                       # Node.js dependencies
├── .gitignore                        # Git ignore
└── LICENSE                           # License (nếu có)

```

## Mô tả chi tiết các thư mục

### 1. `01_web_server/`
**Mục đích:** Xây dựng website thử nghiệm để thu thập traffic

**File quan trọng:**
- `server.js`: Server chính, cấu hình logging
- `middleware/logger.js`: Middleware để log mọi request
- `logs/access.log`: File log chứa tất cả traffic

**Yêu cầu:**
- Log đầy đủ thông tin: IP, User-Agent, Method, URL, Timestamp, Status Code
- Có các endpoint đa dạng để test
- Dễ dàng mở rộng

### 2. `02_data_collection/`
**Mục đích:** Thu thập dữ liệu từ human và bot traffic

**Cấu trúc:**
- `human_traffic/`: Script và hướng dẫn tạo human traffic
- `bot_traffic/`: Script tạo các loại bot khác nhau
- `dataset/`: Lưu trữ dataset đã thu thập

**Yêu cầu:**
- Tối thiểu 1000 requests (500 human + 500 bot)
- Label chính xác (human/bot)
- Có documentation về cách thu thập

### 3. `03_feature_engineering/`
**Mục đích:** Trích xuất đặc trưng từ log

**File quan trọng:**
- `log_parser.py`: Parse log file thành structured data
- `feature_extractor.py`: Tính toán các features
- `feature_analysis.py`: Phân tích và visualize features

**Output:**
- `features.csv`: Feature vectors cho mỗi session/IP
- `feature_stats.json`: Thống kê về features

### 4. `04_detection/`
**Mục đích:** Implement các phương pháp phát hiện bot

**Cấu trúc:**
- `rule_based/`: Rule-based detection
- `machine_learning/`: ML models
- `comparison/`: So sánh các phương pháp

**Yêu cầu:**
- Code rõ ràng, có comment
- Có thể tái sử dụng
- Dễ test và đánh giá

### 5. `05_evaluation/`
**Mục đích:** Đánh giá hiệu quả các phương pháp

**File quan trọng:**
- `metrics.py`: Tính Accuracy, Precision, Recall, F1
- `confusion_matrix.py`: Vẽ confusion matrix
- `false_analysis.py`: Phân tích False Positive/Negative

**Output:**
- Metrics dạng JSON
- Hình ảnh visualization

### 6. `06_visualization/`
**Mục đích:** Tạo dashboard và biểu đồ để trình bày

**File quan trọng:**
- `dashboard.py`: Dashboard tổng hợp
- Các file plot riêng cho từng loại biểu đồ

**Yêu cầu:**
- Biểu đồ đẹp, dễ hiểu
- Có thể export thành hình ảnh
- Phù hợp để đưa vào báo cáo

### 7. `07_report/`
**Mục đích:** Lưu trữ báo cáo và slide

**Cấu trúc:**
- Báo cáo Word/PDF
- Slide thuyết trình
- Phụ lục (code, dataset info)

---

## Công cụ và thư viện cần thiết

### Python
```bash
pip install pandas numpy scikit-learn matplotlib seaborn selenium requests scrapy
```

### Node.js
```bash
npm install express morgan fs-extra
```

### Development Tools
- Git (version control)
- VS Code hoặc PyCharm
- Jupyter Notebook (cho phân tích)

---

## Quy trình làm việc

1. **Tuần 1-2:** Setup `01_web_server/`, test logging
2. **Tuần 2-3:** Thu thập dữ liệu vào `02_data_collection/`
3. **Tuần 3-4:** Feature engineering trong `03_feature_engineering/`
4. **Tuần 4-5:** Implement detection trong `04_detection/`
5. **Tuần 5-6:** Đánh giá trong `05_evaluation/`
6. **Tuần 6:** Visualization trong `06_visualization/`
7. **Tuần 6-7:** Viết báo cáo trong `07_report/`

---

## Lưu ý

- **Version Control:** Sử dụng Git, commit thường xuyên
- **Documentation:** Comment code rõ ràng, có README trong mỗi thư mục
- **Testing:** Test từng module trước khi tích hợp
- **Backup:** Backup dataset và models quan trọng
