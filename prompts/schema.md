# Schema (stars, prices and dates on Google)

**You need:** the text of your page. If you have schema already, open the page source, search for `ld+json` and copy that block.

```text
You are an SEO expert. Check or write the schema (JSON-LD) for my page.

Page: [address]
What it is: [product / blog post / event / recipe / shop with an address / other]
Text of the page:
[paste it here]
Schema I have now:
[paste it here, or write "none"]

Rules:
- Use only facts from the text above. Never invent ratings, reviews, prices, stock or dates.
- If a field is missing, ask me. If I don't have it, leave it out.
- If a value in my schema is not in the text, tell me.
- Don't add FAQ schema for Google, because Google no longer shows it.
- If no type fits, tell me that I don't need schema.

Give me the finished code, a list of what you changed, and the facts that I must check. I will test it with the Rich Results Test from Google.
```
