import {PCM} from './pcm.mjs';
class Microphone extends AudioWorkletProcessor {
  constructor() {
    super(); this.running = true;
    this.pcm = new PCM(sampleRate, buffer => this.port.postMessage(buffer, [buffer]));
    this.port.onmessage = event => {
      if (event.data === 'stop' && this.running) {
        this.running = false; this.pcm.finish(); this.port.postMessage('stopped');
      }
    };
  }
  process(inputs) { if (this.running) this.pcm.push(inputs[0]); return this.running; }
}
registerProcessor('live-mic', Microphone);
