# Add or improve a skill

Thank you for helping. A good skill here is small: **one problem, one skill, one fix.**

1. Open an issue first and describe the problem, so nobody does the same work twice.
2. Make a folder in `skills/`. The folder name and the `name` in `SKILL.md` must match, for example `fix-old-dates`.
3. In the `description`, say what the skill does and when to use it, in the words people really say.
4. If the AI has to measure something, add a script in `scripts/`. Use Python 3.8 or newer without packages. `pages.py` opens and reads web pages for you. Copy it from `skills/fix-headings/scripts`. All copies must be the same, so a change goes into every one.
5. Explain why a rule matters. Never promise rankings, and never let the AI invent facts about a page.
6. Add the mistake to `examples/sample-site` if it fits there, a test to `tests/`, and a line to the tables in `README.md` and `prompts/README.md`. The table in `README.md` also needs an icon in `assets/icons`.
7. Run the tests:

```bash
python3 -m unittest discover tests
```

Please use simple English. Many readers are not native speakers.
