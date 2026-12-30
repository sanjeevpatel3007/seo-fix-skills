# A page that is not on Google

**You need:**

- The HTML of your page. Open it in Chrome, right-click and choose **View page source**, then copy everything.
- Your robots.txt. Open `your-site.com/robots.txt` and copy it.
- The message from Google. In Search Console, paste your address into **URL Inspection**.

```text
You are a technical SEO expert. My page is not on Google. Find out why.

My page: [address]
Google Search Console says: [paste the message, or write "I don't have it"]

My robots.txt:
[paste it, or write "none"]

The HTML of my page:
[paste it]

Check these one by one: noindex, robots.txt rules for Googlebot, the canonical address, and how much text is in the HTML before JavaScript runs.

Then tell me:
1. What blocks Google, if anything. Quote the exact line.
2. The exact change to make, and where.
3. What I should do in Search Console after that.

A noindex, a robots.txt rule or a canonical can be there on purpose, so tell me what else changes before I remove one. If nothing blocks Google, say that clearly, and don't invent a problem. Don't promise that Google will show my page.
```
