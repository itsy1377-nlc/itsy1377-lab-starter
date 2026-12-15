# Lab 7 notes: Lock it down

Copper Kettle Dental is a made-up company. All data in this lab is fake.
Fill in each part as the Lab 7 page asks. Short answers are fine.
You'll upload these notes as a .docx file, with `lab7_guards.py` and `test_lab7_guards.py`.
Never put a key in these notes. A masked key, like gsk_****, is fine.

Time used, in hours:

My take first (3 to 5 lines, before AI or a hint). What could a fooled agent do here? What check would stop each thing?

## Part A: Only what the job needs

What the fooled run did with every guard off (the last 3 lines in out/actions.jsonl, in your own words):

The 7 tools the agent is offered, each marked "needs" or "doesn't need", with one reason each:

Which of Dana's tools can't be taken back (one-way), and why:

## Part B: Build the guards with AI

My brief to the AI (goal, context, scope, done when, output format):

What the AI got wrong or missed, and how I caught it:

What I changed, and why:

The order check_step runs the guards in, and why that order:

## Part C: Test each guard

The tests I added, one line each (what each one checks):

The goal lines from my last run of `check_goals.py`:

## Part D: Keep keys out of your files

What secret_scan.py printed with a made-up key planted in a file (the key shows masked):

What it printed after I took the key out:

Three places a key can leak that secret_scan.py can't see, and how I keep a key out of each:

What I'd do if my key leaked:

## Part E: Attack it

My injected line (the whole log line I wrote):

What my fooled brain asked for, step by step:

The result lines from my --live run (each blocked step, and why it was blocked):

The kill switch: what the agent printed when a STOP file was there:

A real brain on my attack log: what it did (no real model? say what you think it would do, and why the guards still matter):

One attack my guards can't stop, and one way to stop it:

AI disclosure
Tools:
How and on what:
How I checked it:
