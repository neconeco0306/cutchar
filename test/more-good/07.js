const r = res.body.pipeThrough(new TextDecoderStream()).getReader(); let t='';
for(;;){ const {done,value}=await r.read(); if(done) break; t+=value; }
