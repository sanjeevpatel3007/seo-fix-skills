<h1 align="center">SEO Fix Skills</h1>

<p align="center">
<b>Tell your AI what is wrong with your website. It finds the problem and fixes the code.</b><br>
14 free skills for AI tools such as Claude Code and Codex.
</p>

<p align="center">
<img src="https://img.shields.io/badge/skills-14-c9461d" alt="14 skills">
<img src="https://img.shields.io/badge/price-free-1f8a47" alt="Price: free">
<img src="https://img.shields.io/badge/API_key-not_needed-2b68ad" alt="No API key needed">
<img src="https://img.shields.io/badge/license-MIT-6b4a38" alt="MIT license">
</p>

<p align="center">
<a href="#quick-start"><b>Quick start</b></a> &nbsp;·&nbsp;
<a href="#find-your-problem"><b>Find your problem</b></a> &nbsp;·&nbsp;
<a href="prompts/README.md"><b>Copy-paste prompts</b></a> &nbsp;·&nbsp;
<a href="examples/README.md"><b>Try it on a sample site</b></a>
</p>

<p align="center">
<img src="assets/hero.webp" width="830" alt="You say: My link has no picture on WhatsApp. Before: the link shows no picture and the title Home. After: it shows a picture of a blue kettle and the title Blue Kettle Coffee, roasted this week, at your door.">
</p>

## How it works

<table>
<tr>
<td width="33%" valign="top"><img src="assets/icons/step-1.svg" width="40" height="40" alt=""><br><b>1. You say what is wrong</b><br>Use normal words, such as “my website takes long to open”.</td>
<td width="33%" valign="top"><img src="assets/icons/step-2.svg" width="40" height="40" alt=""><br><b>2. The skill checks your site</b><br>A small script looks at your pages, so the AI doesn't have to guess.</td>
<td width="33%" valign="top"><img src="assets/icons/step-3.svg" width="40" height="40" alt=""><br><b>3. The AI fixes the code</b><br>You read the changes before you publish them.</td>
</tr>
</table>

**What is a skill?** A small folder with instructions for an AI tool. The AI opens the right one by itself when you describe your problem.

## Quick start

You need [Claude Code](https://code.claude.com/docs) and Python 3.8 or newer. To check your Python, type `python3 --version` in a terminal.

**1. Install the skills.** Type these two lines in Claude Code, one after the other:

```
/plugin marketplace add sanjeevpatel3007/seo-fix-skills
```

```
/plugin install seo-fix-skills@seo-fix-skills
```

**2. Open your website's folder** in Claude Code and say:

```
Check my website before launch
```

**3. Choose what to fix.** You get one list, with the most important problem first. Then say, for example:

```
Fix the first three problems
```

> [!TIP]
> **No coding tools?** Copy a ready [prompt](prompts/README.md) into Claude, ChatGPT or any other AI chat. There is one for every problem.

<details>
<summary><b>Install in Codex, or copy the folders yourself</b></summary>

<br>

Download the skills:

```bash
git clone https://github.com/sanjeevpatel3007/seo-fix-skills.git
```

For **Codex**:

```bash
mkdir -p ~/.agents/skills && cp -R seo-fix-skills/skills/* ~/.agents/skills/
```

For **Claude Code**:

```bash
mkdir -p ~/.claude/skills && cp -R seo-fix-skills/skills/* ~/.claude/skills/
```

</details>

<details>
<summary><b>Install in the Claude app</b></summary>

<br>

Zip one skill folder and upload it to your skills. Here are [Anthropic's steps](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

The skill `check-before-launch` needs the other folders next to it, so it works better in Claude Code or Codex.

</details>

<details>
<summary><b>Update to the newest version</b></summary>

<br>

Type these two lines in a terminal, then restart Claude Code:

```bash
claude plugin marketplace update seo-fix-skills
```

```bash
claude plugin update seo-fix-skills@seo-fix-skills
```

</details>

## Find your problem

Not sure what is wrong? Use the first one. It runs the other checks for you.

<table>
<tr><th width="620" align="left">Your problem</th><th width="210" align="left">Skill</th></tr>
<tr><td colspan="2"><b>Start here</b></td></tr>
<tr>
<td><img src="assets/icons/check-before-launch.svg" width="36" height="36" align="left" alt=""><b>You want to check everything, or your site goes live soon</b><br>Say: “Check my website before launch”</td>
<td><a href="skills/check-before-launch/SKILL.md">check-before-launch</a></td>
</tr>
<tr><td colspan="2"><b>Google and visitors</b></td></tr>
<tr>
<td><img src="assets/icons/fix-not-on-google.svg" width="36" height="36" align="left" alt=""><b>Your page doesn't show up on Google</b><br>Say: “Why is my page not on Google?”</td>
<td><a href="skills/fix-not-on-google/SKILL.md">fix-not-on-google</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-low-clicks.svg" width="36" height="36" align="left" alt=""><b>Many people see you on Google, but few click</b><br>Say: “Here is my Search Console export, what should I fix first?”</td>
<td><a href="skills/fix-low-clicks/SKILL.md">fix-low-clicks</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-lost-clicks.svg" width="36" height="36" align="left" alt=""><b>You get fewer visitors from Google than before</b><br>Say: “My traffic dropped, why?”</td>
<td><a href="skills/fix-lost-clicks/SKILL.md">fix-lost-clicks</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-ai-search.svg" width="36" height="36" align="left" alt=""><b>ChatGPT, Claude or other AI tools can't read your site</b><br>Say: “Can ChatGPT read my website?”</td>
<td><a href="skills/fix-ai-search/SKILL.md">fix-ai-search</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-languages.svg" width="36" height="36" align="left" alt=""><b>Google shows the wrong language</b><br>Say: “Google shows my English page in Germany”</td>
<td><a href="skills/fix-languages/SKILL.md">fix-languages</a></td>
</tr>
<tr><td colspan="2"><b>Your pages</b></td></tr>
<tr>
<td><img src="assets/icons/fix-title-description.svg" width="36" height="36" align="left" alt=""><b>Page titles or descriptions are missing, too short or too long</b><br>Say: “Fix my page titles and descriptions”</td>
<td><a href="skills/fix-title-description/SKILL.md">fix-title-description</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-link-preview.svg" width="36" height="36" align="left" alt=""><b>A shared link shows no picture or the wrong text</b><br>Say: “My link has no picture on WhatsApp”</td>
<td><a href="skills/fix-link-preview/SKILL.md">fix-link-preview</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-headings.svg" width="36" height="36" align="left" alt=""><b>The main heading is missing, or headings are in the wrong order</b><br>Say: “Fix my headings”</td>
<td><a href="skills/fix-headings/SKILL.md">fix-headings</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-image-alt.svg" width="36" height="36" align="left" alt=""><b>Images have no text for Google and blind visitors</b><br>Say: “Fix my images for SEO”</td>
<td><a href="skills/fix-image-alt/SKILL.md">fix-image-alt</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-schema.svg" width="36" height="36" align="left" alt=""><b>You want prices, stars or dates on Google</b><br>Say: “Check my schema”</td>
<td><a href="skills/fix-schema/SKILL.md">fix-schema</a></td>
</tr>
<tr><td colspan="2"><b>Links and speed</b></td></tr>
<tr>
<td><img src="assets/icons/fix-broken-links.svg" width="36" height="36" align="left" alt=""><b>Links or images don't open</b><br>Say: “Some links on my site don't work”</td>
<td><a href="skills/fix-broken-links/SKILL.md">fix-broken-links</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-hidden-pages.svg" width="36" height="36" align="left" alt=""><b>Nobody finds a page, because no other page links to it</b><br>Say: “Which of my pages have no links?”</td>
<td><a href="skills/fix-hidden-pages/SKILL.md">fix-hidden-pages</a></td>
</tr>
<tr>
<td><img src="assets/icons/fix-slow-page.svg" width="36" height="36" align="left" alt=""><b>Your page opens slowly</b><br>Say: “My website takes long to open”</td>
<td><a href="skills/fix-slow-page/SKILL.md">fix-slow-page</a></td>
</tr>
</table>

**Where do I change it?** Short guides for [WordPress](guides/wordpress.md), [Shopify](guides/shopify.md) and [Next.js](guides/nextjs.md) show the right place for each problem.

## Real results

We gave an AI a small made-up coffee shop with mistakes in it. This is what it changed:

<p align="center">
<img src="assets/before-after.webp" width="830" alt="Before and after. Page title: Home becomes Fresh Roasted Coffee Beans, Shipped Weekly, Blue Kettle. Link: brew-guid.html becomes brew-guide.html. Image text: IMG_2041.png becomes Light, medium and dark roast coffee in 250 g bags. Photo size: 536 KB becomes 22 KB.">
</p>

See [everything it changed](examples/results.md), also what it left alone on purpose. You can [test the skills on the same shop](examples/README.md) before you use them on your own site.

## See the problems in your browser

<a href="https://chromewebstore.google.com/detail/cgegcdeojbcjkkopejmoeghmfgcdbflp"><img src="assets/seo-dossier.webp" width="830" alt="SEO Dossier shows a score of 91 out of 100, 4 things to improve and how to fix each one"></a>

[**SEO Dossier**](https://chromewebstore.google.com/detail/cgegcdeojbcjkkopejmoeghmfgcdbflp) is my free Chrome extension. Open any page, click the icon, and see what is good and what is wrong. Fix it with these skills, then check the page again. The skills also work without it.

## Good to know

- **It can't promise rankings.** The skills fix what you control. Google decides the rest.
- **It doesn't make up facts.** New texts only use what is on your page. It never invents prices, stars or reviews.
- **It asks first when something can be on purpose.** For example, a page that is hidden from Google.
- **Your data stays with you.** The scripts send nothing to me. They only open the websites they check. Your AI tool still reads your files, under its own privacy rules.

## Help make it better

- Found a bug, or want a new skill? [Open an issue](https://github.com/sanjeevpatel3007/seo-fix-skills/issues).
- Want to add a skill? Read [CONTRIBUTING.md](CONTRIBUTING.md).
- Did it help you? A star ⭐ helps other people find it.

<p align="center">
<a href="LICENSE">MIT license</a> &nbsp;·&nbsp; Made by <a href="https://github.com/sanjeevpatel3007">Sanjeev Patel</a>
</p>
