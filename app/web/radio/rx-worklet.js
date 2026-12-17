// Integrate mono PCM into 8 kHz samples, retaining fractional phase across input blocks.
class ReceiverInput extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 8000;
    this.remaining = this.ratio;
    this.sum = 0;
    // Four transferable credits (720 ms at 8 kHz) plus the block being filled.
    // The worker returns each buffer through the main thread after decoding.
    this.free = Array.from({ length: 4 }, () => new Int16Array(1440));
    this.block = new Int16Array(1440);
    this.port.onmessage = ({ data }) => {
      if (data instanceof Int16Array && data.length === 1440 && this.free.length < 4) this.free.push(data);
    };
    this.index = 0;
  }
  process(inputs) {
    for (const value of inputs[0][0] || []) {
      let input = 1;
      while (input > 1e-8) {
        const weight = Math.min(input, this.remaining);
        this.sum += value * weight;
        input -= weight;
        this.remaining -= weight;
        if (this.remaining < 1e-8) {
          this.block[this.index++] = Math.max(
            -32768,
            Math.min(32767, Math.round((32768 * this.sum) / this.ratio)),
          );
          this.sum = 0;
          this.remaining = this.ratio;
          if (this.index === this.block.length) {
            // Never wait on the audio thread. Drop this whole symbol if the
            // consumer stalled, keeping resampling phase and memory bounded.
            if (this.free.length) {
              this.port.postMessage(this.block, [this.block.buffer]);
              this.block = this.free.pop();
            }
            this.index = 0;
          }
        }
      }
    }
    return true;
  }
}
registerProcessor("scribe-receiver", ReceiverInput);
