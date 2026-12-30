# SEO Fix Skills

**Free skills that let an AI fix SEO problems in your website's code.** One problem, one skill, one fix.

![Before and after: the skills fix a page title, a broken link and an image without alt text](examples/before-after.png)

A skill is a small folder of instructions for an AI tool such as Claude Code or Codex. Each skill here has a checker script, so the AI works from real results and not from guesses.

## The skills

| Skill | Use it when | Say something like |
|---|---|---|
| [fix-low-clicks](skills/fix-low-clicks/SKILL.md) | Many people see you on Google, but few click | "Here is my Search Console export, what should I fix first?" |
| [fix-title-description](skills/fix-title-description/SKILL.md) | Titles or descriptions are missing, repeated, too short or too long | "Fix my page titles and descriptions" |
| [fix-broken-links](skills/fix-broken-links/SKILL.md) | Links or images don't open | "Some links on my site don't work" |
| [fix-image-alt](skills/fix-image-alt/SKILL.md) | Images have no alt text | "Fix my images for SEO" |
| [fix-not-on-google](skills/fix-not-on-google/SKILL.md) | A page doesn't show up on Google | "Why is my page not on Google?" |

## Install

You need Python 3.8 or newer. There are no packages to install, no account and no API key.

**Claude Code**, inside a session:

```
/plugin marketplace add sanjeevpatel3007/seo-fix-skills
```

```
/plugin install seo-fix-skills@seo-fix-skills
```

**Claude Code or Codex, by copying the folders:**

```bash
git clone https://github.com/sanjeevpatel3007/seo-fix-skills.git
```

```bash
mkdir -p ~/.claude/skills && cp -R seo-fix-skills/skills/* ~/.claude/skills/
```

For Codex, use `~/.agents/skills` in place of `~/.claude/skills`.

**Claude app:** zip one skill folder and upload it to your skills. Here are [Anthropic's steps](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**No coding tools?** Use the [copy-paste prompts](prompts/README.md) in Claude, ChatGPT or any other AI.

## Use it

1. Open your website's folder in your AI tool.
2. Say what is wrong in your own words. The right skill starts by itself.
3. Read the changes before you publish them.

### Find your problems first

Not sure what is wrong? [SEO Dossier](https://chromewebstore.google.com/detail/cgegcdeojbcjkkopejmoeghmfgcdbflp) is my free Chrome extension. It checks the page you have open and lists every problem. Fix them with these skills, then check the page again. The skills also work without it.

## Try it on a sample site

The [examples](examples/README.md) folder has a small made-up coffee shop with mistakes in it. You can test every skill there before you touch your own site. See [what an AI changed](examples/results.md) in our test.

```bash
python3 skills/fix-title-description/scripts/check_titles.py examples/sample-site
```

## Good to know

- **It can't promise rankings.** The skills fix what you control. Google decides the rest.
- **It asks before opening pages to Google.** A noindex or a robots.txt rule can be there on purpose.
- **It doesn't invent facts.** New titles and descriptions only use what is on your page.
- **Your data stays with you.** The scripts send nothing to me. They only open the websites they check. Your AI tool still reads your files, under its own privacy rules.

## Help make it better

Found a bug, or want a new skill? [Open an issue](https://github.com/sanjeevpatel3007/seo-fix-skills/issues). To add a skill, read [CONTRIBUTING.md](CONTRIBUTING.md).

If this helped you, a star helps other people find it.

## License

[MIT](LICENSE). Made by [Sanjeev Patel](https://github.com/sanjeevpatel3007).
