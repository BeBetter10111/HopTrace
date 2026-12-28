# HopTrace

HopTrace helps Vietnamese-speaking teams find past decisions and replay the audio behind each answer.

## Session 5

The [CPU benchmark](docs/session5/benchmark.vi.md) uses a private one-hour draft, local ONNX inference and in-memory Qdrant. It measures indexing, retrieval and memory under simulated live traffic.

## Session 4

Use the [Google Meet and Vexa check](docs/session4/meet.vi.md) for three 30-minute calls. The recorder now shows separate microphone and tab levels. The [Zoom authorization review](docs/session4/zoom.vi.md) records the decision to defer the Zoom beta.

## Session 3

The [speech evaluation guide](docs/session3/soniox.vi.md) covers the offline Whisper draft, word error rate and name corrections. The local checks run with Python 3.12 or later and require no API key. The Soniox test is paused because the project has no available balance.

## Session 2

Copy the [interview worksheet](docs/session2/interviews.vi.md) and [reference transcript template](docs/session2/reference.vi.md) to private storage outside the repository before entering any data. Use them with the Session 1 interview guide and consent checklist below.

The [interview findings](docs/session2/findings.vi.md) meet the Gate 0 demand criterion. Of 30 participants, 23 described looking up a past meeting decision within the previous 30 days. The transcript review and technical checks are pending.

## Session 1

- [Delivery schedule and decision gates](docs/sessions.md)
- [Vietnamese interview guide and recruitment tracker](docs/interviews.vi.md)
- [Recording notice, consent and sample checklist](docs/recording.vi.md)
- [Capture procedure and results](docs/capture.md)

Run `node experiments/capture/server.mjs` with Node 24 and open http://127.0.0.1:4173/ in desktop Chrome or Edge. The experiment needs no dependencies or provider keys. Use the synthetic tone tab for the first run.

Keep participant details, consent records, interview notes, audio and transcripts in private storage outside the repository. The experiment only sends page assets from the local server. Audio stays in browser memory until you download it or leave the page.
