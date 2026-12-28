class PcmRecorder extends AudioWorkletProcessor {
  constructor() {
    super()
    this.samples = new Int16Array(sampleRate)
    this.used = 0
    this.stopped = false
    this.port.onmessage = () => {
      this.stopped = true
      this.flush()
      this.port.postMessage('done')
    }
  }

  flush() {
    if (!this.used) return
    const chunk = this.samples.subarray(0, this.used)
    this.port.postMessage(chunk, [chunk.buffer])
    this.samples = new Int16Array(sampleRate)
    this.used = 0
  }

  process(inputs) {
    const channel = inputs[0][0]
    if (this.stopped || !channel) return !this.stopped
    for (const sample of channel) {
      const clipped = Math.max(-1, Math.min(1, sample))
      this.samples[this.used++] = Math.round(clipped * (clipped < 0 ? 32768 : 32767))
      if (this.used === this.samples.length) this.flush()
    }
    return true
  }
}

registerProcessor('pcm-recorder', PcmRecorder)
