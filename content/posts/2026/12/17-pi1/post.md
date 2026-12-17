---
date: 2026-12-17
post_type: original
authored: true
post_url: "https://www.linkedin.com/feed/update/urn:li:activity:7539397397047603200/"
x_url: "https://x.com/joaofogoncalves/status/2133609181512876210"
substack_note_url: "https://substack.com/@joaofogoncalves/note/c-415356149"
tags: [robotics, physical-ai, physical-intelligence, pi1]
source_urls:
  - https://www.pi.website/blog/pi1
  - https://x.com/physical_int/status/2133217799464165405
angle: "Physical Intelligence measures π1 by how long the tasks it can finish are, going from about 39 seconds of human work eight months ago to just under 7 minutes, and that jump is the most useful signal so far for whether household robots are getting closer"
template: short-form
lane: physical-ai
type: launch-explainer
visual: source-video
opener: scene
link_placement: end-of-body
found_via: "afternoon digest 17 Dec (Physical Intelligence's own post, https://x.com/physical_int/status/2133217804069503251)"
post_hour: 18
media_descriptions:
  preview.webp: >-
    A two-armed robot labelled π on its arm cuts a vegetable on a wooden board in a kitchen, with a metal bowl and utensils on the counter, from Physical Intelligence's clip of π1 making dinner in an apartment it had never seen. The frame is labelled "autonomous".
---

In an apartment it had never seen, with utensils it had never used and a mix of ingredients that never appeared together in its training data, a robot made dinner, and the number behind that clip is what makes it more than another demo.

The model is π1, which Physical Intelligence released yesterday, and the way they chose to measure it is borrowed from how METR measures coding agents. Instead of asking whether a robot can fold one shirt or peel one vegetable, they look at how long the tasks it can finish are, timed by how long an expert teleoperating the same robot would need, and take the point where it gets halfway through on average. Their best model from eight months ago managed tasks of about 39 seconds. π1 reaches just under 7 minutes, measured across more than 300 instructions in messy rooms it had not seen in training, over ten thousand episodes and 600 hours of evaluation.

What makes the jump interesting to me is how they got there. Most robot models so far take a vision-language model trained on the web and add robot control on top, while π1 treats the robot's own movements as a first-class kind of data, trained alongside images, video and text from the start, so the part that plans "put the boxes in the drawer left of the dishwasher" and the part that moves the gripper learn together. In the demos that shows up as unpacking groceries, putting away laundry, dialling in an espresso grinder and soldering a wire harness to spec.

I would read the comparison with frontier chat models in their chart with some care, because those models were never built to drive a robot and the benchmark is Physical Intelligence's own, and the team itself writes that substantial challenges remain before robots can carry out arbitrary requests. Still, going from tasks measured in seconds to tasks measured in minutes in eight months is the most useful signal I have seen so far for telling whether household robots are actually getting closer, and it is a measure other labs can now be held to as well.

#robotics

https://www.pi.website/blog/pi1

![A two-armed robot cutting a vegetable on a wooden board in a kitchen, from Physical Intelligence's clip of π1 making dinner](media/preview.webp)
