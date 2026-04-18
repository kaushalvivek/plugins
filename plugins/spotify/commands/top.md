---
description: Show your top artists or tracks across different time ranges
argument-hint: [artists|tracks] [short|medium|long]
---

Parse `$ARGUMENTS`:
- First token: `artists` (default) or `tracks`
- Second token (optional): `short`, `medium` (default), or `long` — maps to `short_term`, `medium_term`, `long_term`

Run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/spotify.py top <kind> --range <range>_term --limit 20
```

Format the result as a readable ranked list for the user. For each entry show rank, name, and a relevant secondary field (genres for artists, artist+year for tracks).

Context on the ranges:
- `short_term` ≈ last 4 weeks
- `medium_term` ≈ last 6 months
- `long_term` ≈ past several years
