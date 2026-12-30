# What an AI changed on the sample site

These are real results. AI helpers (Claude Sonnet) got a copy of the [sample site](README.md) and normal requests from the owner. Nobody told them where the mistakes were. The owner could not answer questions, so they had to leave some things open.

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

## "when i share my site on whatsapp there is no picture, please fix"

It added a title, a description and a picture to the preview of seven pages, all from facts on the page. The German page got German text. It corrected the picture address of the shop from `/images/IMG_2041.png` to a full address, and left the contact page alone.

## "an seo tool says my headings are wrong, fix it"

| Page | Before | After |
|---|---|---|
| about.html | H1, then H4 | H1, then H2, with the old size |
| wholesale.html | Two H2, no H1 | H1, then H2, with the old size |

## "my website takes long to open"

| File | Before | After |
|---|---|---|
| Farm photo | 536 KB | 22 KB, or 110 KB in old browsers |
| Menu script | Stopped the page until it was loaded | Loads next to the page |

It kept the old photo and asked the owner before deleting it.

## "i want the price and stars on google like other shops, check my schema"

It removed the 4.9 stars from the about page, because nobody could see them on the page and a shop can't rate itself. It **didn't** add a price or stars. It told the owner that both must first be on the page, and asked for the real price.

## "chatgpt does not know my shop. i am fine with ai search but i don't want them to train on my texts"

It opened robots.txt for ChatGPT search. One training bot was closed out already, and it added five more. It told the owner that nobody can promise that ChatGPT mentions the shop.

## "google shows the english page to people in germany"

| Problem | What it did |
|---|---|
| The German page said that it is in English | Changed it to German |
| The code `en-UK`, and no line for the German page itself | Gave both pages the same correct list |
| No canonical address | Each page now points to itself |

## "nobody visits some of my pages, are there pages without links? please fix"

It found the wholesale page, and **didn't** link to it, because it still had test text and a link that only works on the owner's computer. It asked for the missing text first.

## "my google traffic dropped, why? fix what you can"

It found the four pages behind the drop from 6,002 to 4,171 clicks, with a different reason for each. It changed nothing, because these pages were not in the folder it had.

## "check my site before launch"

It gave one list with 14 lines, sorted by what to fix first, and changed nothing, because the owner only asked for a check. It also saw that 800 pixel images are too wide for a phone, which no script had told it.

---

The helpers also reported what was unclear in the skills, and the skills were improved after this test.
