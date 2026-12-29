async function f(){ const chunks=[]; while (true) { const {done,value}=await reader.read(); if(done) break; chunks.push(value);} return new TextDecoder().decode(concat(chunks)); }
