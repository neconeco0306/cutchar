const ts = new TransformStream({ transform(chunk, c) { c.enqueue(new TextDecoder().decode(chunk)); } });
