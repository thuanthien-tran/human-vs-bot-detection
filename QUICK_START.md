# 🚀 HƯỚNG DẪN BẮT ĐẦU NHANH

Hướng dẫn từng bước để bắt đầu làm đồ án Phát hiện Bot Traffic.

## 📋 Yêu cầu hệ thống

- **Python 3.8+**
- **Node.js 16+**
- **Chrome/ChromeDriver** (cho Selenium)
- **Git** (khuyến nghị)

---

## ⚡ Bước 1: Cài đặt môi trường

### 1.1. Clone/Download dự án
```bash
cd "d:\Do An\Do An Phan Tich Va Danh Gia An Toan Thong Tin\Human vs Bot Detection"
```

### 1.2. Cài đặt Python dependencies
```bash
pip install -r requirements.txt
```

### 1.3. Cài đặt Node.js dependencies
```bash
npm install
```

---

## 🌐 Bước 2: Khởi động Web Server

### 2.1. Chạy server
```bash
npm start
# hoặc
node 01_web_server/server.js
```

Server sẽ chạy tại: `http://localhost:3000`

### 2.2. Kiểm tra logging
- Logs được ghi vào: `01_web_server/logs/access.log`
- Mở trình duyệt và truy cập `http://localhost:3000`
- Kiểm tra file log có được tạo và có dữ liệu không

---

## 📊 Bước 3: Thu thập dữ liệu

### 3.1. Thu thập Human Traffic

**Cách 1: Sử dụng Selenium (Tự động)**
```bash
cd 02_data_collection/human_traffic
python selenium_human.py
```

**Cách 2: Thu thập thủ công**
- Mở trình duyệt Chrome/Firefox
- Truy cập `http://localhost:3000`
- Click các link, tìm kiếm, xem sản phẩm
- Làm trong khoảng 30-60 phút để có đủ dữ liệu

### 3.2. Thu thập Bot Traffic

**Bot Crawler:**
```bash
cd 02_data_collection/bot_traffic
python crawler_bot.py
```

**Bot Brute Force:**
```bash
python brute_force_bot.py
```

**Lưu ý:** Chạy các bot này trong khi server đang chạy để thu thập log.

### 3.3. Label dữ liệu

Sau khi thu thập xong, cần label dữ liệu:
- Mở file `01_web_server/logs/access.log`
- Thêm cột `label` với giá trị `"human"` hoặc `"bot"` dựa trên IP
- Hoặc tạo script Python để tự động label dựa trên thời gian chạy bot

---

## 🔍 Bước 4: Trích xuất Features

```bash
cd 03_feature_engineering
python feature_extractor.py
```

Kết quả sẽ được lưu vào: `03_feature_engineering/output/features.csv`

---

## 🤖 Bước 5: Train Machine Learning Models

```bash
cd 04_detection/machine_learning
python train_model.py
```

Models sẽ được lưu vào: `04_detection/machine_learning/models/`

---

## 📈 Bước 6: Đánh giá và So sánh

### 6.1. Đánh giá Rule-based
```bash
cd 04_detection/rule_based
python detector.py
```

### 6.2. So sánh tất cả phương pháp
```bash
cd 04_detection/comparison
python compare_methods.py
```

---

## 📝 Checklist tiến độ

- [ ] ✅ Cài đặt môi trường
- [ ] ✅ Khởi động web server
- [ ] ✅ Thu thập ≥ 500 requests human traffic
- [ ] ✅ Thu thập ≥ 500 requests bot traffic
- [ ] ✅ Label dữ liệu
- [ ] ✅ Trích xuất features
- [ ] ✅ Train ML models
- [ ] ✅ Đánh giá và so sánh
- [ ] ✅ Visualization
- [ ] ✅ Viết báo cáo

---

## 🆘 Xử lý lỗi thường gặp

### Lỗi: "Cannot find module 'express'"
```bash
npm install
```

### Lỗi: "ChromeDriver not found"
- Tải ChromeDriver từ: https://chromedriver.chromium.org/
- Đặt vào PATH hoặc cùng thư mục với script

### Lỗi: "File not found: access.log"
- Đảm bảo server đã chạy và có traffic
- Kiểm tra đường dẫn trong script

### Lỗi: "No module named 'sklearn'"
```bash
pip install scikit-learn
```

---

## 📚 Tài liệu tham khảo

- Xem `README.md` để biết roadmap chi tiết
- Xem `project_structure.md` để hiểu cấu trúc dự án
- Đọc comment trong code để hiểu cách hoạt động

---

## 💡 Tips

1. **Bắt đầu sớm:** Không để đến tuần cuối mới làm
2. **Commit thường xuyên:** Sử dụng Git để backup code
3. **Test từng bước:** Đảm bảo mỗi bước hoạt động trước khi sang bước tiếp theo
4. **Ghi chép:** Ghi lại các kết quả và observations
5. **Hỏi khi cần:** Đừng ngại hỏi giảng viên hoặc bạn bè

---

**Chúc bạn làm đồ án thành công! 🎓✨**
