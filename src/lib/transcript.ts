// Transcript subset for the site's plain-text WebVTT files. The browser
// renders cue settings itself. The transcript needs just the start and text.
function timestamp(value: string) {
  if (!/^(?:\d{2,}:)?[0-5]\d:[0-5]\d\.\d{3}$/.test(value)) return NaN;
  return value.split(':').reduce((total, field) => total * 60 + Number(field), 0);
}

export function transcript(source: string, file: string) {
  const lines = source.replace(/^\uFEFF/, '').split(/\r\n?|\n/);
  const cues: { time: string; words: string }[] = [];
  const fail = (index: number, message: string): never => {
    throw new Error(file + ':' + (index + 1) + ': ' + message);
  };
  if (!/^WEBVTT(?:[ \t].*)?$/.test(lines[0])) fail(0, 'Missing WEBVTT header');
  if (lines[1]?.trim()) fail(1, 'Expected a blank line after the header');

  let previous = 0;
  for (let i = 2; i < lines.length;) {
    if (!lines[i].trim()) {
      i++;
      continue;
    }
    const first = i;
    while (i < lines.length && lines[i].trim()) i++;
    if (/^NOTE(?:[ \t]|$)/.test(lines[first])) continue;

    const timing = lines[first].includes('-->') ? first : first + 1;
    if (timing >= i) fail(first, 'Missing cue timing');
    const [from, arrow, to] = lines[timing].trim().split(/[ \t]+/);
    const start = timestamp(from);
    if (arrow !== '-->' || !(start >= previous && timestamp(to) > start)) {
      fail(timing, 'Invalid or out-of-order cue timing');
    }
    previous = start;
    const text = lines.slice(timing + 1, i);
    if (!text.length) fail(timing, 'Missing cue text');
    const extra = text.findIndex(line => line.includes('-->'));
    if (extra >= 0) fail(timing + 1 + extra, 'Expected a blank line before the next cue');

    const time = from.split('.')[0].replace(/^00:(?=\d\d:)/, '');
    cues.push({ time, words: text.join(' ') });
  }
  if (!cues.length) fail(0, 'No captions found');
  return cues;
}
