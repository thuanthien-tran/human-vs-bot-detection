/**
 * Web Server cho đồ án Phát hiện Bot Traffic
 * Sử dụng Express.js với logging chi tiết
 */

const express = require('express');
const fs = require('fs-extra');
const path = require('path');
const morgan = require('morgan');
const cors = require('cors');

const app = express();
const PORT = 3000;
const LOG_DIR = path.join(__dirname, 'logs');
const LOG_FILE = path.join(LOG_DIR, 'access.log');

// Đảm bảo thư mục logs tồn tại
fs.ensureDirSync(LOG_DIR);

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Custom logging middleware
const customLogger = (req, res, next) => {
  const timestamp = new Date().toISOString();
  const ip = req.ip || req.connection.remoteAddress;
  const userAgent = req.get('user-agent') || 'Unknown';
  const method = req.method;
  const url = req.originalUrl || req.url;
  const referer = req.get('referer') || 'Direct';
  
  const startTime = Date.now();
  
  res.on('finish', () => {
    const responseTime = Date.now() - startTime;
    const statusCode = res.statusCode;
    const sessionId = req.sessionID || 'no-session';
    
    // Log entry dạng JSON
    const logEntry = {
      timestamp: timestamp,
      ip: ip,
      user_agent: userAgent,
      method: method,
      url: url,
      status_code: statusCode,
      response_time_ms: responseTime,
      referer: referer,
      session_id: sessionId
    };
    
    // Ghi vào file log
    fs.appendFileSync(LOG_FILE, JSON.stringify(logEntry) + '\n');
  });
  
  next();
};

app.use(customLogger);

// Routes
app.get('/', (req, res) => {
  res.send(`
    <h1>Trang chủ - Website thử nghiệm</h1>
    <ul>
      <li><a href="/login">Đăng nhập</a></li>
      <li><a href="/search?q=test">Tìm kiếm</a></li>
      <li><a href="/product/1">Sản phẩm 1</a></li>
      <li><a href="/product/2">Sản phẩm 2</a></li>
      <li><a href="/api/data">API Data</a></li>
    </ul>
  `);
});

app.get('/login', (req, res) => {
  res.send(`
    <h1>Trang đăng nhập</h1>
    <form method="POST" action="/login">
      <input type="text" name="username" placeholder="Username" required>
      <input type="password" name="password" placeholder="Password" required>
      <button type="submit">Đăng nhập</button>
    </form>
  `);
});

app.post('/login', (req, res) => {
  const { username, password } = req.body;
  
  // Simulate login check (luôn fail để test brute force)
  if (username === 'admin' && password === 'admin123') {
    res.status(200).send('<h1>Đăng nhập thành công!</h1>');
  } else {
    res.status(401).send('<h1>Sai username hoặc password</h1>');
  }
});

app.get('/search', (req, res) => {
  const query = req.query.q || '';
  res.send(`
    <h1>Kết quả tìm kiếm: "${query}"</h1>
    <p>Không tìm thấy kết quả nào.</p>
    <a href="/">Quay lại trang chủ</a>
  `);
});

app.get('/product/:id', (req, res) => {
  const productId = req.params.id;
  res.send(`
    <h1>Sản phẩm #${productId}</h1>
    <p>Thông tin sản phẩm...</p>
    <a href="/">Quay lại trang chủ</a>
  `);
});

app.get('/api/data', (req, res) => {
  res.json({
    message: 'API endpoint',
    data: {
      items: [1, 2, 3, 4, 5],
      timestamp: new Date().toISOString()
    }
  });
});

// 404 handler
app.use((req, res) => {
  res.status(404).send('<h1>404 - Không tìm thấy trang</h1>');
});

// Start server
app.listen(PORT, () => {
  console.log(`🚀 Server đang chạy tại http://localhost:${PORT}`);
  console.log(`📝 Log được ghi vào: ${LOG_FILE}`);
});
