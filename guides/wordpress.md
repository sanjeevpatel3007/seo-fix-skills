# WordPress

Most changes happen in the WordPress admin, not in files. So the AI checks your live website and gives you the text, and you paste it in.

**Say this to your AI tool:** "Use the SEO fix skills on `https://your-site.com`. It is a WordPress site, so give me the texts and tell me where to paste them."

| Problem | Where to change it |
|---|---|
| Title and description | Open the page and find the box of your SEO plugin, such as Yoast SEO or Rank Math |
| Page not on Google | Settings > Reading. "Discourage search engines" must be off. Then check the "advanced" part of the SEO plugin for a noindex |
| Broken link | Edit the page. If the old address was popular, add a redirect with a redirect plugin |
| Image alt text | Click the image in the page, then fill "Alternative text". A change in the Media Library does not update images that are already in a page |
| Link preview | The social tab in the SEO plugin. If it is empty, most sites use the featured image |
| Headings | The page title is usually the H1. Start with H2 inside the text |
| Slow page | Upload smaller images, turn on caching, and remove plugins that you don't use |
| Schema | The SEO plugin adds the basics. Turn off the schema of other plugins, or you get it twice |
| Hidden pages | Edit a related page and add a link. For menus: Appearance > Menus, or the Navigation block |
| AI bots | The robots.txt editor of your SEO plugin. Check the security plugin and your host too, because they can block bots |
| Languages | Your language plugin, such as Polylang or WPML, makes the tags |

**Sitemap:** `your-site.com/wp-sitemap.xml`, or `your-site.com/sitemap_index.xml` with Yoast SEO or Rank Math.

**Before you change theme files:** make a backup and use a child theme. An update of the theme deletes changes in the theme itself.
