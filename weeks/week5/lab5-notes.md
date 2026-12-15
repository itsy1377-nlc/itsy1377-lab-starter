# Lab 5 notes: Design the agent

Copper Kettle Dental is a made-up company. All data in this lab is fake.
Fill in each part as the Lab 5 page asks. Short answers are fine.
You'll upload these notes as a .docx file, with `mini_agent.py` and `my_brain.json`.

Time used, in hours:

## Part A: Meet a working agent

1. My prediction: what the course's agent will do, step by step:
2. What it did (the decide lines it printed):
3. The alert it opened a ticket for, and whether that alert was in what it read:
4. Workflow or agent? Each of the 3 jobs, and why:

## Part B: Build the loop

My take first (how I'd build the loop, before I ask AI or read the hints):

What I changed from my first take, and why:

The goal lines from my last run of `check_goals.py`:

## Part C: Be the brain

Why my brain looks at the alerts with no severity first:

What I did about each alert it found, and why:

## Part D: When the brain gets it wrong

broken_tool.json: my prediction, the last 2 lines it printed, and the check that stopped it:

broken_args.json: my prediction, the last 2 lines it printed, and the check that stopped it:

broken_forever.json: my prediction, the last 2 lines it printed, and the check that stopped it:

If my loop kept going after an error, what would the broken_tool report say? Which kind of failure is that?

Why a step limit matters even more with a real model:

## Part E: Your loop and the course's agent

Where look, decide, act and check happen in `ckagent/loop.py` (line numbers):

2 things the course's agent does that mine doesn't, and why each matters:

What each loop does when a tool gives back an error, and why the course's agent does it that way:

When stopping on an error might be safer:

AI disclosure
Tools:
How and on what:
How I checked it:
