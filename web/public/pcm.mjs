// Carry the fractional source position across render quanta. Average each output
// interval before quantization to attenuate high frequencies before decimation.
export class PCM {
  constructor(rate, send) {
    if (rate < 16000) throw Error("Unsupported sample rate");
    this.rate = rate; this.send = send; this.phase = 0; this.sum = 0;
    this.frame = new ArrayBuffer(3200); this.view = new DataView(this.frame); this.used = 0;
  }
  push(channels) {
    for (let i = 0; i < (channels[0]?.length ?? 0); i++) {
      let sample = 0;
      for (const channel of channels) sample += channel[i];
      sample /= channels.length;
      let left = 16000;
      while (left > 0) {
        const take = Math.min(left, this.rate - this.phase);
        this.sum += take * sample; this.phase += take; left -= take;
        if (this.phase === this.rate) { this.write(this.sum / this.phase); this.phase = 0; this.sum = 0; }
      }
    }
  }
  write(value) {
    value = Math.max(-1, Math.min(1, value));
    this.view.setInt16(this.used, Math.round(value * (value < 0 ? 32768 : 32767)), true);
    this.used += 2;
    if (this.used === this.frame.byteLength) this.flush();
  }
  flush() {
    if (this.used) this.send(this.frame.slice(0, this.used));
    this.used = 0;
  }
  finish() { if (this.phase) this.write(this.sum / this.phase); this.flush(); }
}
