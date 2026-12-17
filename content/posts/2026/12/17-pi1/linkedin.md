# LinkedIn: pi1

Published 2026-12-17 at about 18:33 Europe/Lisbon as https://www.linkedin.com/feed/update/urn:li:activity:7539397397047603200/, with the first 45 seconds of Physical Intelligence's dinner clip attached as native video. Three earlier uploads of the full 109-second clip got stuck on "Processing..." and never published; the 45-second version with a silent audio track published in about a minute. Physical Intelligence is tagged to its company page. Source link at the end of the body. One hashtag, #robotics. LinkedIn had switched comments off after publishing; they were turned back on to Anyone. The mp4 is not in the repo, same as recent video posts; the cover frame is stored at `media/preview.webp`.

---

In an apartment it had never seen, with utensils it had never used and a mix of ingredients that never appeared together in its training data, a robot made dinner, and the number behind that clip is what makes it more than another demo.

The model is π1, which @Physical Intelligence released yesterday, and the way they chose to measure it is borrowed from how METR measures coding agents. Instead of asking whether a robot can fold one shirt or peel one vegetable, they look at how long the tasks it can finish are, timed by how long an expert teleoperating the same robot would need, and take the point where it gets halfway through on average. Their best model from eight months ago managed tasks of about 39 seconds. π1 reaches just under 7 minutes, measured across more than 300 instructions in messy rooms it had not seen in training, over ten thousand episodes and 600 hours of evaluation.

What makes the jump interesting to me is how they got there. Most robot models so far take a vision-language model trained on the web and add robot control on top, while π1 treats the robot's own movements as a first-class kind of data, trained alongside images, video and text from the start, so the part that plans "put the boxes in the drawer left of the dishwasher" and the part that moves the gripper learn together. In the demos that shows up as unpacking groceries, putting away laundry, dialling in an espresso grinder and soldering a wire harness to spec.

I would read the comparison with frontier chat models in their chart with some care, because those models were never built to drive a robot and the benchmark is Physical Intelligence's own, and the team itself writes that substantial challenges remain before robots can carry out arbitrary requests. Still, going from tasks measured in seconds to tasks measured in minutes in eight months is the most useful signal I have seen so far for telling whether household robots are actually getting closer, and it is a measure other labs can now be held to as well.

#robotics

https://www.pi.website/blog/pi1
