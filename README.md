# KorNews
The news, without the feed: https://kornews.netlify.app

- `index.html` is the app. `rockhill.html` is the same app opening on Rock Hill and Charlotte.
- `data/` is the news. The site reads it straight from this repo, so a news update never uses a Netlify deploy.
- `tools/GUIDE.md` is how KorNews is written: topics, voice, fairness and link rules, and the data shape.
- `tools/COB.md` and `tools/check_cob.py` do the same for the daily quotes, Off the Cob, Philosophy and Mindfulness.
- `tools/check.py` checks an edition before it goes out, including that links are free to read. `tools/publish.py` writes new editions and calendars into `data/`. A scheduled Claude task runs both every two hours.
