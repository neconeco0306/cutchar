const {StringDecoder}=require('string_decoder'); const sd=new StringDecoder('utf8'); let o='';
child.stdout.on('data', (d) => { o += sd.write(d); });
