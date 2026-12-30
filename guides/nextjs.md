# Next.js

This is about the `app` folder. Your AI tool can make all of these changes in the code.

**Test the finished site, not the development server:**

```bash
npm run build && npm start
```

Then say: "Use the SEO fix skills on `http://localhost:3000`."

| Problem | Where to change it |
|---|---|
| Title and description | `metadata` or `generateMetadata` in `page.tsx` or `layout.tsx`. `title.template` in the layout adds text to every title |
| Page not on Google | `robots` in `metadata`, `app/robots.ts`, headers in `next.config`, and `alternates.canonical` |
| Sitemap | `app/sitemap.ts` |
| Broken link | `<Link href>` in the code, and `redirects()` in `next.config` for moved pages |
| Image alt text | The `alt` of `<Image>` |
| Link preview | `openGraph` in `metadata`, or an `opengraph-image.png` in the route folder |
| Headings | The components. A card or header can be used on many pages |
| Slow page | `next/image`, `next/font`, and `next/script` with a strategy. Keep `"use client"` for small parts |
| Schema | A `<script type="application/ld+json">` in the page, made with `JSON.stringify` |
| AI bots | `app/robots.ts` |
| Languages | `alternates.languages` in `metadata`, and `lang` in the root layout |

**Mistakes that happen often**

- `metadataBase` is missing, so link previews point to localhost or to the wrong address.
- A canonical in the root layout gives every page the same one. Set it in each page.
- `openGraph` in a page replaces the whole `openGraph` of the layout, also the image.
- `metadata` doesn't work in a file with `"use client"`. Put it in the `page.tsx` around it.
- Use `JSON.stringify(data).replace(/</g, "\\u003c")` for schema with texts from users, so nobody can add their own code.
- In Next.js 16, `priority` on `<Image>` is out of date. For the large image at the top use `loading="eager"` and `fetchPriority="high"`.
