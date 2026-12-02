---
date: 2026-12-02
post_type: original
authored: true
post_url: "https://www.linkedin.com/feed/update/urn:li:activity:7533924955315556353/"
x_url: "https://x.com/joaofogoncalves/status/2128157404265107787"
substack_note_url: "https://substack.com/profile/113523350-joaofogoncalves/note/c-402319334"
tags: [ai, software-engineering]
source_urls:
  - https://x.com/MParakhin/status/2128138267858178524
  - https://x.com/gfodor/status/2126685502455886282
  - https://x.com/richgel999/status/2127416784386945426
  - https://geohot.github.io/blog/jekyll/update/2026/11/30/ai-is-smarter-than-me.html
angle: "Four engineers said a model now beats them at their own speciality, and the useful half is that they still understand the work; in deployments, that reading, judging and owning is what decides what ships"
template: short-form
lane: builder-tools
type: counter-take
visual: source-screenshots
opener: plain-claim
link_placement: end-of-body
found_via: "afternoon digest 2 Dec (Mikhail Parakhin's post https://x.com/MParakhin/status/2128138267858178524)"
post_hour: 16
---

Four engineers I respect said in the last few days that a model now beats them at their own speciality: Mikhail Parakhin on performance optimisation, Greg Fodor on raw engineering skill, Richard Geldreich on GPU texture compression, and George Hotz on writing GPU kernels.

The line I keep coming back to is from Parakhin, who wrote that he can't possibly compete with models on perf optimisations anymore, but that he can still understand the details of what they've done, and that every morning he rushes in to see what was done overnight and learn something new.

That second half is where most of the work sits in the deployments I'm part of. Producing the change has become fast and cheap, and the slow part now is a person who reads it, decides whether it is safe for this system and these users, explains it to the people who depend on it, and owns it when it breaks. Geldreich started the model from his own encoders and Hotz chose the tests it had to pass, so even in their own posts the people saying they were surpassed are still doing that part.

I think this is good news for engineers, because the skill that matters more now is one you can practise every morning by reading what the models did overnight and asking whether you would put your name on it.

Sources:
[Mikhail Parakhin on performance optimisation](https://x.com/MParakhin/status/2128138267858178524)
[Greg Fodor on raw engineering skill](https://x.com/gfodor/status/2126685502455886282)
[Richard Geldreich on GPU texture compression](https://x.com/richgel999/status/2127416784386945426)
[George Hotz, "AI is Now Smarter than Me"](https://geohot.github.io/blog/jekyll/update/2026/11/30/ai-is-smarter-than-me.html)

![Screenshot of Mikhail Parakhin's X post: he cannot compete with models on performance optimisation, but still understands the work and learns from it every morning. Credit: Mikhail Parakhin](media/image-1.png)

![Screenshot of Greg Fodor's X post: he cannot compete with Neon at all on raw engineering skill. Credit: Greg Fodor](media/image-2.png)

![Screenshot of Richard Geldreich's X post, with a quality and performance chart: Neon reproduced and beat ARM's ASTC encoder in a couple of days, starting from his encoders. Credit: Richard Geldreich](media/image-3.png)

![Screenshot of George Hotz's 30 Nov 2026 blog post "AI is Now Smarter than Me", in which he writes that Astra 6.2 exceeds him on small programming tasks and Gemini Neon can outperform him at writing GPU kernels. Credit: George Hotz](media/image-4.png)
