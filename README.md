# plugins

Plugins for [Claude Code](https://code.claude.com/docs) by Vivek Kaushal. Each one holds skills that you can ask for in plain words. Add the marketplace once, then install the plugins you want.

In a Claude Code session:

```
/plugin marketplace add kaushalvivek/plugins
/plugin install naming@kaushalvivek
```

| Plugin | What it does |
|---|---|
| [naming](#naming) | Name a company, product or feature in ten steps, from the job of the name to the final choice. Inspired by how Lexicon Branding works. |
| [wrap-up](#wrap-up) | End a coding session cleanly: improve the skills you used, log what you did, keep the ideas worth keeping, and settle the git changes. |
| [user-research](#user-research) | Turn customer interviews into findings with evidence, and see where your team is surer than the customer was. |
| [visual-options](#visual-options) | Five agents each draw one hard idea their own way, and you pick from a scored gallery. |

Claude Code asks who the plugin is for. Choose **Install for you**, and the plugin is active.

## naming

```
/plugin install naming@kaushalvivek
```

Then say what you want to name, for example `/naming a scheduling tool for dentists`. Claude first agrees with you what the name has to do, and proposes no name before that. It then has separate writers create many names, cuts the list with you, checks who already uses the names that remain, and helps you choose. The writers are separate Claude processes, so they use a good part of your usage limit. Claude tells you how many it plans to start and waits for your yes, unless you have already asked for the team of writers.

The method rests on what [Lexicon Branding](https://www.lexiconbranding.com/brand-naming-process/) has said in public. Lexicon has not reviewed or endorsed it. [The method page](plugins/naming/skills/naming/method.md) says which rules are theirs, which come from research and which are ours, and lists the sources. A web search is not a legal clearance: have a trademark attorney clear the name you choose.

## wrap-up

```
/plugin install wrap-up@kaushalvivek
```

At the end of a session, say "wrap up" or run `/wrap-up`. After significant work it adds a line to your to-do file without asking. It asks before it changes a skill, saves an idea or touches git. For a pull request it needs GitHub’s `gh` program. To tell it where to write, create `~/.claude/wrap-up-config.md`; without that file, Claude asks you. The path under "Ideas File" is a folder:

```markdown
# Wrap Up Config

## To-Do File
Path: ~/path/to/your/to-do/YYYY-MM-DD.md

## Ideas File
Path: ~/path/to/your/ideas/
```

## user-research

```
/plugin install user-research@kaushalvivek
```

Put the transcript in your project, with your team's debrief if you recorded one, and say what you want, for example "write up this interview and tell us where we are surer than the customer was". Claude writes its findings from the interview before it opens the debrief, so that the team's view does not colour them. It also writes discovery questions before a call. A transcript holds what your customer said, so use it only where you may share it with Claude.

## visual-options

```
/plugin install visual-options@kaushalvivek
```

Say which idea people do not get, and what you tried, for example "I keep failing to explain this idea, give me several visual options for it". The gallery is a page you open in your browser, with five pictures, a score for each and one recommendation.

You need Node 20 or later and Python 3.9 or later. For the screenshots, Claude installs Playwright into the folder of the gallery and downloads its Chromium browser, 300 to 500 MB depending on your system. The browser goes into Playwright’s cache in your user account and stays there; a fresh Linux machine may also need `npx playwright install-deps chromium`, which asks for sudo. Five designers that each read, draw and check their own work use a good part of your usage limit. Claude tells you both before it starts and waits for your yes, unless you have already agreed to both.

## Updates

Claude Code does not update this marketplace by itself. To get new versions, run `/plugin`, open **Marketplaces**, select `kaushalvivek` and choose **Update marketplace**. You can turn on auto-update in the same place.

## Other agents

The skills were written for Claude Code. The lines below install them in other agents. Those installs were run, and the skills themselves have not been tried there.

Codex reads this marketplace as it is:

```
codex plugin marketplace add kaushalvivek/plugins
codex plugin add naming@kaushalvivek
```

For Codex, OpenCode and Cursor, the [skills](https://github.com/vercel-labs/skills) command also works. It needs Node.js, and asks which skills and which agents:

```
npx skills add kaushalvivek/plugins
```

## Problems and changes

Open an issue here and name the plugin in the title. Before a pull request, run `python3 check.py`. It checks the manifests, the install lines and the links between the files.

## If you had my earlier skills or plugins

If you installed wrap-up from my older `public-skills` repository, remove that copy, so that only one skill answers. In your `public-skills` folder, run `./install.sh remove wrap-up`.

The Spotify plugin was removed in December 2026, to follow Spotify's developer rules. Once you update, Claude Code turns off a copy that you installed. To uninstall it, run `claude plugin uninstall spotify@kaushalvivek` in a terminal, and delete `~/.claude-spotify`, which holds your sign-in.

## License

MIT. See [LICENSE](LICENSE).
