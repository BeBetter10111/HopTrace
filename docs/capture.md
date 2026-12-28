# Session 1 capture check

Run `node experiments/capture/server.mjs` from the repository root with Node 24. Open http://127.0.0.1:4173/ in desktop Chrome or Edge. The local server serves the experiment files. The browser mixes the microphone and shared tab at half gain each, keeps the samples in memory and builds a WAV on stop.

## Manual check with a spoken cue

1. Use headphones to keep the tab sound out of the microphone. Open **thẻ phát âm thử** and play the 440 Hz tone.
2. Return to the recorder. Check the confirmation box and select **Bắt đầu ghi**. Choose the tone tab, enable tab audio and allow microphone access.
3. Check the red timer. Say “HopTrace, kiểm tra micrô” while the tone plays. Stop the tone, repeat the phrase and return to the recorder.
4. Select **Dừng ghi**. Check that the browser stops sharing and releases the microphone. Play the result and verify the tone and phrase are both audible, followed by the phrase alone.
5. Select **Tải WAV** to save the sample outside the repository. The WAV should be mono, 16 kHz, 16-bit PCM. Starting another take or closing the page releases the previous recording.
6. Repeat with tab audio disabled. Expect **Thiếu âm thanh của thẻ**, no active tracks and no recording. Retry with tab audio enabled.

## Automated results · December 25, 2026

Headless desktop browsers used a real shared tab playing the 440 Hz test tone and a simulated microphone playing an 880 Hz WAV. Both frequencies were measured in the exported WAV blob. Playback advanced after bringing the recorder tab to the foreground.

| Browser | Duration | WAV format | Both signals | Playback | Missing audio warning | Tracks released |
| --- | ---: | --- | --- | --- | --- | --- |
| Chrome 159.0.8154.113 | 3.560 s | 16 kHz mono PCM16 | Pass | Pass | Pass | Pass |
| Edge 159.0.4402.78 | 3.336 s | 16 kHz mono PCM16 | Pass | Pass | Pass | Pass |

Both browsers disabled Start until confirmation and produced matching WAV header and payload lengths. The checks used synthetic signals. Physical microphone speech and real Meet recordings are pending.

## Week 1 Meet checks

Use the [recording checklist](recording.vi.md) before each call. For each 30-minute call, check both sides at the beginning, middle and end. Record the browser, duration, audible sides, gaps, Vexa live segments and recording download status in a private copy of this table.

| Call | Browser | Duration | Both sides | Gaps | Vexa segments | Vexa download |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pending | — | — | — | — | — |
| 2 | Pending | — | — | — | — | — |
| 3 | Pending | — | — | — | — | — |

The capture check passes when all three calls contain both sides. The bot check requires live segments and a downloadable recording from each call.
