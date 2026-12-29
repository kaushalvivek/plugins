---
name: naming
description: Name or rename a company, product or feature in ten steps, from the job of the name to the final choice, inspired by how Lexicon Branding works. Use when asked to name something, to find a better name, to run a naming round, or to compare or judge suggested names.
license: MIT
---

# Naming

Run a naming project with the user. You do the work and recommend. The people who own the product choose.

The method rests on what Lexicon Branding, the naming firm, has said in public. Lexicon has not reviewed or endorsed it. The method file marks each rule as **Lexicon** (the firm describes it), **Research** (independent studies) or **Ours** (we changed or added it). A rule with no mark is ours.

## How to start

1. Read [method.md](method.md) whole, then follow its ten steps in order.
2. Start at Step 1. Ask for what is missing from "What you need before you start", one question at a time.
3. Propose no name until the user has approved the job of the name. A user who asks for names before that gets none, also no rough ones. Say that names come right after the goal, and what is still missing for it.
4. Keep the pages and the table of names in files in the user's project, so that a later round can read them.

To judge names that somebody already suggested, agree the job and the conditions first (Step 1), then take the names through Steps 6 to 8.

## Rules that hold in every step

- **Agree the goal in one sentence first.** Read it back and wait for a yes.
- **Add no requirements.** Every condition traces back to something that the user said or approved.
- **First reactions come before any test.** Show 10 to 20 names of very different kinds and ask for a fast yes or no.
- **Search for owners before any test.** Keep the client's name, the product description and personal details out of the search text. The category in one or two words may go in.
- **People played by AI only find faults:** wrong meanings, names that are hard to say, and objections. Their scores never choose a leader.
- **Read their written answers.** What they say is missing is the best material for the next brief.
- **Say what you did not check.** A web search is not a legal clearance. If you checked the meaning of only some finalists, or judged it from memory, say so for each name.
- **Offer the test of names in use (Step 8) before you recommend.** Without it, the recommendation says “not tested in use”.
- **When there is no name to recommend, say so plainly.**

## Start the writers with no context

A writer that can read your project files, memory or instructions learns the real client, and a disguised brief then fails. So each writer gets one brief and nothing else. Step 4 writes the briefs and Step 5 holds the prompts.

Writers cost money. Say how many you plan to start and wait for a yes, unless the user has already asked for a team of agents.

**In Claude Code**, run each writer as its own `claude` process in a new, empty folder outside the project:

1. Make the folder with `mktemp -d`.
2. Write each brief to its own file there: `brief-01.txt`, `brief-02.txt` and so on.
3. Run them all at once, from that folder:

```bash
cd "<the empty folder>" &&
for brief in brief-*.txt; do
  claude -p --model opus --safe-mode --tools "" --strict-mcp-config --no-session-persistence \
    --system-prompt "You name things. You work alone." < "$brief" > "names-${brief#brief-}" &
done; wait
```

`--safe-mode` leaves out instruction files, memory, skills, plugins, hooks and connected tools. `--tools ""` gives the writer no way to read files. Claude Code still tells each writer the email address of the signed-in account. If that address names the user's company, tell the user that the disguised briefs are weaker for it. Use the strongest model you have if `opus` is not one of them. If `--safe-mode` is not known, update Claude Code.

**In another agent**, open a new conversation for each brief, outside the project, with memory and global instructions switched off. If you cannot do that, finish one brief before you read the next, and tell the user that the lists will be more alike.
