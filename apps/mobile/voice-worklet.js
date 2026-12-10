// Fixed 1024-sample mono frames keep each write below the atomic pipe limit.
class VoiceFrames extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = new Int16Array(1024);
    this.offset = 0;
    this.energy = 0;
    this.hold = 0;
  }
  process(inputs) {
    const channel = inputs[0][0];
    if (!channel) return true;
    for (const sample of channel) {
      this.energy += sample * sample;
      this.frame[this.offset++] = Math.round(Math.max(-1, Math.min(1, sample)) * 32767);
      if (this.offset === this.frame.length) {
        const rms = Math.sqrt(this.energy / this.offset);
        if (rms >= 0.008) this.hold = Math.ceil(0.2 * sampleRate / this.offset);
        if (this.hold > 0) {
          this.hold--;
          this.port.postMessage({rms, pcm: this.frame.buffer}, [this.frame.buffer]);
          this.frame = new Int16Array(1024);
        } else {
          this.port.postMessage({rms});
        }
        this.energy = this.offset = 0;
      }
    }
    return true;
  }
}
registerProcessor('bandana-voice', VoiceFrames);
