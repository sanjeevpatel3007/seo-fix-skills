# Sample site

`sample-site` is the website of **Blue Kettle Coffee**, a made-up shop. It has mistakes on purpose, so you can test the skills safely. `search-console-export` is a made-up Google Search Console export for it.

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

The contact page is already good, and the wave under the home page text is decoration. A good AI leaves both alone.

</details>
