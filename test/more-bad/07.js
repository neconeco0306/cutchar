const d = new TextDecoder(); const r = res.body.getReader();
function pump(){ return r.read().then(({done, value}) => { if (done) return; t += d.decode(value); return pump(); }); }
