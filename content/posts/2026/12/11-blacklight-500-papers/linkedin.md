# LinkedIn: blacklight-500-papers

Published 2026-12-11 at 17:06 Europe/Lisbon as https://www.linkedin.com/feed/update/urn:li:share:7537201154204766208/, with Blacklight's athlete comparison figure attached natively. Source link at the end of the body (LinkedIn rewrote it to an lnkd.in short URL on publish; the original is kept here). No hashtags. The permalink uses the `urn:li:share` form.

---

500 published scientific papers have random-generator numbers sitting in their figures and tables as measured data, and a research integrity startup called Blacklight found them by scanning over a million papers. In one 2026 PLOS One paper on 15 athletes, the oxygen uptake numbers match NumPy's random generator started from 42 to 14 decimal places.

The check works in three steps:
1. Standard coding tools like NumPy and MATLAB do not produce truly random numbers, because starting from the same number always gives the same sequence.
2. Blacklight rebuilt the sequences those tools produce from common starting numbers and searched the deposited source data of over a million papers for matches.
3. It set aside legitimate uses, like described simulations or plotting jitter, and kept the 500 papers where those numbers appear as measured data with no such note.

Blacklight makes no claims about intent, since some cases could be leftover placeholders or undocumented simulations, and it wants to partner with journals to run these checks before publication. Nature Communications sits at the top of the list with 168 papers mainly because it actually publishes its source data in bulk, which is why every publisher should require open data deposits so science can check itself at this scale.

https://blacklight.science/posts/papers-report-rng-data/

---

**Attach image:** content/posts/2026/12/11-blacklight-500-papers/media/athletes.webp

---

**After posting:** copy the LinkedIn permalink and paste it into `post.md` as `post_url:`.
