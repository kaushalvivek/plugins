---
description: Guided first-time setup for the Spotify plugin — creates dev app, captures credentials, runs OAuth
---

You are guiding the user through first-time setup of the Spotify plugin. Walk them through these steps.

## 1. Check if already set up

Run:

```bash
test -f ~/.claude-spotify/token.json && python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/spotify.py status 2>&1 | head -3
```

If it returns a JSON response (with `"playing"` or `"state"` fields), the plugin is already configured. Tell the user setup is already complete and list the commands they can use:
- `/spotify:now-playing` — what's playing now
- `/spotify:top artists` — top artists
- `/spotify:profile` — generate the visual profile

Then stop.

If the file doesn't exist or the call fails with an auth error, proceed.

## 2. Create the Spotify developer app

Tell the user to open https://developer.spotify.com/dashboard and log in, then click **Create app** and fill in:

- **App name:** anything (e.g. `claude-code`)
- **Redirect URI:** exactly `http://127.0.0.1:8888/callback` — Spotify rejects `localhost` for new apps; it must be the IP
- **Which APIs are you planning to use?** check **Web API**

After clicking Save, the app page shows **Client ID** immediately. To get **Client secret**, click **View client secret** (or **Settings** → **View client secret**).

Wait for the user to confirm they have both values.

## 3. Capture credentials

Use the `AskUserQuestion` tool to ask for:
1. Client ID
2. Client Secret

Then write them to `~/.claude-spotify/.env` with tight permissions:

```bash
mkdir -p ~/.claude-spotify
cat > ~/.claude-spotify/.env <<EOF
SPOTIFY_CLIENT_ID=<value from user>
SPOTIFY_CLIENT_SECRET=<value from user>
EOF
chmod 600 ~/.claude-spotify/.env
```

## 4. Run OAuth

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/spotify.py auth
```

This opens the user's browser to Spotify's authorize page. They click **Agree**. The script captures the callback on `127.0.0.1:8888` and saves tokens to `~/.claude-spotify/token.json`.

If the browser doesn't open, the script prints a URL — share it with the user and ask them to paste it.

The Bash harness may background long-running commands. If the OAuth call gets backgrounded, tell the user you'll wait for them to approve, then check on completion via the task notification.

## 5. Verify

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/spotify.py status
```

If this returns a JSON response (even `{"playing": false, "reason": "no active device"}`), setup is complete. Tell the user.

## Common failures

- **`redirect_uri: Not matching configuration`** — the Redirect URI in the Spotify app doesn't match. Instruct them: app → Settings → Redirect URIs → **add exactly** `http://127.0.0.1:8888/callback` → Save. Then rerun step 4.
- **Timeout waiting for callback** — they didn't click Agree in the 5-minute window. Rerun step 4.
- **`Insufficient client scope`** on later API calls — if the plugin ever adds new scopes, users need to rerun `auth` to regrant. Just rerun step 4.
