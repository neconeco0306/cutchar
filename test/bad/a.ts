export async function a(res: Response) {
  const reader = res.body!.getReader(); let t = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    t += new TextDecoder().decode(value); // BAD
  }
  const dec = new TextDecoder('utf-8');
  for (;;) {
    const { done: d, value: v } = await reader.read(); if (d) break;
    t += dec.decode(v); // BAD
  }
  for await (const chunk of res.body as any) t += dec.decode(chunk); // BAD
  let r = await reader.read();
  do { t += dec.decode(r.value); r = await reader.read(); } while (!r.done); // BAD
  return t;
}
