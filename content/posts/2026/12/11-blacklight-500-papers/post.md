---
date: 2026-12-11
post_type: original
authored: true
post_url: "https://www.linkedin.com/feed/update/urn:li:share:7537201154204766208/"
x_url: "https://x.com/joaofogoncalves/status/2131434223307231649"
substack_note_url: "https://substack.com/@joaofogoncalves/note/c-410131638"
tags: [science, open-data, research-integrity, ai]
source_urls:
  - https://blacklight.science/posts/papers-report-rng-data/
  - https://x.com/BlacklightSci/status/2131172367703605258
angle: "Blacklight found 500 published papers with random-generator sequences presented as measured data by scanning over a million papers, and the three-step method shows science can check itself at scale when publishers require open data deposits"
template: short-form
lane: science-medicine
type: how-they-did-it
visual: paper-figure
opener: number
link_placement: end-of-body
found_via: "digest (2026-12-11 Friday afternoon digest)"
post_hour: 17
---

500 published scientific papers have random-generator numbers sitting in their figures and tables as measured data, and a research integrity startup called Blacklight found them by scanning over a million papers. In one 2026 PLOS One paper on 15 athletes, the oxygen uptake numbers match NumPy's random generator started from 42 to 14 decimal places.

The check works in three steps:

1. Standard coding tools like NumPy and MATLAB do not produce truly random numbers, because starting from the same number always gives the same sequence.

2. Blacklight rebuilt the sequences those tools produce from common starting numbers and searched the deposited source data of over a million papers for matches.

3. It set aside legitimate uses, like described simulations or plotting jitter, and kept the 500 papers where those numbers appear as measured data with no such note.

Blacklight makes no claims about intent, since some cases could be leftover placeholders or undocumented simulations, and it wants to partner with journals to run these checks before publication. Nature Communications sits at the top of the list with 168 papers mainly because it actually publishes its source data in bulk, which is why every publisher should require open data deposits so science can check itself at this scale.

https://blacklight.science/posts/papers-report-rng-data/

![Blacklight's figure comparing the first 15 draws of NumPy's random generator started from seed 42 with the oxygen uptake values of 15 athletes in Fig. 1 of a 2026 PLOS One paper, which follow the same shape. Credit: Blacklight](media/athletes.webp)
