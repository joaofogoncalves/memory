---
date: 2026-12-18
post_type: original
authored: true
post_url: "https://www.linkedin.com/feed/update/urn:li:activity:7539746849222602753/"
x_url: "https://x.com/joaofogoncalves/status/2133981965212622956"
substack_note_url: "https://substack.com/@joaofogoncalves/note/c-416224791"
tags: [open-source, software-engineering, ai-coding, code-review]
source_urls:
  - https://x.com/esrtweet/status/2133715280073244967
  - https://x.com/jmwind/status/2133007274528379291
angle: "Banning AI contributions from open-source projects is deeply misguided: judge the patch on its merits and hold every contribution to the same bar, as Debian's responsible use policy does, and Shopify's chart shows weekly merged PRs passing 70,000 while serious incidents per 10k PRs fell to 0.08"
template: short-form
lane: builder-tools
type: argument
visual: source-screenshots
opener: plain-claim
link_placement: end-of-body
found_via: "digest (2026-12-18 Friday afternoon digest rejected; replacement Friday fun/controversial search on X)"
post_hour: 17
media_descriptions:
  image-1.png: >-
    Dark-mode crop of the opening of Eric S. Raymond's X post, from his name and @esrtweet handle through his message to open-source projects refusing to allow use of AI, ending with "this policy is deeply stupid, you are wrong, and I'm ashamed to be associated with such stupidity."
  image-2.jpg: >-
    Chart shared by Jean-Michel Lemieux from Shopify data, showing merged PRs per week (orange, right axis) climbing from around 10 to 15 thousand in 2025 to over 70 thousand in November 2026, while bad and worst incidents per 10,000 merged PRs (blue, 4-week rolling) fall from above 3 to 0.05 to 0.08 in November 2026.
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

## Media

![Dark-mode crop of the opening of Eric S. Raymond's X post calling blanket AI bans in open source deeply stupid](media/image-1.png)

![Shopify chart of merged PRs per week rising past 70,000 while bad and worst incidents per 10,000 PRs fall to 0.08](media/image-2.jpg)
