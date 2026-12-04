const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 4200;
const BACKEND_HOST = 'localhost';
const BACKEND_PORT = 8080;
const AI_PORT = Number(process.env.AI_PORT || 8000);
const DIST_DIR = path.join(__dirname, 'dist', 'stay-pulse-frontend', 'browser');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.eot': 'font/eot'
};

const server = http.createServer((req, res) => {
  // CORS Headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS, HEAD, PATCH');
  res.setHeader('Access-Control-Allow-Headers', '*');

  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }

  // 1. PROXY /api/* REQUESTS DIRECTLY TO SPRING BOOT BACKEND ON PORT 8080
  if (req.url.startsWith('/api/')) {
    // /api/ai/* goes to the Python AI service, everything else to Spring Boot
    const targetPort = req.url.startsWith('/api/ai/') ? AI_PORT : BACKEND_PORT;
    const proxyReq = http.request({
      hostname: BACKEND_HOST,
      port: targetPort,
      path: req.url,
      method: req.method,
      headers: {
        ...req.headers,
        host: `${BACKEND_HOST}:${targetPort}`
      }
    }, (proxyRes) => {
      res.writeHead(proxyRes.statusCode, proxyRes.headers);
      proxyRes.pipe(res);
    });

    proxyReq.on('error', (err) => {
      console.error('Proxy error connecting to Spring Boot backend:', err.message);
      res.writeHead(502, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({
        error: 'Bad Gateway',
        message: 'Could not connect to Spring Boot backend at http://localhost:8080. Ensure backend is running.'
      }));
    });

    req.pipe(proxyReq);
    return;
  }

  // 2. SERVE STATIC ASSETS / SPA ROUTES
  let reqPath;
  try {
    reqPath = decodeURIComponent(req.url.split('?')[0]);
  } catch (decodeErr) {
    res.writeHead(400, { 'Content-Type': 'text/plain' });
    res.end('Bad request');
    return;
  }
  // Resolve inside DIST_DIR only: '..' segments must never escape the built app folder.
  const filePath = path.resolve(DIST_DIR, '.' + reqPath);
  if (filePath !== DIST_DIR && !filePath.startsWith(DIST_DIR + path.sep)) {
    res.writeHead(403, { 'Content-Type': 'text/plain' });
    res.end('Forbidden');
    return;
  }

  fs.stat(filePath, (err, stats) => {
    if (!err && stats.isFile()) {
      const ext = path.extname(filePath).toLowerCase();
      const contentType = MIME_TYPES[ext] || 'application/octet-stream';
      res.writeHead(200, { 'Content-Type': contentType });
      fs.createReadStream(filePath).pipe(res);
    } else {
      // SPA Fallback to index.html for client-side routing (/dashboard, /bookings, /analytics, /about)
      const indexPath = path.join(DIST_DIR, 'index.html');
      fs.readFile(indexPath, (readErr, content) => {
        if (readErr) {
          res.writeHead(500, { 'Content-Type': 'text/plain' });
          res.end('Error loading index.html: ' + readErr.message);
        } else {
          res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
          res.end(content);
        }
      });
    }
  });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Angular SPA Server running live at http://localhost:${PORT}`);
});
