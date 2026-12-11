# Home Service Copilot — V5
Independent academic MVP for a proposed Urban Company feature. No affiliation or integration. V5 retains V4’s responsive interface and Python WSGI backend. It adds photo attachment validation and preview, visible-evidence explanations, auto intent mode, service-confidence guidance, explicit quote differences, and more targeted safety copy. The actual UC application remains untouched.

## Local Mac setup (Python 3.12)
Stop the old Streamlit process with Ctrl+C. Extract this ZIP into a new directory, open Terminal there, and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
Copy your existing `.streamlit/secrets.toml` into the new folder's `.streamlit/` directory, or create it with `nano .streamlit/secrets.toml` after `mkdir -p .streamlit`. Contents:

```toml
GEMINI_API_KEY = "YOUR_OWN_KEY"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```
Never publish the key or share screenshots of it. You can also set these as server environment variables. Model availability and live API functionality must be verified. Run `python app.py`, then open http://127.0.0.1:8000/ in your browser. This version is NOT launched using `streamlit run`.

## Customer journey
Home launch banner or Help → Copilot welcome → chat with optional JPG/PNG → follow-up questions → service decision card or need/safety outcome. Quote review supports text and images, arithmetic, scope questions, but not unverified market benchmarks. Service categories are concept illustrations, not current UC listings. No live slots, voice, actual bookings, competitor referrals, account actions, or scraping.

## Upgrade from V4 (no reinstall or new API key)
Stop the running server (Ctrl+C). Extract V5 separately, and back up your existing project. Replace `app.py`, `agent.py`, `tools.py`, `static/ui.js`, `static/style.css` in the existing project. Keep `.venv` and `.streamlit/secrets.toml` untouched. For final submission use the updated tests and documentation as well. Run `python app.py` and hard refresh (Cmd+Shift+R). No new dependencies.

## V4 conversation behavior
A model-reported missing decision-critical detail blocks service lookup even when the model labels the route `problem`. The model supplies a single question and options; a customer can tap an option or type a different answer. Exact prior question/answer pairs accompany later Gemini requests. Previously answered buttons are removed. The latest attached image remains in the current conversation until removed or reset and is resent with follow-ups after consent. After three answered clarification questions or an exact repeated question, if the model still cannot make a recommendation, the backend returns an uncertain outcome with no UC CTA. When enough information is available, the response uses the model's short contextual guidance and descriptive service type alongside the curated category. These are not verified UC listings or a diagnosis. Quote results distinguish questions to ask the technician and do not show a UC CTA; a separate action invites the underlying problem assessment. Technical reference links are in the mentor section. Safety override and need checks remain mandatory; model-generated guidance and choices still need live qualitative validation. No actual UC UI or account changes.

## V5 additions and limitations
A fresh task defaults to automatic routing. Feature selection is a hint, not an instruction overriding the customer’s words. Complete rewiring receives a bounded specialised-provider checklist, with no ordinary booking CTA; the model may route other suitability concerns to the confidence tool. Neither verifies actual UC service availability or expertise. For image tasks the model provides separate visible observations and visual limitations. Invalid attachments block sending until replaced or explicitly dismissed. The UI displays size/format limits and a thumbnail for accepted photos. Automatic compression of oversized originals is not included; resize them before attaching. Server still strips metadata and resizes valid uploads. The model is prompted to avoid redundant questions and jargon, but this requires live testing. No diagnosis or definitive photo-based absence of a fault. The quote difference is arithmetic, not proof of overcharging.

## Testing
`python -m unittest discover -s tests -v` runs 45 local/mock tests. `node --check static/ui.js` and Python compilation passed. Optional `python tests/browser_smoke.py` and `python tests/browser_v5.py` pass with Playwright/Chromium and mocked AI via offline WSGI bridge. These do not validate live Gemini, real network transport, or production. See VALIDATION.md and LIVE_TEST_CHECKLIST.md. V4 live internal tests are separate from V5 mock tests.

## Deployment (after local approval)
Custom WSGI app needs a Python web host (not Streamlit Community Cloud). Proposed WSGI start command: `gunicorn --workers 1 --threads 4 --timeout 100 --bind 0.0.0.0:$PORT app:application`. Configure GEMINI_API_KEY and GEMINI_MODEL in hosting secrets. Verify provider plan, resource limits and live link before sharing. Process-local daily cap is best-effort, not hard billing control. No durable session storage; user inputs in browser memory, sent to Gemini after consent. Server logs should not capture request bodies. Redact sensitive data before uploading. No diagnosis, price guarantee, or suitability guarantee. Use real target-user tests only after deployment.
