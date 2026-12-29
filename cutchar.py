#!/usr/bin/env python3
"""cutchar: find code that breaks a character when a stream is cut in the middle of it.

A network or pipe chunk can end inside a multi-byte character. Decoding each chunk
on its own then gives U+FFFD (JavaScript) or UnicodeDecodeError (Python).
Reads JavaScript, TypeScript and Python. Changes nothing and runs nothing.

  python3 cutchar.py PATH ...        exit 1 if something is found, 2 on a usage error or if a file could not be checked
  python3 cutchar.py --json PATH
  python3 cutchar.py --tests PATH    also read tests and examples
  python3 cutchar.py --no-stderr PATH   leave out handlers that only collect stderr
Folders such as node_modules, dist, build, out and vendor, and *.min.* files, are skipped.
Ignore one line with a comment: cutchar-ok
"""
import ast, json, os, re, sys
__version__ = '0.1.0'
JS = ('.js', '.mjs', '.cjs', '.jsx', '.ts', '.mts', '.cts', '.tsx', '.vue', '.svelte')
SKIP = {'node_modules', '.git', 'dist', 'build', 'out', 'vendor', 'third_party', '.next', '.nuxt', 'coverage', '__pycache__', '.venv', 'venv', 'site-packages', 'bundled'}
TEST = re.compile(r'(^|[/_.-])(tests?|__tests__|__mocks__|specs?|e2e|fixtures?|examples?|mocks?|benchmarks?)([/_.-]|$)', re.I)
FIX = {
    'js-fresh-decoder': 'Create one TextDecoder before the loop and call decode(chunk, { stream: true }). Call decode() once at the end.',
    'js-no-stream': 'Pass { stream: true }: decoder.decode(chunk, { stream: true }). Call decode() once at the end.',
    'js-buffer-string': "Use one StringDecoder per stream: text += decoder.write(chunk), and decoder.end() at the end. If the chunk is only used as text, stream.setEncoding('utf8') before you read is shorter. Or join the buffers first.",
    'py-chunk-decode': "Use one codecs.getincrementaldecoder('utf-8')() per stream, with final=True at the end, or join the bytes before you decode.",
}

# ---------- JavaScript / TypeScript ----------
REGEX_BEFORE = re.compile(r'(?:[=(,:;!&|?{}\[+\-*%~^<>]|=>|\b(?:return|typeof|case|in|of|do|else|void|delete|throw|new|await|yield))\s*$')
def blank_js(s):
    """Same length and line numbers, with comments, strings and regular expressions blanked. Code inside ${} stays."""
    o = list(s); n = len(s); i = 0; stack = []        # stack: brace depth of each open ${ }
    def wipe(a, b):
        for k in range(a, min(b, n)):
            if o[k] != '\n': o[k] = ' '
    def template(i):                                   # i is just after ` or the } that closes ${ }
        a = i
        while i < n:
            if s[i] == '\\': i += 2; continue
            if s[i] == '`': wipe(a, i); return i + 1
            if s.startswith('${', i): wipe(a, i); stack.append(0); return i + 2
            i += 1
        wipe(a, n); return n
    while i < n:
        c = s[i]
        if c == '/' and s.startswith('//', i):
            j = s.find('\n', i); j = n if j < 0 else j; wipe(i, j); i = j
        elif c == '/' and s.startswith('/*', i):
            j = s.find('*/', i + 2); j = n if j < 0 else j + 2; wipe(i, j); i = j
        elif c in '"\'':
            j = i + 1
            while j < n and s[j] != c and s[j] != '\n': j += 2 if s[j] == '\\' else 1
            wipe(i + 1, j); i = j + 1
        elif c == '`': i = template(i + 1)
        elif c == '/' and REGEX_BEFORE.search(''.join(o[max(0, i - 40):i]) or '='):
            j = i + 1; cls = False
            while j < n and s[j] != '\n' and (cls or s[j] != '/'):
                if s[j] == '\\': j += 1
                elif s[j] == '[': cls = True
                elif s[j] == ']': cls = False
                j += 1
            if j < n and s[j] == '/': wipe(i + 1, j); i = j + 1
            else: i += 1
        elif stack and c == '{': stack[-1] += 1; i += 1
        elif stack and c == '}':
            if stack[-1] == 0: stack.pop(); i = template(i + 1)
            else: stack[-1] -= 1; i += 1
        else: i += 1
    return ''.join(o)

BRACKET = re.compile(r'[()\[\]{}]')
def close(s, i):
    """Index of the bracket that closes the one at i."""
    d = 0
    for m in BRACKET.finditer(s, i):
        d += 1 if m.group() in '([{' else -1
        if d == 0: return m.start()
    return len(s)

ID = r'[A-Za-z_$][\w$]*'
DEC = re.compile(r'(new\s+(?:[\w$.]+\.)?TextDecoder\s*\([^()]*\)|(?:[\w$]+[?!]?\.)*[\w$]+)\s*[?!]?\.decode\(')
OTHER = re.compile(r'hex|base64|binary|latin1|ascii|ucs2|utf-?16', re.I)
NOT_BYTES = re.compile(r'^this$|pty|term|socketio|\bws\b|websocket|^rl$|readline|parser|lines?$|emitter|bus$|cursor|query|rows?$', re.I)
TEXT = re.compile(r"setEncoding|TextDecoderStream|createInterface|decodeStream|datagrams|internalStream\s*\(\s*['\"]string|encoding\s*:|,\s*['\"`]utf-?8", re.I)

def scan_js(src):
    if not (re.search(r'TextDecoder|toString|\+=|String\(|\+\s*\w|`', src) and re.search(r'\.read\(|\bfor\s+await\b|\(\s*["\']data["\']|\bTransform', src)): return []
    s = blank_js(src); found = {}; followed = set()
    def add(pos, rule): found.setdefault(s.count('\n', 0, pos) + 1, rule)
    clean = lambda t: re.sub(r'[?!\s]', '', t)
    decoders = set(); encoded = set()                   # look back from the rare word: much faster on large files
    for m in re.finditer(r'new\s+(?:[\w$.]+\.)?TextDecoder\b', s):
        x = re.search(r'(%s)\s*(?::[^=;\n]{1,80})?=\s*$' % ID, s[max(0, m.start() - 160):m.start()])
        if x: decoders.add(x.group(1))
    for m in re.finditer(r'\.\s{0,40}setEncoding\s*\(', s):
        x = re.search(r'(?:%s[?!]?\.)*%s[?!]?\s*$' % (ID, ID), s[max(0, m.start() - 160):m.start()])
        if x: encoded.add(clean(x.group()))
    def made(name):
        """What the variable was set to, from the original text"""
        m = re.search(r'(?<![\w$.])%s\s*(?::[^=;]{1,160})?=(?![=>])\s*' % re.escape(name), s) if name else None
        if not m: return ''
        e = m.end(); d = 0
        while e < len(s) and e < m.end() + 400:
            if s[e] in '([{': d += 1
            elif s[e] in ')]}':
                d -= 1
                if d < 0: break
            elif d == 0 and s[e] in ';,': break
            elif d == 0 and s[e] == '\n' and not re.match(r'\s*[.?:|&]', s[e:e + 80]): break
            e += 1
        return src[m.end():e]
    def is_text(expr):
        """The source gives text already, or whole messages"""
        x = clean(expr)
        if TEXT.search(expr) or x in encoded: return True
        for name in set(re.findall(r'(?<![\w$.])(%s)(?!\s*\()' % ID, expr)):
            if name in encoded: return True
            v = made(name)
            if v and (TEXT.search(v) or x == name and clean(v) in encoded): return True
            if re.match(r'\s*new\s+(?:\w+\.)?PassThrough', v) and not re.search(r'\.pipe\(\s*%s\b' % re.escape(name), s): return True
        m = re.search(r'createReadStream\s*\(', expr + ' ' + made(expr.strip()))
        if m:                                          # createReadStream(path, options): the options can set an encoding
            t = (expr + ' ' + made(expr.strip()))[m.end() - 1:]; inner = t[1:close(t, 0)]
            if re.search(r',\s*%s\s*$' % ID, inner): return True
        return False
    def body_of(name):
        """Parameters and body of a function in this file: [(params, start, end)]"""
        out = []
        n = re.escape(name)
        for m in re.finditer(r'(?:\bfunction\s*\*?\s*%s\s*(?:<[^>]*>)?|(?<![\w$])%s\s*(?::[^=;]{1,160})?=\s*(?:async\s*)?(?:function\b[^(]*)?|(?:^|[;{}\n])[ \t]{0,80}(?:(?:private|public|protected|static|async|override)\s+)*%s\s*)\(' % (n, n, n), s):
            p = m.end() - 1; e = close(s, p); g = re.match(r'\s*(?::[^={;]{1,120})?\s*(=>)?\s*(\{)?', s[e + 1:e + 200])
            if not g or not (g.group(1) or g.group(2)): continue
            a = e + 1 + g.end()
            if g.group(2): a -= 1; out.append((s[p + 1:e], a, close(s, a)))
            else: out.append((s[p + 1:e], a, min([x for x in (s.find('\n', a), s.find(';', a)) if x > 0] or [len(s)])))
        return out
    def param(params, i):
        d = 0; part = ['']
        for c in params:
            d += c in '([{<'; d -= c in ')]}>'
            if c == ',' and d <= 0: part.append('')
            else: part[-1] += c
        m = re.match(r'\s*(%s)\s*\??\s*(?::\s*([^=]+))?' % ID, part[i]) if i < len(part) else None
        return None if not m or re.fullmatch(r'\s*string\s*', m.group(2) or '') else m.group(1)
    def follow(a, b, v):
        """The chunk is handed to another function in this file: look there too, one step"""
        for m in re.finditer(r'(?<![\w$])(?:this\.)?(%s)\(' % ID, s[a:b]):
            name = m.group(1)
            if name in ('if', 'while', 'for', 'switch', 'return', 'String', 'function', 'push', 'resolve'): continue
            p = a + m.end() - 1; args = [x.strip() for x in s[p + 1:close(s, p)].split(',')]
            if m.start() and s[a + m.start() - 1] == '.' or v not in args or (name, v) in followed: continue
            followed.add((name, v)); i = args.index(v)
            for params, c, d in body_of(name):
                q = param(params, i)
                if q: chunk(c, d, q, step=False)
    def decode_calls(a, b, names):
        """decode(x) with x coming from the stream and no { stream: true }"""
        if not names: return
        alt = '|'.join(map(re.escape, names))
        for m in DEC.finditer(s, a, b):
            p = m.end() - 1; e = close(s, p); arg = s[p + 1:e]; who = m.group(1)
            if not re.match(r'\s*(?:new\s+Uint8Array\(\s*)?(?:%s)\s*\)?\s*(?:as\b[^,]*|!)?\s*(,|$)' % alt, arg): continue
            if re.search(r'\bstream\b', arg) or ',' in arg and not re.search(r',\s*\{\s*\}\s*$|,\s*$', arg): continue
            if who.startswith('new'):
                if not OTHER.search(src[m.start(1):m.end(1)]): add(m.start(), 'js-fresh-decoder')
            elif re.split(r'[?!]?\.', who)[-1] in decoders: add(m.start(), 'js-no-stream')
        for m in re.finditer(r'Buffer\.from\(\s*(?:%s)\s*\)\s*\.toString\(\s*(\)|[\'"`])' % alt, s[a:b]):
            p = a + m.end() - 1
            if m.group(1) == ')' or not OTHER.search(src[p:close(s, s.rfind('(', 0, p + 1))]): add(a + m.start(), 'js-buffer-string')
    def strings(a, b, v, sure=True):
        """chunk.toString(), String(chunk), `${chunk}` or text += chunk. sure: the source is known to give bytes"""
        V = re.escape(v); t = s[a:b]
        for m in re.finditer(r'(?<![\w$.])%s\s*(?:\??\.(?:slice|subarray)\([^()]*\))?\s*[?!]?\.toString\s*(?:\?\.)?\(' % V, t):
            p = a + m.end() - 1; arg = src[p + 1:close(s, p)]
            if OTHER.search(arg) or arg.strip() and not re.match(r'\s*[\'"`]utf-?8[\'"`]\s*$', arg, re.I): continue
            add(a + m.start(), 'js-buffer-string')
        if not sure or re.search(r'isBuffer\(\s*%s\s*\)' % V, t): return
        for m in re.finditer(r'(?<![\w$.])String\(\s*%s\s*\)|\$\{\s*%s\s*\}' % (V, V), t): add(a + m.start(), 'js-buffer-string')
        for m in re.finditer(r'(?<![\w$])((?:%s\.)*(%s))\s*(?:\+=\s*|=\s*\1\s*\+\s*)%s\s*(?=[;\n}),]|\Z)' % (ID, ID, V), t):
            if re.search(r'(?<![\w$])%s\s*(?::\s*string\s*)?=\s*(["\'`])\s*\1' % re.escape(m.group(2)), s): add(a + m.start(), 'js-buffer-string')
    def chunk(a, b, v, sure=True, step=True):
        names = {v} | set(re.findall(r'(?:const|let|var)\s+(%s)\s*(?::[^=;]{1,160})?=\s*%s(?:[?!]?\.\w+)*[?!]?\.(?:Bytes|bytes|body|data)\b' % (ID, re.escape(v)), s[a:b]))
        decode_calls(a, b, names); strings(a, b, v, sure)
        if step: follow(a, b, v)
    def handler(a, b):
        """A callback written in place (its parameter and body), or the name of one"""
        t = s[a:b]
        f = re.match(r'\s*(?:async\s*)?(?:function\b[^(]*)?\(\s*(%s)\s*\??\s*(?::\s*([^,)]*))?[^)]*\)|\s*(?:async\s+)?(%s)\s*=>' % (ID, ID), t)
        if f:
            if re.fullmatch(r'\s*string\s*', f.group(2) or ''): return
            chunk(a + f.end(), b, f.group(1) or f.group(3)); return
        f = re.match(r'\s*(?:this\.)?(%s)(?:\.bind\([^()]*\))?\s*$' % ID, t)
        if f:
            for params, c, d in body_of(f.group(1)):
                q = param(params, 0)
                if q: chunk(c, d, q)
    # reader.read() in a loop
    for m in re.finditer(r'\b(?:while|for)\s*\(|\bdo\s*\{', s):
        if m.group().startswith('do'): b0 = m.end() - 1
        else:
            b0 = close(s, m.end() - 1) + 1
            while b0 < len(s) and s[b0].isspace(): b0 += 1
            if b0 >= len(s) or s[b0] != '{': continue
        b1 = close(s, b0); part = s[m.start():b1]; names = set(); rd = re.search(r'\bawait\s+((?:%s[?!]?\.)*%s)[?!]?\.read\(' % (ID, ID), part) if '.read(' in part else None
        if not rd or is_text(rd.group(1)) or is_text(clean(rd.group(1)).split('.')[-1]): continue
        for r in re.finditer(r'\{([^{}]*)\}\s*(?::[^=;]{1,160})?=\s*\(*\s*await\s+[\w$.?!]+\.read\(', part):
            x = re.search(r'\bvalue\b\s*(?::\s*(%s))?' % ID, r.group(1))
            if x: names.add(x.group(1) or 'value')
        for r in re.finditer(r'(%s)\s*(?::[^=;]{1,160})?=\s*\(*\s*await\s+[\w$.?!]+\.read\(' % ID, part): names.add(r.group(1) + '.value')
        for r in re.finditer(r'(?:const|let|var)\s+(%s)\s*(?::[^=;]{1,160})?=\s*(%s)\s*[;\n]' % (ID, '|'.join(map(re.escape, names)) or '$^'), part): names.add(r.group(1))
        decode_calls(b0, b1, names)
        for v in names:
            if '.' not in v: follow(b0, b1, v)
    # reader.read().then(({ value }) => ...)
    for m in re.finditer(r'((?:%s[?!]?\.)*%s)[?!]?\.read\(\s*\)\s*\.then\(' % (ID, ID), s if '.read(' in s and '.then(' in s else ''):
        a = m.end(); b = close(s, a - 1)
        if is_text(m.group(1)): continue
        f = re.match(r'\s*(?:async\s*)?(?:function\b[^(]*)?\(?\s*(?:\{([^{}]*)\}|(%s))' % ID, s[a:b])
        if f:
            x = re.search(r'\bvalue\b\s*(?::\s*(%s))?' % ID, f.group(1) or ''); decode_calls(a, b, {(x.group(1) or 'value') if x else f'{f.group(2)}.value'})
        else:
            f = re.match(r'\s*(?:this\.)?(%s)\s*$' % ID, s[a:b])
            for params, c, d in body_of(f.group(1)) if f else []:
                x = re.search(r'\bvalue\b\s*(?::\s*(%s))?' % ID, params); decode_calls(c, d, {(x.group(1) or 'value') if x and '{' in params else f'{param(params, 0)}.value'})
    # for await (const chunk of stream)
    for m in re.finditer(r'\bfor\s+await\s*\(\s*(?:const|let|var)\s+(%s)\s+of\s+' % ID, s):
        q = close(s, s.index('(', m.start())); srcx = src[m.end():q]; b0 = q + 1
        while b0 < len(s) and s[b0].isspace(): b0 += 1
        e = s.find('\n', b0); b1 = close(s, b0) if b0 < len(s) and s[b0] == '{' else e if e > 0 else len(s)
        if is_text(srcx) or re.search(r'\bon\(', srcx): continue
        # a loop over a model's text is already text; only these are known to give bytes
        chunk(b0, b1, m.group(1), bool(re.search(r'\b(req|request|stdin|stdout|stderr|createReadStream|IncomingMessage)\b', srcx + ' ' + made(srcx.strip()))))
    # emitter.on('data', chunk => ...)
    for m in re.finditer(r'[?!]?\.\s*(?:on|addListener)\s*\(\s*(["\'])', s):
        q = m.end() - 1; e = src.find(m.group(1), q + 1)
        if src[q + 1:e] != 'data': continue
        i = m.start()                                   # walk back over .on('error', ...) to the stream itself
        while True:
            while i > 0 and s[i - 1].isspace(): i -= 1
            if i > 0 and s[i - 1] == ')':
                d = 0; k = i - 1
                while k >= 0:
                    d += s[k] in ')]}'; d -= s[k] in '([{'
                    if d == 0: break
                    k -= 1
                w = re.search(r'(?:%s\s*[?!]?\s*\.\s*)*%s\s*$' % (ID, ID), s[max(0, k - 200):k])
                if w and re.search(r'[?!]?\.\s*(on|once|addListener)\s*$', s[max(0, k - 200):k]): i = max(0, k - 200) + re.search(r'\s*[?!]?\s*\.\s*(on|once|addListener)\s*$', s[max(0, k - 200):k]).start(); continue
                who = src[max(0, k - 200) + w.start():i] if w else ''
            else:
                w = re.search(r'(?:%s\s*[?!]?\s*\.\s*)*%s$' % (ID, ID), s[max(0, i - 200):i]); who = w.group() if w else ''
            break
        if not who or '(' in who and not re.search(r'createReadStream', who): continue
        if is_text(who) or '(' not in who and (NOT_BYTES.search(clean(who).split('.')[-1]) or is_text(clean(who).split('.')[-1]) and '.' not in clean(who)): continue
        call = s.rfind('(', 0, q + 1); comma = s.find(',', e)
        if comma > 0: handler(comma + 1, close(s, call))
    # new Transform({ transform(chunk, encoding, callback) {...} }) and new TransformStream({ transform(chunk, controller) {...} })
    if re.search(r'\bTransform(Stream)?\b', s) and not re.search(r'objectMode|ObjectMode', s):
        for params, a, b in body_of('transform') + body_of('_transform'):
            q = param(params, 0)
            if q and param(params, 1): (chunk if 'ontroller' not in params else lambda a, b, q: decode_calls(a, b, {q}))(a, b, q)
        for m in re.finditer(r'\btransform\s*:\s*(?:async\s*)?(?:function\b[^(]*)?\(\s*(%s)[^)]*\)' % ID, s):
            decode_calls(m.end(), close(s, s.rfind('{', 0, m.start())), {m.group(1)})
    return sorted(found.items())

# ---------- Python ----------
BYTES = {'iter_content', 'iter_bytes', 'aiter_bytes', 'iter_raw', 'aiter_raw', 'iter_chunked', 'iter_any', 'iter_chunks', 'stream_bytes', 'iter_chunk'}
def scan_py(src):
    if not re.search(r'\bdecode\(|\bstr\(', src) or not re.search(r'\b(recv|read1?|%s)\(' % '|'.join(sorted(BYTES)), src): return []
    tree = ast.parse(src); found = {}
    def called(n): return n.func.attr if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) else ''
    def fixed(n):
        """4096, 1024 * 8, CHUNK_SIZE. A length that was read from the stream is not a cut."""
        if isinstance(n, ast.Constant): return isinstance(n.value, int) and n.value > 0
        if isinstance(n, ast.BinOp): return fixed(n.left) and fixed(n.right)
        name = n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else ''
        return bool(re.search(r'^_?[A-Z][A-Z0-9_]*$|chunk|buf|block', name)) and 'zmq' not in ast.dump(n)
    def reads(n):
        n = n.value if isinstance(n, ast.Await) else n; c = called(n)
        if not isinstance(n, ast.Call): return False
        if c == 'read' and len(n.args) == 2 and isinstance(n.func, ast.Attribute) and getattr(n.func.value, 'id', '') == 'os': return fixed(n.args[1])
        return c in ('recv', 'read', 'read1') and isinstance(n.func, ast.Attribute) and len(n.args) == 1 and fixed(n.args[0])
    def byte_source(n):
        c = called(n)
        if c in BYTES: return not any(k.arg == 'decode_unicode' and getattr(k.value, 'value', 0) for k in n.keywords)
        return c == 'iter' and bool(n.args) and isinstance(n.args[0], ast.Lambda) and reads(n.args[0].body)
    def utf8(args, kw):
        enc = [a for a in args[:1]] + [k.value for k in kw if k.arg == 'encoding']
        return not enc or isinstance(enc[0], ast.Constant) and bool(re.match(r'utf[-_]?8$', str(enc[0].value), re.I))
    def uses(nodes, hit):
        for st in nodes:
            for n in ast.walk(st):
                if called(n) == 'decode' and isinstance(n.func, ast.Attribute) and hit(n.func.value) and utf8(n.args, n.keywords): found.setdefault(n.lineno, 'py-chunk-decode')
                elif called(n) == 'str' and len(n.args) + len(n.keywords) > 1 and n.args and hit(n.args[0]) and utf8(n.args[1:], n.keywords): found.setdefault(n.lineno, 'py-chunk-decode')
    def name(v, body, own=None):
        """The variable, unless the loop gives it another value (joined bytes, for example)"""
        again = [x for st in body for x in ast.walk(st) if x is not own and isinstance(x, (ast.Assign, ast.AugAssign)) and any(getattr(t, 'id', None) == v for t in (x.targets if isinstance(x, ast.Assign) else [x.target])) and not (isinstance(x, ast.Assign) and reads(x.value))]
        return (lambda n: False) if again else (lambda n: isinstance(n, ast.Name) and n.id == v)
    first = lambda t: t.elts[0] if isinstance(t, ast.Tuple) and t.elts else t
    for n in ast.walk(tree):
        if isinstance(n, (ast.For, ast.AsyncFor)) and byte_source(n.iter):
            t = first(n.target)
            if isinstance(t, ast.Name): uses(n.body, name(t.id, n.body))
        elif isinstance(n, (ast.GeneratorExp, ast.ListComp)):
            for g in n.generators:
                if byte_source(g.iter) and isinstance(first(g.target), ast.Name): v = first(g.target).id; uses([n.elt], lambda x, v=v: isinstance(x, ast.Name) and x.id == v)
        if isinstance(n, ast.While):
            uses(n.body, reads)
            for st in ast.walk(n):
                if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and reads(st.value): uses(n.body, name(st.targets[0].id, n.body, st))
                elif isinstance(st, ast.NamedExpr) and reads(st.value): uses(n.body, name(st.target.id, n.body))
    return sorted(found.items())

def files(paths, tests):
    for p in paths:
        if os.path.isfile(p): yield p; continue
        for d, ds, fs in os.walk(p):
            ds[:] = sorted(x for x in ds if x not in SKIP and (tests or not TEST.search(x)))
            for f in sorted(fs):
                if f.endswith(JS + ('.py',)) and not re.search(r'\.min\.|\.d\.[mc]?ts$|\.bundle\.', f) and (tests or not TEST.search(f)): yield os.path.join(d, f)

def scan(path):
    try:
        if os.path.getsize(path) > 1_500_000: return None
        src = open(path, encoding='utf-8', errors='replace').read()
    except OSError: return None
    try: hits = scan_py(src) if path.endswith('.py') else scan_js(src)
    except (SyntaxError, ValueError, RecursionError): return None
    L = src.splitlines()
    near = lambda n: ' '.join(L[max(0, n - 4):n])
    return [dict(file=path, line=n, rule=r, stderr=bool(re.search('stderr', near(n), re.I)) and not re.search('stdout', L[n - 1]), code=L[n - 1].strip()[:160], fix=FIX[r]) for n, r in hits if 'cutchar-ok' not in ' '.join(L[max(0, n - 2):n])]

def main(a):
    if not a or '-h' in a or '--help' in a: print(__doc__); return 0 if a else 2
    if '--version' in a: print(__version__); return 0
    js, tests, noerr = '--json' in a, '--tests' in a, '--no-stderr' in a; paths = [x for x in a if not x.startswith('--')]
    bad = [x for x in a if x.startswith('--') and x not in ('--json', '--tests', '--no-stderr')] + [p for p in paths if not os.path.exists(p)]
    if bad or not paths: print('cutchar: cannot use ' + ', '.join(bad or ['an empty path list']), file=sys.stderr); return 2
    n = 0; out = []; unread = []
    for f in files(paths, tests):
        n += 1; h = scan(f)
        if h is None: unread.append(f)
        else: out += h
    if noerr: out = [h for h in out if not h['stderr']]
    if js: print(json.dumps(dict(files=n, unread=unread, findings=out), ensure_ascii=False, indent=1))
    else:
        for h in out: print(f"{h['file']}:{h['line']}: {h['rule']}{' (stderr)' if h['stderr'] else ''}\n    {h['code']}")
        for r in sorted({h['rule'] for h in out}): print(f'\n{r}: {FIX[r]}')
        print(f"\n{len(out)} found in {n} files" + (f'\n{len(unread)} NOT CHECKED (syntax error, too large or unreadable):\n  ' + '\n  '.join(unread) if unread else ''))
    return 1 if out else 2 if unread else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
