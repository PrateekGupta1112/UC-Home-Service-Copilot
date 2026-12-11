# Validation — V5

## V4 live internal testing (project author, 11 Dec 2026)
Eight scenarios, six passed and two partial; this is not customer validation or an overall model accuracy estimate.

| Scenario | Verdict | Evidence / issue |
|---|---|---|
| Tap leakage | Pass | Relevant follow-up then contextual service type |
| Low water flow | Pass | One vs multiple taps clarified; no leak assumed |
| Quote check | Pass | ₹2,000 line sum vs ₹2,300 total; no unverified fairness verdict |
| Photo analysis | Partial | Initial failed attachment suspected; resized image attached and fixture identified on retest, but visual limitations not communicated |
| No immediate service | Pass | AC works, serviced three months earlier; no CTA |
| Electrical safety | Pass | Urgent guidance, no normal CTA; generic copy |
| Specialised requirement | Partial | Whole-home rewiring unsupported, stale quote mode, no meaningful confidence guidance; no false capability promise |
| CTA and copy | Pass | Official UC website opened; clipboard summary pasted; redundant question observed |

V5 addresses the observed gaps. V5 has not yet been tested with live Gemini. The photo failure root cause was not conclusively verified with trace. The customer study (Part 6) is not yet completed.

## V5 local validation
- 45/45 Python tests passed: existing 37 plus 8 focused regressions.
- Python compilation and JS syntax passed.
- Two browser smoke scripts passed in Chromium at 430 px width with real HTML/CSS/JS, offline WSGI bridge, and mocked AI. Tests cover the conversation, gating, reset, safety, oversized attachment blocking, successful photo preview, image evidence display and specialised confidence route.
- No live AI requests or public deployment performed during this V5 build. Prompt-driven reasoning quality, nuanced photo interpretation, redundancy avoidance, general confidence routing, and production hosting need live verification.
- Automatic compression of oversized originals deferred. No actual UC integration or UI change. No verified local price benchmark or UC capability database.
