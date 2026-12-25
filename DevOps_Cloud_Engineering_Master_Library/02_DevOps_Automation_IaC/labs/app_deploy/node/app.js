// Smallest useful service: /health, / and a clean stop. Start: PORT=8080 node app.js
const http = require('node:http');
const server = http.createServer((req, res) => {
  const answer = () => { res.setHeader('Content-Type', 'application/json'); res.end('{"runtime":"node","status":"ok"}\n'); };
  req.url === '/slow' ? setTimeout(answer, 1500) : answer();
});
server.listen(Number(process.env.PORT || 8080), process.env.BIND || '127.0.0.1', () => console.log('started on port', server.address().port));
process.on('SIGTERM', () => { server.close(() => { console.log('stopped cleanly'); process.exit(0); }); server.closeIdleConnections(); });
