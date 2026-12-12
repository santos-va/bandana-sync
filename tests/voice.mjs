import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

test('worklet sends level readings in silence and bounded mono PCM during speech', () => {
  const events = [];
  let Processor;
  runInNewContext(readFileSync(new URL('../apps/mobile/voice-worklet.js', import.meta.url), 'utf8'), {
    AudioWorkletProcessor: class { port = {postMessage: value => events.push(value)}; },
    sampleRate: 48000,
    registerProcessor: (_, implementation) => { Processor = implementation; }
  });
  const worklet = new Processor();
  const frame = value => worklet.process([[new Float32Array(1024).fill(value)]]);
  frame(0);
  assert.equal(events.at(-1).rms, 0);
  assert.equal(events.at(-1).pcm, undefined);
  frame(0.25);
  assert.equal(events.at(-1).rms, 0.25);
  assert.equal(new Int16Array(events.at(-1).pcm)[0], 8192);
  assert.equal(events.at(-1).pcm.byteLength, 2048);
  for (let i = 0; i < 12; i++) frame(0);
  assert.equal(events.at(-1).pcm, undefined);
});
