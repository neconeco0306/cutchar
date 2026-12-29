# cutchar

Finds JavaScript, TypeScript and Python code that breaks a character when a stream is cut in the middle of it.

日本語の説明は[下](#日本語)にあります。

```js
child.stdout.on('data', chunk => { out += chunk.toString(); });
```

This works in English. `あ` is three bytes, and a chunk can end after the first or second one. Then `toString()` gives `�`, and the character is lost. JavaScript shows no error. Python's `decode()` raises `UnicodeDecodeError`. Tests in English do not notice either one.

[demo/demo.mjs](demo/demo.mjs) reads 400,000 Japanese characters from a child process. On my Mac:

```
out += chunk.toString()      { chunks: 147, broken: 243, same: false }
stdout.setEncoding('utf8')   { chunks: 147, broken: 0, same: true }
```

## Use

One file, no dependencies, Python 3.9 or later. It reads your code and does not run it.

```sh
curl -O https://raw.githubusercontent.com/neconeco0306/cutchar/main/cutchar.py
python3 cutchar.py src
```

```
src/search.ts:234: js-buffer-string
    stdout += chunk.toString();

js-buffer-string: Use one StringDecoder per stream: ...

1 found in 212 files
```

The exit code is 1 when it finds something and 2 when a file could not be checked, so it can run in CI.

- `--json` prints JSON.
- `--no-stderr` leaves out handlers that only collect stderr.
- `--tests` also reads tests and examples.
- A comment with `cutchar-ok` on the line, or the line above, ignores it.
- Folders such as `node_modules`, `dist`, `build`, `out` and `vendor` are always skipped, and so are `*.min.*` and `*.d.ts` files.

## What it finds

| Rule | Code | Fix |
|---|---|---|
| `js-fresh-decoder` | `new TextDecoder().decode(value)` in a read loop | One decoder before the loop, `decode(value, { stream: true })`, and `decode()` at the end |
| `js-no-stream` | `decoder.decode(value)` in a read loop | `decoder.decode(value, { stream: true })`, and `decode()` at the end |
| `js-buffer-string` | `chunk.toString()` or `text += chunk` in `on('data')` | One `StringDecoder` per stream: `text += decoder.write(chunk)`, and `decoder.end()` at the end |
| `py-chunk-decode` | `chunk.decode()` in `iter_content`, `iter_bytes`, `recv` or `read(n)` loops | One `codecs.getincrementaldecoder('utf-8')()` per stream, with `final=True` at the end |

`stream.setEncoding('utf8')` is a shorter fix for `js-buffer-string`. Use it only when nothing needs the chunk as a Buffer: `chunk.length` then counts characters, and `Buffer.concat` fails.

It also follows a chunk one step into another function in the same file.

## How well it works

I ran it on the source of 16 popular AI apps and libraries in December 2026: Cline, Continue, Mastra, Qwen Code, LibreChat, Dify, Chatbox, AnythingLLM, Open WebUI, Vercel AI SDK, LangChain.js and others. It read about 50,000 files in one minute and reported 93 lines.

Two AI reviews that did not write the tool read all 93 lines and where their data comes from:

| | Lines |
|---|---|
| Broken text can reach a user or a model, such as search results or command output | 17 |
| Real, but the effect is small: error logs, development scripts, unused code, output that is almost always ASCII | 74 |
| Wrong | 2 |

This is a reading of the code. The reviews did not run the apps.

I ran one of the lines for real, on Linux and macOS: the hook runner of Qwen Code (`cd706455de`), with a hook that prints Chinese text, 20 times for each size. With 312 KB the text was broken in 20 of 20 runs. With 77 KB or less it was never broken. With one `StringDecoder` per stream it was never broken at any size. So a line can be a real bug and still need a large or slow output to show. The test is on the branch [repro/qwen-code-hook](https://github.com/neconeco0306/cutchar/tree/repro/qwen-code-hook).

People find this bug by hand too. [mastra#25959](https://github.com/mastra-ai/mastra/issues/25959) is one that was reported and fixed. [cline#16222](https://github.com/cline/cline/pull/16222) proposes a fix for a line that cutchar reports.

It does not find everything. Known gaps: a chunk that goes to a function in another file, a recursive `read()` without a loop, `on('readable')` with `read()`, `chunks.map(b => b.toString()).join('')`, and a single `recv()` outside a loop. The Python rule has only been tested on small examples, because the Python projects I scanned had none of these bugs. It can be wrong about an emitter named `data` that sends whole messages. Use `cutchar-ok` there.

[sutuy](https://github.com/keynertyc/sutuy) does something different: it tests your own stream reader with every possible cut. Use it when you know which function to test.

## 日本語

データを少しずつ受け取るたびに文字へ変えて、日本語が「�」に化けるコードを探します。「あ」は3バイトなので、受け取りの切れ目が字の途中に来ると、その字が壊れます。エラーは出ず、英語の試験では気づけません。

`python3 cutchar.py 調べるフォルダ` で、危ない行と直し方が出ます。コードを読むだけで、実行も変更もしません。

---

Made with an AI assistant (Claude). MIT license.
