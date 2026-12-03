# LinkedIn: post-quantum-already-hybrid

Published about 16:50 Europe/Lisbon on 2026-12-03 with two screenshots attached, in this order: Cloudflare's Project Quantum Leap 2027 timeline and Matthew Prince's "no longer a drill" X post (stored at `media/image-1.png` and `media/image-2.png`). Source links at the end of the body (LinkedIn may rewrite them to lnkd.in short URLs on publish; the originals are kept here). No hashtags. The permalink uses the `urn:li:activity` form.

---

73% of human connections to Cloudflare already use a hybrid key agreement that pairs classical X25519 with ML-KEM, and today Matthew Prince said the company is pulling its finish line forward from 2029 to 2027, with the most critical systems targeted by the end of Q1.

My best guess about the briefing behind that shift is that someone is about to show P equals BQP, meaning a classical computer can efficiently do what we currently think only a quantum computer can. If that were true, RSA and elliptic-curve cryptography would fall to classical algorithms, because Shor already placed the problems they rest on in BQP. The lattice schemes in the NIST standards were designed to stay hard even against a quantum computer, so they could still hold, and a hybrid that already uses both is the safe bet.

The US government's joint statement from CISA, NSA and the Office of the National Cyber Director says, in consultation with the companies, that recent advances do not present an immediate and widespread threat to the cryptography in use. Prince added that the researchers have been responsible and that there is time before any potential techniques are released.

The NIST standards have been final since August 2024, and the remaining work is certificates, authentication and the long tail of systems that still only speak RSA or elliptic curves. For engineers who start that work now, the standards are in place and most of the traffic is already on the hybrid.

Sources:
https://x.com/eastdakota/status/2128381823898337691
https://x.com/eastdakota/status/2128489246545867062
https://www.anthropic.com/news/joint-statement-post-quantum-cryptography
https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities
https://blog.cloudflare.com/project-quantum-leap/
