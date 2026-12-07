---
title: "The Nurse Is Harder to Replace Than the Neurosurgeon"
subtitle: "Four things keep a human in a job. Most \"safe from AI\" lists only ask whether a model can do the tasks."
description: "Exposure indices rank jobs by what AI can do. Score 22 jobs on skill, physicality, human connection and regulation, and the nurse comes out on top."
date: 2026-12-07
tags: [ai, future-of-work, labor-economics, careergrowth]
substack_url: https://joaofogoncalves.substack.com/p/07-the-nurse-is-harder-to-replace-than-the-neurosurgeon
hero_image: media/hero.jpg
reading_time: 12
---

## The patient is out cold

A neurosurgeon trains for more than a decade to do work the patient never sees. In most operations the patient is out cold. They met the surgeon at a consultation and will see them again afterwards, but for the hours that make the job, nothing depends on whether the two of them get along.

The nurse on the same ward has the opposite job. The patient is awake, in pain and scared, often at three in the morning. The nurse changes the dressing, reads the monitor, notices the patient has gone quiet in a way the chart doesn't record, and stays for the two minutes that make the night bearable.

Ask which of those two jobs is safer from AI and the obvious answer is the surgeon. More training, higher pay.

My scorecard puts the nurse first, by a margin small enough to argue about. The more useful part is why the two are close at all, because years of training say very little about how hard a person is to replace.

## What the lists measure

Search "jobs safe from AI" and you get lists. Most of them trace back to a handful of exposure studies. Exposure is a measure of how much of a job's tasks overlap with what a model can do or help with. It is a statement about tasks, and the researchers say so.

Microsoft Research measured it with 200,000 Copilot conversations and gave each occupation an AI applicability score. The least exposed were dredge operators, roofers, orderlies and massage therapists. The most exposed work involved "providing information and assistance, writing, teaching, and advising." [The paper](https://arxiv.org/abs/2507.07935) calls the jump from a high score to job loss "a mistake, as downstream consequences of new technologies are very hard to predict". [Fortune's headline](https://fortune.com/2025/07/31/jobs-careers-unlikely-to-be-impacted-by-ai-microsoft/) for the same study promised "20 jobs and careers AI is unlikely to ever touch". The research is careful and the lists built on it are less so.

Anthropic measured it with Claude usage data. Its [March 2026 labor market report](https://www.anthropic.com/research/labor-market-impacts) found that models could in theory speed up 94% of the tasks in computer and math occupations. Observed coverage in real professional use was 33%. I wrote about that gap [the week the report came out](/posts/2026/03/06-yesterday-anthropic-published-a-labor-market-repo-2/).

One example in the report explains the gap better than the chart does. An earlier study had rated "authorize drug refills and provide prescription information to pharmacies" as fully exposed, meaning a model could at least double the speed of the task. Anthropic's note: "We have not observed Claude performing this task, although the assessment seems correct in that it could theoretically be sped up by an LLM."

The report doesn't say why for that task. It lists possible causes for gaps like it: model limitations, legal constraints, software requirements, human verification steps. My reading for this one is the legal constraint. A refill needs a licensed prescriber to authorise it, and no amount of model capability produces a licence.

Exposure answers one question: can a model do the tasks. It doesn't ask whether the customer wants a person or whether the law demands one. Those are separate things holding a human in a job, and taking the human out means getting past all of them. I count four.

## Four pillars

::: wide
![The four pillars: technical skill, physicality, human connection and regulation](media/four-pillars.webp)
:::

**Technical skill.** How much study, practice and plain difficulty the work demands of a person. Neurosurgeons, rocket engineers, theoretical physicists. This is the measure people reach for by instinct: the harder a job is to learn, the safer it feels. It measures the human's difficulty, which is a different thing from the machine's. A low score is no comment on the worth of the work. The nanny's 2 means the job can be learned without years of formal training.

**Physicality.** How much of the job happens through hands and a body, in places nobody tidied up first. A software developer scores zero. Gardeners, carpenters, builders and athletes sit near the top. Exposure studies already pick this one up, because a text model cannot lift anything, and it is why roofers lead Microsoft's least-exposed list. The benchmarks leave it out by design. The Remote Labor Index, where Fable 5.2 now [finishes 41% of real freelance projects](/posts/2026/11/10-fable-remote-labor-index/) as well as the paid professional, covers remote project work and excludes anything physical or with a client in the loop.

**Human connection.** How much of the value is the relationship itself. Psychologists, nurses, teachers, nannies, social workers. The test I use is whether the person on the receiving end would accept the same service from a machine at the same quality. For a tax return, yes. For whoever is watching your two-year-old, no.

The written version of this pillar is under pressure. A [2023 study in JAMA Internal Medicine](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2804309) took 195 patient questions from a public forum and had health professionals compare a physician's answer with a chatbot's. They preferred the chatbot in 78.6% of evaluations. They rated 45.1% of chatbot answers empathetic or very empathetic, against 4.6% of the physicians'. The result is narrow: professionals judging written replies, with no patient choosing a carer. It does show that a model can write a reply that reads as kind. What a forum can't test is presence: a person in the room who could have left and stayed. That is what this pillar scores.

**Regulation.** Whether the law insists on a human. Lawyers, notaries, accountants who sign the accounts, doctors who sign prescriptions, pilots. In [BLS data for 2025](https://www.bls.gov/cps/cpsaat49.htm), 21.6% of employed Americans held an occupational licence. Will Rinehart at AEI [calls the wider pattern "systemic human privilege"](https://ctse.aei.org/human-by-law-the-legal-prohibitions-that-will-limit-transformative-ai/) and counts seven US states that passed laws in 2026 requiring human involvement in certain insurance decisions. He asks: "Can an AI bear legal responsibility, hold a license, certify a decision, or represent someone before the state?" My examples are mostly American. The rules differ by country, and the scores would move with them.

The four are distinct, though they often travel together: a licence usually follows training, and care is usually physical. A job can still score ten on one and zero on the other three, and plenty do.

## The scorecard

I scored 22 jobs from 0 to 10 on each pillar. These are my judgment calls. There is no dataset behind them, and any single number is open to argument.

::: wide
![Stacked bar chart of 22 jobs scored on technical skill, physicality, human connection and regulation, with the nurse at 33 and the data entry clerk at 1](media/scorecard.webp)
:::

Each pillar is a separate thing that has to happen before the human leaves. The model has to be good enough, a machine has to do the physical part, the customer has to accept it, and the law has to allow it. The total is a rough count of how much has to happen.

The top three are the nurse at 33, the neurosurgeon at 31 and the family doctor at 30. That order is fragile. Raise the neurosurgeon's human connection from 3 to 5 and the top two tie. The bottom three are the data entry clerk at 1, the customer service rep at 6 and the software developer at 9, and no plausible rescoring moves them far.

The bottom of my scorecard is the top of Anthropic's. Its most exposed occupations by observed usage are computer programmers at 75% coverage, then customer service representatives, then data entry keyers at 67%. Two very different methods agree on where the floor is.

They disagree in the middle. Teaching sits among Microsoft's most exposed activities, and a model does explain fractions well. On my scorecard the primary teacher scores 26, because skill is only 5 of those points. The rest is a room of seven-year-olds who sit still for a person, and a state that requires a qualified adult in that room.

The electrician at 25 beats the lawyer at 23. The nanny scores 23 with a 2 for technical skill. The professional athlete scores 27, mostly because a human doing it is the product: nobody buys a ticket to watch a robot run the 100 metres. The theoretical physicist has a perfect 10 for skill and a total of 11.

## Shapes, not totals

The totals hide the more useful reading. Each job has a shape.

::: wide
![Four radar charts comparing the nurse, the neurosurgeon, the software developer and the notary across the four pillars](media/four-shapes.webp)
:::

The software developer is a single spike, with a 2 for the part of the job that is working out what people need. So is the notary, pointing the other way: the whole job is a signature the law requires, and it lasts as long as the law does. The neurosurgeon has three strong sides and a dent where human connection would be. The nurse is the only one of the 22 with no pillar below 7.

The surgeon's 3 is the score most worth challenging, so here is the reasoning. The relationship is real: a consultation, a consent conversation, a talk with the family afterwards. It is also short and separable from the work that takes the training. The dent matters because jobs get automated task by task, and a pillar only protects the tasks it covers.

The surgeon's work already comes apart cleanly. The consultation happens in one room, the operation in another, often weeks later. The operation is the part with the least relationship in it, and it happens in the most controlled room in the building: the patient is still and the plan was made in advance. That is the environment robots handle first. In July 2025 a Johns Hopkins team [reported a robot](https://engineering.jhu.edu/news/robot-performs-first-realistic-surgery-without-human-help) that completed the clipping-and-cutting phase of a gallbladder removal on eight sets of pig tissue, with no human help and a 100% success rate. It was tissue on a bench, with no bleeding and no breathing, a long way from a patient. None of this puts a surgeon out of work. It shows which pillars are holding the job: the hands and the licence.

The nurse's pillars sit on the same task. Changing a dressing on a frightened patient is skilled, physical, relational and licensed in a single act. There is no clean line where the relational part goes to a chatbot and the physical part to a machine.

## The two that hold longest

The scorecard gives each pillar the same ten points. They will not last the same length of time.

In my view human connection is the hardest of the four for AI to replace. A model can already write a reply that reads as kind. Being company in a room is a different problem. Masahiro Mori named part of it in 1970 as [the uncanny valley](https://spectrum.ieee.org/the-uncanny-valley). His hypothesis, in IEEE Spectrum's summary, was that "a person's response to a humanlike robot would abruptly shift from empathy to revulsion as it approached, but failed to attain, a lifelike appearance." Mori's own advice was to stop short of the valley: "I recommend that designers instead take the first peak as their goal," meaning a design that is plainly nonhuman.

That advice works for a machine that lifts, fetches or dispenses. It also gives up on what this pillar scores. Build the machine to look human and it unsettles people. Build it to look like a machine and it can run a nurse's errands, as a piece of equipment. Preferences do shift, and for text they already have. A person in the room is where I expect them to shift last.

Regulation comes second, because workers vote. A government that lets a whole occupation disappear loses those voters, so the incentive is to write the human into the law. Robotaxis are the live example, and they show both the instinct and its limits.

On 1 October 2026 the Minneapolis council voted 7 to 6 to require a person in the driver's seat of every commercial autonomous vehicle. The [Minnesota Reformer](https://minnesotareformer.com/2026/09/17/minneapolis-weighs-ban-on-driverless-robotaxis-to-protect-rideshare-drivers/) had described the proposal as a push "to protect the jobs of more than 10,000 rideshare drivers in the state." The mayor vetoed it as a "back door ban", and the [override failed](https://kstp.com/kstp-news/top-news/minneapolis-city-council-fails-to-override-mayors-robotaxi-veto/) 7 to 5, two votes short of the nine it needed. In Washington, D.C., the Teamsters [opposed a bill](https://teamster.org/2026/07/dc-teamsters-labor-coalition-demand-city-council-reject-anti-worker-waymo-bill/) to allow driverless robotaxis, saying it "comes at the expense of middle-class professional drivers and anyone else who wants safer streets in our city." Axios [counted seven states](https://www.axios.com/2026/07/15/robotaxi-rulebook-laws-regulations) where robotaxi bills failed in 2026.

So the protection is real and it is contested. A majority of a city council voted to keep the driver and still lost. My read is that these fights turn on how many people hold the job and how organised they are. Ten thousand drivers came within two votes. Nurses are a far larger group, and California shows what that buys: [one licensed nurse for every five patients](https://www.law.cornell.edu/regulations/california/Cal-Code-Regs-Tit-22-SS-70217) on a medical-surgical unit, at all times, written into state regulation. The notary has a perfect 10 on regulation and very few votes behind it, so that spike is weaker than it looks on the chart.

On these two pillars alone the nurse scores 17 and the neurosurgeon 13. Only the psychologist and the family doctor do better, at 18, and neither has the nurse's 9 for physicality.

## The uncomfortable part

Technical skill sits at the other end. It is the pillar AI is built to attack, and every model release goes at it directly. Physicality is in between: it holds until robots work outside controlled rooms.

Skill is also the pillar people paid the most to build. The physicist and the developer stand on it alone, and the developer's row is mine.

Anthropic's report found "no systematic increase in unemployment for highly exposed workers since late 2022." It did find suggestive evidence at the entrance: the rate at which 22-to-25-year-olds find jobs in the most exposed occupations is down about 14% on 2022, a result the authors call barely significant. If the pressure on one-pillar jobs is showing anywhere yet, it is at the door. I went through [who gets past that door](/articles/2026/04/2026-04-23-ai-will-create-more-jobs-just-not-for-everyone/) in an earlier piece.

The scorecard also leaves three things out.

The first is pay. The gardener outscores the physicist and the nanny outscores the accountant. In Anthropic's data, workers in the most exposed occupations earned about 47% more than the unexposed. Scoring high here and earning well are different things.

The second is whether the job stays the same. The nurse will chart with AI and the lawyer already drafts with it. The score is about whether a human stays in the job.

The third is how many humans. A pillar can keep a person in the job and still let one person do the work of five. A signature requirement keeps the signer and says nothing about how many documents each one signs. A staffing ratio is the rare rule that fixes the count, which is why California's number protects more nursing jobs than the licence does. Cheaper work can also raise demand, as it has for software so far. The scorecard is about the role. Headcount is a separate question, and for most jobs it is the one that matters to the person holding it.

## Back to the ward

The surgeon is harder to become and the nurse is harder to replace. Those were always two different measurements, and the first has been standing in for the second.

Three of the four pillars have nothing to do with how hard a job is to learn. They come from where the work happens, who it is for, and what the law requires. The same questions apply to any job: which of the four hold it, whether they sit on the same tasks, and whether anything fixes how many people the remaining work needs. For the nurse, the thing to watch is the staffing law, because a change there would show up long before any benchmark does.
