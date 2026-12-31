# KorNews
The news, without the feed: https://kornews.netlify.app

- `index.html` is the app. `rockhill.html` is the same app opening on Rock Hill and Charlotte.
- `data/` is the news. The site reads it straight from this repo, so a news update never uses a Netlify deploy.
- `tools/publish.py` writes new editions and calendars into `data/`. A scheduled Claude task runs it every two hours.
