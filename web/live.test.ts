import assert from 'node:assert/strict';
import test from 'node:test';
import {PCM} from './public/pcm.mjs';
import {type Segment, update} from './transcript';
for (const rate of [44100,48000]) test(`PCM ${rate} → 16000 across callbacks`, () => {
  const frames: ArrayBuffer[] = [];
  const pcm = new PCM(rate,(f:ArrayBuffer)=>frames.push(f));
  for (let offset=0;offset<rate;offset+=128) pcm.push([new Float32Array(Math.min(128,rate-offset)).fill(-0.5)]);
  pcm.finish();
  assert.equal(frames.reduce((n,x)=>n+x.byteLength,0),32000);
  assert.deepEqual([...new Uint8Array(frames[0]).slice(0,2)],[0,192]);
});
test('replace drafts; immutable final', () => {
  const a:Segment = {type:'partial',segment_id:1,text:'xin',revision:1};
  const b:Segment = {...a,type:'final',revision:2,text:'Xin chào'};
  assert.deepEqual(update(update(update([],a),b),{...a,revision:3}),[b]);
});
