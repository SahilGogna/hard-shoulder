// The same as serve.py, for computers with Node but no Python.   node serve.mjs [port]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = process.cwd(), mime = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.mp3': 'audio/mpeg', '.otf': 'font/otf' };
http.createServer((q, r) => {
	const f = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0]))).replace(/\/$/, '/index.html');
	if (!f.startsWith(root + path.sep) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end(); }
	r.writeHead(200, { 'Content-Type': mime[path.extname(f)] || 'application/octet-stream', 'Content-Length': fs.statSync(f).size, 'Cache-Control': 'no-cache' });
	fs.createReadStream(f).pipe(r);
}).listen(+process.argv[2] || 8420, '127.0.0.1');
