// Runs the pattern for real: a child process prints Japanese, and the parent reads the pipe.
import { spawn } from 'node:child_process';
const N = 400000, text = 'a' + 'あ'.repeat(N) + '\n';
const read = safe => new Promise(done => {
  let out = '', chunks = 0;
  const c = spawn(process.execPath, ['-e', `process.stdout.write('a' + 'あ'.repeat(${N}) + '\\n')`]);
  if (safe) c.stdout.setEncoding('utf8');
  c.stdout.on('data', d => { chunks++; out += d.toString(); }); // cutchar-ok: this file shows the bug
  c.on('close', () => done({ chunks, broken: (out.match(/\uFFFD/g) || []).length, same: out === text }));
});
console.log('out += chunk.toString()     ', await read(false));
console.log("stdout.setEncoding('utf8') ", await read(true));
