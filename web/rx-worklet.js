// Integrate mono PCM into 8 kHz samples, retaining fractional phase across input blocks.
class ReceiverInput extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 8000;
    this.remaining = this.ratio;
    this.sum = 0;
    this.block = new Int16Array(1440);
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
            this.port.postMessage(this.block, [this.block.buffer]);
            this.block = new Int16Array(1440);
            this.index = 0;
          }
        }
      }
    }
    return true;
  }
}
registerProcessor("scribe-receiver", ReceiverInput);
