# Shopify

Texts are changed in the Shopify admin. Things in the design are changed in the theme code.

**Say this to your AI tool:** "Use the SEO fix skills on `https://your-shop.com`. It is a Shopify shop, so give me the texts and tell me where to paste them."

If your AI tool has the theme code, work on a **copy**: Online Store > Themes > "…" > Duplicate.

| Problem | Where to change it |
|---|---|
| Title and description | Open the product, collection or page. Edit "Search engine listing" at the bottom. For the home page: Online Store > Preferences |
| Shop not on Google | Online Store > Preferences. A shop with a password is not on Google |
| Broken link | Search the admin for "URL redirects" and add the old and the new address |
| Image alt text | Open the product, click the image, and choose to add alt text |
| Link preview | Online Store > Preferences > social sharing image. Products use their own first image |
| Headings | In the theme code, inside `sections` and `snippets` |
| Slow page | Remove apps that you don't use. Their code can stay in the theme, so look for it in `theme.liquid`. Use `image_url` with a width for images |
| Schema | Look in the theme for `application/ld+json` or `structured_data` first. Review apps add their own, so check for doubles |
| Hidden pages | Content > Menus, or a link in a text. A product without a collection is easy to miss |
| AI bots | Theme code > Add a new template > `robots.txt`. Keep Shopify's own rules and only add yours |
| Languages | Settings > Languages. Shopify makes the tags for published languages |

**Sitemap:** `your-shop.com/sitemap.xml`. Shopify makes it for you.
