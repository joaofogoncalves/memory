---
date: 2026-12-03
post_type: original
authored: true
post_url: "https://www.linkedin.com/feed/update/urn:li:activity:7534297269752496128/"
x_url: "https://x.com/joaofogoncalves/status/2128534801254637623"
substack_note_url: "https://substack.com/profile/113523350-joaofogoncalves/note/c-403256728"
tags: [p-equals-bqp, post-quantum, cryptography]
source_urls:
  - https://x.com/eastdakota/status/2128381823898337691
  - https://x.com/eastdakota/status/2128489246545867062
  - https://www.anthropic.com/news/joint-statement-post-quantum-cryptography
  - https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities
  - https://blog.cloudflare.com/project-quantum-leap/
angle: "73% of Cloudflare human traffic is already on hybrid post-quantum encryption, the finish line is now 2027, and my best guess about the briefing is that P equals BQP is coming"
template: short-form
lane: science-medicine
type: counter-take
visual: source-screenshots
opener: number
link_placement: end-of-body
found_via: "8:30 watchlist scan, post-quantum wave, Prince/joint statement"
post_hour: 16
---

73% of human connections to Cloudflare already use a hybrid key agreement that pairs classical X25519 with ML-KEM, and today Matthew Prince said the company is pulling its finish line forward from 2029 to 2027, with the most critical systems targeted by the end of Q1.

My best guess about the briefing behind that shift is that someone is about to show P equals BQP, meaning a classical computer can efficiently do what we currently think only a quantum computer can. If that were true, RSA and elliptic-curve cryptography would fall to classical algorithms, because Shor already placed the problems they rest on in BQP. The lattice schemes in the NIST standards were designed to stay hard even against a quantum computer, so they could still hold, and a hybrid that already uses both is the safe bet.

The US government's joint statement from CISA, NSA and the Office of the National Cyber Director says, in consultation with the companies, that recent advances do not present an immediate and widespread threat to the cryptography in use. Prince added that the researchers have been responsible and that there is time before any potential techniques are released.

The NIST standards have been final since August 2024, and the remaining work is certificates, authentication and the long tail of systems that still only speak RSA or elliptic curves. For engineers who start that work now, the standards are in place and most of the traffic is already on the hybrid.

Sources:
[Matthew Prince, "this is no longer a drill"](https://x.com/eastdakota/status/2128381823898337691)
[Matthew Prince on pulling Cloudflare's post-quantum deadline to 2027](https://x.com/eastdakota/status/2128489246545867062)
[Joint statement on transition to post-quantum cryptography](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography)
[CISA, NSA and ONCD, "Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities"](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities)
[Cloudflare, "Project Quantum Leap: Cloudflare will be fully post-quantum in 2027"](https://blog.cloudflare.com/project-quantum-leap/)

![Screenshot of Cloudflare's Project Quantum Leap timeline, pulling the full post-quantum finish line from 2029 to 2027. Credit: Cloudflare](media/image-1.png)

![Screenshot of Matthew Prince's X post: the researchers have been responsible and there is time before any potential techniques are released, but this is no longer a drill. Credit: Matthew Prince](media/image-2.png)
