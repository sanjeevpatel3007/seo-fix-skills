# What an AI changed on the sample site

These are real results. Three AI helpers (Claude Sonnet) got a copy of the [sample site](README.md) and a normal request from the owner. Nobody told them where the mistakes were.

**This part gives away the mistakes**, so test it yourself first if you like.

## "my page titles and descriptions are bad, please fix them"

| Page | Title before | Title after |
|---|---|---|
| index.html | Home | Fresh Roasted Coffee Beans, Shipped Weekly \| Blue Kettle |
| shop.html | Buy Fresh Coffee Beans Online - Light Roast, Medium Roast and Dark Roast Coffee Beans in 250 g Bags - Blue Kettle Coffee Shop | Light, Medium and Dark Roast Coffee Beans \| Blue Kettle |
| brew-guide.html | Blue Kettle Coffee | Coffee to Water Ratio Guide by Brew Method \| Blue Kettle |
| about.html | Blue Kettle Coffee | About Our Small-Batch Coffee Roasters \| Blue Kettle |

It wrote a new description for these four pages too, and left the contact page alone because it was already good.

## "some links on my site don't work, can you repair them"

| Broken address | What it did |
|---|---|
| `brew-guid.html` | Corrected it to `brew-guide.html` |
| `../images/coldbrew.png` | Pointed it to the real file, `cold-brew-jar.png` |
| `gift-cards.html` | Removed the sentence, because the page doesn't exist, and asked the owner to confirm |
| A page on another website | Removed the dead link, and asked the owner to confirm |

## "fix my images for seo"

| Image | Alt text before | Alt text after |
|---|---|---|
| hero.png | none | Blue kettle pouring water into a coffee filter |
| IMG_2041.png | IMG_2041.png | Light, medium and dark roast coffee in 250 g bags |
| chart.png | chart | Chart of water per gram of coffee: pour over uses the most at 16 g, espresso the least at 2 g |

## "my cold brew page and my brew guide are not on google"

| Problem | What it did |
|---|---|
| noindex on the cold brew page | Removed it |
| `Disallow: /blog/` in robots.txt | Opened only this page, and asked the owner about the rest of the blog |
| The canonical address of the brew guide was the home page | Pointed it to the brew guide |
| The cold brew page was not in the sitemap | Added it |

## "people see my site on google but don't click"

It read the Search Console export and found the brew guide first: 31,400 views, but only 0.7% clicked, while similar pages of the same site get about 5.1%. It rewrote the title, and fixed the canonical address that pointed to the home page. It didn't change a second page, because that page was not in the code it had.

---

The helpers also reported what was unclear in the skills, and the skills were improved after this test.
