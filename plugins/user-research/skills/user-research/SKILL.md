---
name: user-research
description: Turn customer interviews into findings with evidence, check the conclusions in a team's debrief against what the customer said, and write discovery questions. Use for interview synthesis, a research report, discovery questions or an interview guide.
license: MIT
---

# User Research

Three jobs. Pick the one the user asks for:

- **Before a call:** write hypotheses, then questions ([Hypotheses](#hypotheses), [Discovery questions](#discovery-questions)).
- **After a call:** turn the transcript into nuggets, and check the debrief against it ([Interview synthesis](#interview-synthesis)).
- **Across several calls:** write the report ([Reports and studies](#reports-and-studies)).

## Hypotheses

Write them before the research, in this table. Each hypothesis reads "We believe [X] because [Y]" and can be proved wrong. Test first the ones with high criticality and high uncertainty.

| ID | Hypothesis | Validation Criteria | Invalidation Signal | Priority |
|----|-----------|---------------------|---------------------|----------|

If the user has interviews and no hypotheses, say so and leave out the hypothesis tables. Hypotheses written after reading the transcript prove nothing.

---

## Interview synthesis

Use this after each interview, before memory fades.

**Attribute speakers yourself** from the raw transcript: participant names, their roles and the flow of the conversation. Do not rely on a meeting tool's summary or speaker labels, above all when several people share one microphone. Mark a speaker as unclear when you cannot tell.

**Check every number.** A number in your own sentences must stand in the transcript too.

### Interview and debrief

When you have both an **interview transcript** and a **debrief transcript** (the team talking afterwards), the order matters. The debrief holds the team's interpretations. Read it early and you will confirm what the team already thinks.

1. **Read the interview transcript only.** Write Key Takeaways, Nuggets, Hypothesis Status and Design Implications from what the customer said, and save them to a file. Do not open the debrief until that file is written. If the debrief is already in the conversation, give this step to a subagent that gets only the interview.
2. **Then read the debrief.** Summarise it under "Internal Debrief": the team's hypotheses, concerns and interpretations.
3. **Then compare.** Under "Fresh vs. Debrief Analysis", list:
   - **Additions:** what the fresh analysis found that the team did not discuss
   - **Contradictions:** where the fresh analysis disagrees with the team
   - **Cautions:** team beliefs that the transcript does not support well

### Nuggets

A nugget is one tagged observation with its evidence. The idea comes from Tomer Sharon's work on atomic research. Sharon's nugget has the first three parts below. The fourth, the design implication, is ours, and so is the link to a hypothesis.

| Part | What it is | Example |
|------|------------|---------|
| **Observation** | What and why, both | "They copy the shopping list onto paper because the phone screen keeps going dark in the shop" |
| **Evidence** | Exact quote, timestamp or artifact | "I write it on the back of an envelope, so I don't have to unlock my phone in every aisle" (12:34) |
| **Tags** | Searchable labels | `shopping`, `list`, `workaround`, `H2-validation` |
| **Design Implication** | So what might we build? | "Keep the screen on while a list is open" |

A good nugget says both what and why, holds one insight, quotes the customer word for word, and names the hypothesis it bears on.

Bad nuggets:
- "User doesn't like the feature" (no why)
- "User's screen goes dark in the shop and they also forget their bags" (two insights)
- "User expressed frustration" (no evidence)

### Output format

```markdown
## Interview Synthesis: [Company] / [Participant]

**Date:** YYYY-MM-DD
**Role:** [Participant's role]
**Hypotheses Tested:** H1, H2, H3

---

## Key Takeaways
[Fresh analysis from the interview transcript only, numbered]

---

### Nuggets

#### Nugget 1
- **Observation:** [What + Why]
- **Evidence:** "[Exact quote]" (timestamp)
- **Tags:** `tag1`, `tag2`, `H1-validation`
- **Design Implication:** [So what?]

---

### Hypothesis Status Update

| Hypothesis | Signal | Evidence Strength |
|------------|--------|-------------------|
| H1 | Validated / Invalidated / Neutral | Strong / Moderate / Weak / Absent |

### Surprises (outside the hypotheses)
- [Unexpected findings worth keeping]

---

## Design Implications
[What to build, from the fresh analysis, ranked P0 to P3]

---

## Internal Debrief (if there is a debrief)
[The team's discussion: key themes, what they called validated, concerns, new ideas]

---

## Fresh vs. Debrief Analysis (if there is a debrief)

| Category | Finding |
|----------|---------|
| **Additions** | [In the fresh analysis, not in the debrief] |
| **Contradictions** | [Where the two differ] |
| **Cautions** | [Team beliefs the transcript does not support well] |

[A short account of the most important differences]

---

## Interviewer Bias Check (if there is a debrief)

### [Claim from the debrief]

- **Stated confidence:** [How definitely it was said: "validates", "confirms", "clearly"]
- **Transcript evidence:** "[What the customer said]" ([prompted or not, tone, hedging])
- **Gap:** [Why the confidence is larger than the evidence]
- **Bias type:** [From the table below]
- **To validate:** [What would count as real proof]

---

## Transcript
[The full interview transcript, or where it is]
```

### Where the team is surer than the customer was

Run this when there is a debrief.

**1. Find the confident claims in the debrief:**
- "This validates our hypothesis"
- "Clearly they need"
- "We now know that"
- "This proves"
- A firm recommendation ("We should build X based on this")
- A moment where everyone agrees

**2. Find the evidence for each claim in the transcript:**
- What did the customer say, word for word?
- Did they raise it, or were they asked?
- What was the question before it?
- Did they hedge ("maybe", "I guess", "could be", "not sure")?
- Did they say something against it elsewhere?

**3. Grade the evidence:**

| Strength | Signs |
|----------|-------|
| **Strong** | Raised by the customer, definite words, repeated, nothing against it |
| **Moderate** | Asked for, but answered with energy and clearly, consistent |
| **Weak** | Leading question, hedged words, said once, or contradicted |
| **Absent** | The team's inference; the customer never said it |

**4. Name the bias:**

| Bias | Pattern |
|------|---------|
| **Confirmation bias** | The team believed it before, and reads an unclear answer as proof |
| **Over-interpretation** | The customer said X, the team concludes X, Y and Z |
| **Selective attention** | The strong quote is cited, the contrary ones are dropped |
| **Leading question** | The question held the answer, and the customer agreed |
| **Projection** | The team thinks customers need X and says the customer did, though they did not mention it |
| **Consensus amplification** | Talking it over made a weak signal feel certain |
| **Enthusiasm inflation** | Polite agreement read as strong support |

**5. Report only gaps that matter:** high confidence on weak or absent evidence, where the conclusion steers what gets built and could lead to building the wrong thing.

---

## Reports and studies

For a report across interviews that tests a decision, write it as a study:

- State why it was done, then test each hypothesis, and give each result at the start (supported or not).
- A team member's opinion is not evidence.
- Say "N of M customers" for each finding, and state the limits of the sample.
- Keep each finding in one place. Put method, sources and detail tables in appendices.

When the report is about customers' jobs or workflows:

- Name each job by the person who does it ("night-shift nurses hand their patients over to the day shift"), never by a feature.
- Follow each job to its end: the leaking tap was reported, the plumber was booked, the leak was fixed, and the tenant confirmed it. Mark a stage you have no evidence for as unknown.
- Say which number each job moves, who owns that number, and whether the customer said so or you inferred it.

## Design implications

For each one give the insight, the evidence (N of M customers and a quote), the user need, the current gap, what to build, the priority and what could prove it wrong.

| Priority | Criteria |
|----------|----------|
| **P0** | Without this, we repeat the failures that exist today |
| **P1** | Improves the experience a lot; several customers cited it |
| **P2** | Nice to have; some demand; can wait |
| **P3** | Edge case or one customer |

---

## Discovery questions

Use this before a discovery call to turn hypotheses into questions. Each rule prevents, when you ask, a bias that you could only catch afterwards.

| Rule | Why | How |
|------|-----|-----|
| **Start from a recent real case** | General questions get wishful answers | Ask "Walk us through the last time you did this, from start to end" in place of "How do you prioritise?" |
| **No leading either/or** | They agree with whatever the wording favours | Ask "What goes wrong if this lives in another tool?" in place of "Would weekly work?" |
| **Never ask the customer to do your positioning** | "What would count as better than the other product?" invites a list of features | Ask which number moves first, who judges the decision and what they must be shown |
| **Confirm what you know, ask only what is missing** | Asking answered questions again loses trust | "Our understanding is X. Right? The part we cannot tell is Y." |
| **Ask what they would not want to lose** | What people ask for hides what they rely on | "What would you not want to lose from how this works today?" |
| **Discount agreement when you are selling** | Polite agreement is normal with the vendor in the room | Count only what they say unprompted about their own work |

Group the questions by topic and say why they come in that order: usually what the thing is first, then how it works, then how they decide. If you show a demo, show it early and take first reactions. A reaction that only agrees proves nothing. Pair the guide with the hypothesis table, so the synthesis after the call has something to score against.
