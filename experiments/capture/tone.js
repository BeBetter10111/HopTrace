import { wav, sampleRate } from './wav.js'

const samples = new Int16Array(sampleRate)
for (let index = 0; index < samples.length; index++) {
  samples[index] = Math.round(6000 * Math.sin(2 * Math.PI * 440 * index / sampleRate))
}
document.querySelector('#tone').src = URL.createObjectURL(wav([samples]))
