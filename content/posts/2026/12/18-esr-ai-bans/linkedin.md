# LinkedIn: esr-ai-bans

Published 2026-12-18 at about 17:45 Europe/Lisbon as https://www.linkedin.com/feed/update/urn:li:activity:7539746849222602753/, with two images attached in this order: the cropped dark-mode screenshot of Eric S. Raymond's post (media/image-1.png) and Jean-Michel Lemieux's Shopify chart (media/image-2.jpg). Shopify (linkedin.com/company/shopify), Jean-Michel Lemieux (linkedin.com/in/jmlemieux-613) and Debian (linkedin.com/company/debian) are tagged; Eric S. Raymond is plain text. Source links at the end of the body under Sources: (LinkedIn shows them as lnkd.in short URLs; the originals are kept here). One hashtag, #opensource. LinkedIn had switched comments off after publishing; they were turned back on to Anyone and confirmed after a reload.

---

Banning AI contributions from an open-source project is deeply misguided, and I agree 100% with Eric S. Raymond, the father of open source, who wrote that projects dogmatically refusing to let developers use AI "in any way" are getting it wrong.

Yes, low-effort slop patches waste reviewer time, and maintainers are right to protect their attention. The answer to that is light filtering, not a blanket ban that turns away good work and handcuffs your own contributors.

Look at what is actually happening in production when teams lean into AI coding instead of fighting it. Jean-Michel Lemieux just shared a chart from Shopify showing weekly merged pull requests climbing from around 10,000 to 15,000 in late 2025 to over 70,000 in November 2026, while serious incidents per 10,000 PRs dropped from above 3 to 0.08.

Refusing AI also throws away help on the exact side of the process that is already stretched, because maintainers can use it to understand unfamiliar code, write adversarial tests and catch bugs during review.

Debian got the rule right in its responsible use policy by holding every contribution to the same bar for quality, correctness, maintainability and legal compliance, regardless of the tools used to produce it.

A bloated, poorly explained patch belongs in the bin whether a human or a model wrote it, and a clean, well-explained patch deserves a fair review even when AI helped build it.

Projects that police how code was written instead of judging the code itself will burn reviewer time on process while the best work goes elsewhere.

#opensource

Sources:
- Eric S. Raymond: https://x.com/esrtweet/status/2133715280073244967
- Jean-Michel Lemieux (Shopify chart): https://x.com/jmwind/status/2133007274528379291
