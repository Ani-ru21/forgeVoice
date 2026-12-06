class ForgeVoicePlaybackProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.queue = [];
    this.current = null;
    this.offset = 0;
    this.maxChunks = 20;
    this.port.onmessage = (event) => {
      if (event.data && event.data.type === "clear") {
        this.queue = [];
        this.current = null;
        this.offset = 0;
        return;
      }
      if (event.data instanceof ArrayBuffer) {
        if (this.queue.length >= this.maxChunks) this.queue.shift();
        this.queue.push(new Int16Array(event.data));
      }
    };
  }
  process(_inputs, outputs) {
    const output = outputs[0][0];
    for (let i = 0; i < output.length; i += 1) {
      if (!this.current || this.offset >= this.current.length) {
        this.current = this.queue.shift() || null;
        this.offset = 0;
      }
      output[i] = this.current ? this.current[this.offset++] / 32768 : 0;
    }
    return true;
  }
}
registerProcessor("forgevoice-playback", ForgeVoicePlaybackProcessor);
