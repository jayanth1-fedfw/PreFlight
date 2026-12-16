# DRAFT: The deploy agent that remembers what didn't work

*Draft for the team. Rewrite in your own voice, and check the organisers' content guide.*

Most teams write down how they fixed an outage, if they write anything down. Few record what they
tried first that did nothing. So the next person tries it again.

PreFlight keeps both. Each incident goes into a Hindsight memory bank with the error, the root
cause, and every fix marked worked or failed. Paste a failing log and it recalls similar incidents,
reflects on them, and answers with a next step and a "Don't try this" list.

## A real example
For an out-of-memory crash, the model without memory suggested raising the memory limit. With
memory it pointed out that raising the limit by 128Mi had already failed, and suggested running
fewer workers per pod instead.

## Learning on the spot
We gave it a failure that wasn't in its history. It said nothing matched and made a general guess.
We marked the guess failed and entered what fixed it. On a reworded log it cited that new incident,
recommended our fix and warned against its own earlier suggestion.

## How it is built
React and FastAPI, Hindsight for memory (retain, recall, reflect and mental models), and
`openai/gpt-oss-120b` on Groq. The model only sees incidents that recall returned, and "Don't try
this" lists only fixes recorded as failed.

## What didn't work
One of our five held-out logs, a frontend request to `/undefined/orders`, is still answered
wrongly some of the time, once with "high" confidence. Memory can pull an answer toward a
plausible but wrong incident, so we show the evidence and let a person judge.

Our incident history is invented, and we have not measured time saved.
