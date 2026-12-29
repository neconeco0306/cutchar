const cp = require('child_process'), { StringDecoder } = require('string_decoder');
let out = '', chunks = [];
const c = cp.spawn('rg', ['x']); c.stdout.setEncoding('utf8'); c.stdout.on('data', d => { out += d; });
const e = cp.spawn('rg'); e.stdout.on('data', d => chunks.push(d)); e.on('close', () => Buffer.concat(chunks).toString());
const g = cp.spawn('rg'), sd = new StringDecoder('utf8'); g.stdout.on('data', d => { out += sd.write(d); });
const h = cp.spawn('rg'); h.stdout.on('data', d => { out += d.toString('hex'); });
process.stdin.setEncoding('utf8'); process.stdin.on('data', x => { out += x; });
let n = 0; const k = cp.spawn('rg'); k.stdout.on('data', d => { n += d.length; });
