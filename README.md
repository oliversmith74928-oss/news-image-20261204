# The World in One Picture — 4 December 2026

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![make.fun](https://make.fun/badge/news-image-20261204/oliversmith74928-oss/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![make.fun](https://make.fun/badge/news-image-20261204/oliversmith74928-oss/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

A newspaper front-page poster that sums up Friday 4 December 2026's world
news in one image. `main.py` (Python 3.13 standard library only) draws the
1024x1024 poster entirely in code — a masthead naming the day plus six story
panels — and writes it to `$MAKEFUN_OUTPUT_DIR/entry.png`. Running it twice
produces byte-identical output.

The six stories, all first reported on 4 December 2026:

1. **US Senate passes Epstein files bill** — the Senate votes unanimously to
   force the release of more Epstein files; the bill goes to Trump.
2. **Trump slams Nobel Prize as political** — Trump says the Nobel committee
   chair's ouster proves the prize is "politically controlled".
3. **Eisenkot nears new Israel government** — Bennett's bid to block the
   coalition fails and talks advance.
4. **UK bans ransom payments** — schools and hospitals are barred from paying
   hackers' demands.
5. **EU accuses Meta over scam ads** — Brussels says Meta failed to curb scam
   ads on its platforms.
6. **Nepal declares flood dead** — thousands missing in the August floods are
   declared dead.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```
