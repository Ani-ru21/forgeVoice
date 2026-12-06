class ForgeVoiceCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.pending = [];
    this.position = 0;
    this.ratio = sampleRate / 16000;
  }
  process(inputs) {
    const input = inputs[0] && inputs[0][0];
    if (!input) return true;
    for (const sample of input) this.pending.push(sample);
    while (this.position + 1 < this.pending.length) {
      const value = this.pending[Math.floor(this.position)] || 0;
      this.position += this.ratio;
      const clipped = Math.max(-1, Math.min(1, value));
      this.buffer = this.buffer || [];
      this.buffer.push(clipped < 0 ? clipped * 0x8000 : clipped * 0x7fff);
      if (this.buffer.length >= 640) {
        const pcm = new Int16Array(this.buffer.splice(0, 640));
        this.port.postMessage(pcm.buffer, [pcm.buffer]);
      }
    }
    const consumed = Math.floor(this.position);
    if (consumed > 0) {
      this.pending.splice(0, consumed);
      this.position -= consumed;
    }
    return true;
  }
}
registerProcessor("forgevoice-capture", ForgeVoiceCaptureProcessor);
