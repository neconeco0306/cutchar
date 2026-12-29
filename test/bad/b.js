const cp = require('child_process'), http = require('http');
let out = '';
const c = cp.spawn('rg', ['x']);
c.stdout.on('data', d => { out += d; }); // BAD
c.stdout.on('data', function (d) { out += d.toString('utf8'); }); // BAD
c.stderr?.on('data', (d) => log(`x ${d.toString()}`)); // BAD
http.createServer((req, res) => { let body = ''; req.on('data', (x) => (body += x)); }); // BAD
http.createServer(async (req, res) => { let body = ''; for await (const x of req) body += x; }); // BAD
