import { appendFileSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { it } from 'vitest';
import { HookRunner } from './hookRunner.js';
import { HookEventName, HooksConfigSource, HookType } from './types.js';

// SessionStart hooks that print Chinese project notes. Measures how often the text for the model is broken.
it('measures Chinese hook output', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'hook-'));
  for (const lines of [100, 400, 1600, 6400]) {
    const file = join(dir, `notes${lines}.py`);
    writeFileSync(file, `for i in range(${lines}):\n    print(f"{i}: 会议记录和待办事项的整理结果")\n`);
    const expected = Array.from({ length: lines }, (_, i) => `${i}: 会议记录和待办事项的整理结果`).join('\n');
    let broken = 0, chars = 0, sample = '';
    for (let run = 0; run < 20; run++) {
      const result = await new HookRunner().executeHook(
        { type: HookType.Command, command: `python3 ${file}`, source: HooksConfigSource.Project } as never,
        HookEventName.SessionStart,
        { session_id: 's', transcript_path: '', cwd: dir, hook_event_name: 'SessionStart', timestamp: '' } as never,
      );
      const context = String(result.output?.hookSpecificOutput?.['additionalContext']);
      if (context !== expected) broken++;
      chars += context.split('\uFFFD').length - 1;
      sample ||= context.split('\n').find((line) => line.includes('\uFFFD')) ?? '';
    }
    appendFileSync(process.env['RESULT']!, JSON.stringify({ os: process.platform, bytes: Buffer.byteLength(expected), runs: 20, broken, replacementChars: chars, sample }) + '\n');
  }
}, 300_000);
