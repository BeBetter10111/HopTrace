import { sampleRate, wav } from './wav.js'

const consent = document.querySelector('#consent')
const start = document.querySelector('#start')
const stop = document.querySelector('#stop')
const timer = document.querySelector('#timer')
const status = document.querySelector('#status')
const result = document.querySelector('#result')
const playback = document.querySelector('#playback')
const download = document.querySelector('#download')
const levels = document.querySelector('#levels')
const checkpoints = document.querySelector('#checkpoints')

function report(message, error = false) {
  status.textContent = message
  status.classList.toggle('error', error)
}

function showTime(seconds) {
  const minutes = String(Math.floor(seconds / 60)).padStart(2, '0')
  const remainder = String(seconds % 60).padStart(2, '0')
  timer.textContent = minutes + ':' + remainder
}

consent.onchange = () => {
  start.disabled = !consent.checked
}

playback.onloadedmetadata = () => {
  checkpoints.hidden = !Number.isFinite(playback.duration) || playback.duration < 30
}

for (const button of checkpoints.querySelectorAll('button')) {
  button.onclick = () => {
    const position = { start: 0, middle: playback.duration / 2 - 10, end: playback.duration - 20 }
    playback.currentTime = position[button.dataset.position]
    playback.play().catch(() => report('Hãy bấm nút phát để nghe lại.', true))
  }
}

function monitor(context, source, meter) {
  const analyser = context.createAnalyser()
  const buffer = new Float32Array(analyser.fftSize)
  source.connect(analyser)
  meter.value = 0
  return () => {
    analyser.getFloatTimeDomainData(buffer)
    let peak = 0
    for (const sample of buffer) peak = Math.max(peak, Math.abs(sample))
    meter.value = Math.max(peak, meter.value * 0.7)
  }
}

start.onclick = async () => {
  start.disabled = true
  consent.disabled = true
  result.hidden = true
  checkpoints.hidden = true
  if (playback.src) URL.revokeObjectURL(playback.src)
  playback.removeAttribute('src')
  playback.load()
  download.removeAttribute('href')
  showTime(0)
  report('Chọn thẻ cần ghi và bật chia sẻ âm thanh.')

  const tracks = []
  const chunks = []
  let context
  let recorder
  let timeout
  let meterTimer
  let finished = false

  function releaseTracks() {
    for (const track of tracks) track.stop()
  }

  function finish(error) {
    if (finished) return
    finished = true
    clearTimeout(timeout)
    clearInterval(meterTimer)
    levels.hidden = true
    releaseTracks()
    recorder?.port.close()
    context?.close()
    timer.classList.remove('recording')
    stop.disabled = true
    stop.onclick = null
    consent.disabled = false
    start.disabled = !consent.checked
    if (error || !chunks.length) {
      report(error || 'Chưa có dữ liệu âm thanh. Hãy thử lại.', true)
      return
    }
    const url = URL.createObjectURL(wav(chunks))
    playback.src = url
    download.href = url
    result.hidden = false
    report('Đã dừng ghi. Nghe lại để kiểm tra cả micrô và âm thanh của thẻ.')
  }

  function stopRecording() {
    if (stop.disabled) return
    stop.disabled = true
    releaseTracks()
    timer.classList.remove('recording')
    report('Đang chuẩn bị tệp WAV…')
    timeout = setTimeout(() => finish('Không thể hoàn tất bản ghi. Hãy thử lại.'), 5000)
    recorder.port.postMessage('stop')
  }

  try {
    const tab = await navigator.mediaDevices.getDisplayMedia({
      video: true,
      audio: true,
      preferCurrentTab: false,
      selfBrowserSurface: 'exclude',
      systemAudio: 'exclude',
    })
    tracks.push(...tab.getTracks())
    const video = tab.getVideoTracks()[0]
    if (!tab.getAudioTracks().length || video.getSettings().displaySurface !== 'browser') {
      finish('Thiếu âm thanh của thẻ. Chọn một thẻ trình duyệt và bật chia sẻ âm thanh.')
      return
    }

    report('Cho phép sử dụng micrô để bắt đầu ghi.')
    const microphone = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    })
    tracks.push(...microphone.getTracks())
    context = new AudioContext({ sampleRate })
    await context.audioWorklet.addModule('/pcm.js')
    await context.resume()
    if (tracks.some(track => track.readyState !== 'live')) {
      finish('Micrô hoặc thẻ đã ngừng chia sẻ. Hãy thử lại.')
      return
    }

    recorder = new AudioWorkletNode(context, 'pcm-recorder', {
      channelCount: 1,
      channelCountMode: 'explicit',
      outputChannelCount: [1],
    })
    recorder.onprocessorerror = () => finish('Lỗi xử lý âm thanh. Hãy thử lại.')
    let samples = 0
    recorder.port.onmessage = ({ data }) => {
      if (data === 'done') {
        finish()
        return
      }
      chunks.push(data)
      samples += data.length
      showTime(Math.floor(samples / sampleRate))
    }
    // Each input gets half the available range. The worklet outputs silence.
    const updateMeters = []
    for (const [stream, id] of [[microphone, '#mic-level'], [tab, '#tab-level']]) {
      const gain = context.createGain()
      gain.gain.value = 0.5
      const source = context.createMediaStreamSource(stream)
      source.connect(gain).connect(recorder)
      updateMeters.push(monitor(context, source, document.querySelector(id)))
    }
    recorder.connect(context.destination)
    levels.hidden = false
    meterTimer = setInterval(() => {
      for (const update of updateMeters) update()
    }, 120)
    for (const track of tracks) track.onended = stopRecording
    stop.onclick = stopRecording
    stop.disabled = false
    timer.classList.add('recording')
    report('Đang ghi micrô và âm thanh của thẻ.')
  } catch (error) {
    finish(error.name === 'NotAllowedError'
      ? 'Bạn đã hủy hoặc từ chối quyền truy cập. Hãy thử lại khi sẵn sàng.'
      : 'Không thể mở micrô hoặc thẻ. Kiểm tra thiết bị và thử lại.')
  }
}
