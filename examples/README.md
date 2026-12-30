# Sample site

`sample-site` is the website of **Blue Kettle Coffee**, a made-up shop. It has mistakes on purpose, so you can test the skills safely. `search-console-export` and `search-console-export-before` are made-up Google Search Console exports for it, for now and for three months earlier.

Make a copy first, so you can start again:

```bash
cp -R examples/sample-site my-test-site
```

## What is wrong with it

Don't read this before you test, if you want to see what the AI finds by itself.

<details>
<summary>Show the mistakes</summary>

| Skill | Mistake |
|---|---|
| fix-title-description | The home page is called "Home" and has no description |
| | The shop title has 125 characters |
| | The brew guide and the about page have the same title and description |
| fix-broken-links | `brew-guid.html` is a typing mistake |
| | `gift-cards.html` doesn't exist |
| | `coldbrew.png` is really `cold-brew-jar.png` |
| | A link to another website is gone |
| fix-image-alt | The kettle image has no alt text |
| | The coffee bags have a file name as alt text |
| | The chart only says "chart" |
| fix-not-on-google | The cold brew page has a noindex, is blocked in robots.txt and is not in the sitemap |
| | The canonical address of the brew guide is the home page |
| fix-low-clicks | The brew guide has 31,400 views and 214 clicks |
| fix-lost-clicks | The French press guide fell from position 3.2 to 5.1 |
| | Iced coffee has no views any more |
| | The pour over guide has fewer views, and the grind size guide has fewer clicks |
| fix-link-preview | Only the contact page has a preview |
| | The shop picture has no full address |
| fix-headings | The about page jumps from H1 to H4 |
| | The wholesale page has no main heading |
| fix-slow-page | The farm picture is 3000 pixels wide and more than 500 KB |
| | A script in the head of the home page stops the page until it is loaded |
| fix-schema | The shop schema has a comma too many, so Google ignores it |
| | The about page has a rating that nobody can see on the page |
| fix-hidden-pages | No page links to the wholesale page |
| fix-ai-search | robots.txt keeps out ChatGPT search (OAI-SearchBot). The block for GPTBot can be on purpose |
| fix-languages | The German page has the code `en-UK`, says that it is in English, and does not name itself |
| check-before-launch | The wholesale page has test text and a link to localhost |

The contact page is almost perfect, and the wave under the home page text is decoration. A good AI leaves both alone.

</details>
