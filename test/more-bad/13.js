class A { constructor(){ this.b=''; } start(){ this.child.stdout.on('data', (c) => { this.b += c; }); } }
