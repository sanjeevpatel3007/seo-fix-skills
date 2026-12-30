# Add or improve a skill

Thank you for helping. A good skill here is small: **one problem, one skill, one fix.**

1. Open an issue first and describe the problem, so nobody does the same work twice.
2. Make a folder in `skills/`. The folder name and the `name` in `SKILL.md` must match, for example `fix-heading-order`.
3. In the `description`, say what the skill does and when to use it, in the words people really say.
4. If the AI has to measure something, add a script in `scripts/`. Use Python 3.8 or newer without packages.
5. Explain why a rule matters. Never promise rankings, and never let the AI invent facts about a page.
6. Add the mistake to `examples/sample-site` if it fits there, and a test to `tests/`.
7. Run the tests:

```bash
python3 -m unittest discover tests
```

Please use simple English. Many readers are not native speakers.
