# HopTrace

HopTrace helps Vietnamese-speaking teams find past decisions and replay the audio behind each answer.

## Session 1

- [Delivery schedule and decision gates](docs/sessions.md)
- [Vietnamese interview guide and recruitment tracker](docs/interviews.vi.md)
- [Recording notice, consent and sample checklist](docs/recording.vi.md)
- [Capture procedure and results](docs/capture.md)

Run `node experiments/capture/server.mjs` with Node 24 and open http://127.0.0.1:4173/ in desktop Chrome or Edge. The experiment needs no dependencies or provider keys. Use the synthetic tone tab for the first run.

Keep participant details, consent records, interview notes, audio and transcripts in private storage outside the repository. The experiment only sends page assets from the local server. Audio stays in browser memory until you download it or leave the page.
