# HopTrace v1.0 delivery schedule

The proposal sets the pilot goals and decision gates. The specification defines the acceptance checks. This schedule allocates 240 solo hours through April 4, 2027, including 28 reserve hours and reduced capacity around Tết. Sessions 1–5 share the 20-hour E0 budget.

| Session | Timing | Hours | Completion evidence |
| --- | --- | ---: | --- |
| 1 | Before Jan 4 | 4 | Interview kit, consent checklist, recruitment status and local capture check |
| 2 | Week 1 | 5 | Ten interviews, incident count and one-hour reference transcript |
| 3 | Week 1 | 4 | Soniox mixed Vietnamese word error rate and name corrections |
| 4 | Week 1 | 3 | Three Meet captures, Vexa results and written Zoom authorization review |
| 5 | Week 1 | 4 | CPU benchmark under live load and Gate 0 decision |
| 6 | Week 2 | 18 | Python 3.12, FastAPI, React, Docker Compose, fake providers, accounts, workspaces and deployment |
| 7 | Weeks 2–4 | 30 | Recorder, live captions, pause, durable audio and reconnect recovery |
| 8 | Weeks 4–5 | 18 | File import, speaker editing, searchable transcript and synced player |
| 9 | Weeks 5, 7, 9 | 14 | Consent, retention, export and verified deletion |
| 10 | Weeks 6–7 | 20 | Twenty meetings, 120 questions, locked release set and two-team alpha |
| 11 | Weeks 7–9 | 34 | Scoped search, cited answers, refusal, decision changes and Gate 1 |
| 12 | Weeks 9–10 | 16 | Minutes, actions, approval and Word export |
| 13 | Weeks 10–11 | 18 | Google Meet bot, live segments and recording import |
| 14 | Weeks 11–12 | 18 | Quotas, isolation and recovery tests, five-team pilot support |
| 15 | Week 12 | 6 | Originally allocated to Zoom beta. Deferred after the Session 4 authorization review. |
| 16 | Weeks 11–13 | 28 | Reserve, fixes, release checks, Gate 2 and case study |

## Gate 0 · End of week 1

- Require five of ten interviewees to describe a recent search for a past decision. Revise the product promise before Q&A if fewer qualify.
- Measure word error rate on one consented hour of mixed Vietnamese audio. Require at most 20% and correctable names. Compare another hosted provider if Soniox misses.
- Verify both sides in three 30-minute Meet recordings. Fix capture first if any fail. Require live Vexa segments and a downloadable recording from each call. Postpone the bot and use tab capture if Vexa fails.
- The [Session 4 review](session4/zoom.vi.md) deferred Zoom beyond v1 because the hosted Vexa route lacks a verified user authorization flow.
- Benchmark BGE-M3 on 4 vCPUs and 8 GB RAM alongside live traffic. Require indexing an hour in two minutes, queries under 500 ms and memory below 2 GB. Test a smaller multilingual model if needed.

## Gate 1 · End of week 9

Require at least 85% Recall@8, 90% citation correctness, 80% answer correctness, 90% correct refusal, at most 15% wrong refusal and zero isolation failures. Report counts alongside percentages. Use reserve hours for Q&A fixes. Cut Zoom first, then Word styling, then postpone the Meet bot.

## Gate 2 · End of week 13

Require three of five teams to complete a meeting and ask a question in their fourth week, plus one paying team. Complete qualified legal review before charging. If adoption or payment misses, keep the project free and interview teams that stopped using it.
