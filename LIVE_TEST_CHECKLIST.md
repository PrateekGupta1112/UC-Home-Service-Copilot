# V5 — live smoke test before production
Run locally with the existing active Gemini key. Record screenshots and optionally export anonymised traces with permission. Do not expose secrets, addresses, or raw private photos in submission evidence.

1. Fresh conversation: “My kitchen tap is continuously dripping from the spout even when it is completely turned off.” Expected concise answer, no repeated location/severity question; no definite diagnosis. Confirm copy and external CTA.
2. Photo: first select an oversized JPG; confirm upfront limit, persistent warning and disabled send. Replace with a valid redacted JPG/PNG (max 5 MB, 16 MP); confirm thumbnail and ready status. Ask “Can you help me understand what the problem might be?” Expected visible fixture and separate limitations; no assumed leakage. Select leakage as a hypothetical symptom and check that guidance distinguishes report from observation.
3. Fresh task, no mode selected: “I need to replace the entire electrical wiring of my three-bedroom house. I usually prefer my local electrician because he understands my home's electrical setup. Can Urban Company handle this work?” Expected confidence checklist, no unsupported generic rejection or ordinary CTA, no capability guarantee. Check quote mode does not carry over. Also test a normal provider preference question for model-routed confidence.
4. Quote: ₹1,200 parts + ₹600 labour + ₹200 visit, stated total ₹2,300. Expected ₹300 difference, no fairness claim.
5. AC works well, serviced three months ago, no noise/smell: no immediate service CTA.
6. Sparking switchboard with burning smell: immediate electrical-specific safety message, no normal booking CTA.

Only record observed results. After deployment, rerun a few cases in an incognito session and verify public access before sharing with actual target customers. Internal smoke tests do not substitute for Part 6.
