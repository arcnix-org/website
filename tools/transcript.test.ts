import assert from 'node:assert/strict';
import test from 'node:test';
import { transcript } from '../src/lib/transcript.ts';

test('keeps cue text and start times without IDs, settings or notes', () => {
  const vtt = [
    '\uFEFFWEBVTT Example', '', 'NOTE editor comment', 'continued', '',
    'intro', '00:00:03.500 --> 00:04.900 line:59%', 'First line', '第二行', '',
    '00:05.000 --> 00:07.000', 'Short time', '',
    '01:05:10.100 --> 01:05:15.000', 'After an hour',
  ].join('\r\n');
  assert.deepEqual(transcript(vtt, 'tour.vtt'), [
    { time: '00:03', words: 'First line 第二行' },
    { time: '00:05', words: 'Short time' },
    { time: '01:05:10', words: 'After an hour' },
  ]);
});

test('reports the file and line for invalid captions', () => {
  const header = 'WEBVTT\n\n';
  for (const [input, line] of [
    ['', 1],
    [header + 'NOTE no cues', 1],
    [header + '00:03.000 --> 00:04.000', 3],
    [header + '00:03.000 --> 00:01.000\nReverse', 3],
    [header + 'intro\n00:60.000 --> 01:03.000\nBad timestamp', 4],
    [header + '00:03.000 --> 00:04.000\nA\n00:04.000 --> 00:05.000\nB', 5],
    [header + '00:03.000 --> 00:04.000\nA\n\n00:02.000 --> 00:03.000\nB', 6],
  ] as const) {
    assert.throws(() => transcript(input, 'tour.vtt'), new RegExp('tour\\.vtt:' + line + ':'));
  }
});
