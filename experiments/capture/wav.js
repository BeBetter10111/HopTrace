export const sampleRate = 16_000

export function wav(chunks) {
  const dataSize = chunks.reduce((total, chunk) => total + chunk.byteLength, 0)
  const header = new DataView(new ArrayBuffer(44))
  const text = new TextEncoder()
  const bytes = new Uint8Array(header.buffer)
  bytes.set(text.encode('RIFF'), 0)
  header.setUint32(4, dataSize + 36, true)
  bytes.set(text.encode('WAVEfmt '), 8)
  header.setUint32(16, 16, true)
  header.setUint16(20, 1, true) // PCM
  header.setUint16(22, 1, true) // Mono
  header.setUint32(24, sampleRate, true)
  header.setUint32(28, sampleRate * 2, true)
  header.setUint16(32, 2, true)
  header.setUint16(34, 16, true)
  bytes.set(text.encode('data'), 36)
  header.setUint32(40, dataSize, true)
  return new Blob([header.buffer, ...chunks], { type: 'audio/wav' })
}
