import { chmodSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { expect, it } from 'vitest';
import { HookRunner } from './hookRunner.js';
import { HookEventName, HooksConfigSource, HookType } from './types.js';

// A SessionStart hook that prints 400 lines of project notes (about 20 KB).
it('keeps Chinese hook output intact', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'hook-'));
  const file = join(dir, 'notes.py');
  writeFileSync(file, 'for i in range(400):\n    print(f"{i}: 会议记录和待办事项的整理结果")\n');
  chmodSync(file, 0o755);
  const expected = Array.from({ length: 400 }, (_, i) => `${i}: 会议记录和待办事项的整理结果`).join('\n');
  const result = await new HookRunner().executeHook(
    { type: HookType.Command, command: `python3 ${file}`, source: HooksConfigSource.Project } as never,
    HookEventName.SessionStart,
    { session_id: 's', transcript_path: '', cwd: dir, hook_event_name: 'SessionStart', timestamp: '' } as never,
  );
  const context = String(result.output?.hookSpecificOutput?.['additionalContext']);
  const bad = context.split('\n').filter((line) => line.includes('\uFFFD'));
  console.log(JSON.stringify({ success: result.success, length: context.length, expected: expected.length, replacementChars: context.split('\uFFFD').length - 1, bad: bad.slice(0, 3) }));
  expect(context).toBe(expected);
});
