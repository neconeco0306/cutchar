export async function a(res: Response, llm: AsyncIterable<string>, fs: any, ws: any) {
  const reader = res.body!.getReader(); const dec = new TextDecoder(); let t = '';
  while (true) {
    const { done, value } = await reader.read(); if (done) break;
    t += dec.decode(value, { stream: true });
  }
  const parts: Uint8Array[] = [];
  while (true) { const { done, value } = await reader.read(); if (done) break; parts.push(value); }
  t += new TextDecoder().decode(Buffer.concat(parts));
  const text = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  while (true) { const { done, value } = await text.read(); if (done) break; t += value; }
  for await (const chunk of llm) t += chunk;
  while (true) { const { value } = await reader.read(); t += new TextDecoder('latin1').decode(value); if (!value) break; }
  // reader.on('data', d => { t += d.toString(); })
  const s = "c.stdout.on('data', d => { t += d.toString(); })", re = /['"`]/, q = `a ${t ? `b` : 'c'} d`;
  const f = fs.createReadStream('x', { encoding: 'utf8' }); f.on('data', (d: any) => { t += d; });
  ws.on('data', (d: string) => { t += d; });
  while (true) { const { value } = await reader.read(); if (!value) break; t += dec.decode(value); /* cutchar-ok: one message per read */ }
  return s + re + q;
}
