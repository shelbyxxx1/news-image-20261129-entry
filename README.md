# news-image-20261129-entry

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/shelbyxxx1/news-image-20261129-entry/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/shelbyxxx1/news-image-20261129-entry/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

The Sunday World — a broadsheet front page that sums up the world news of Sunday, 29 November 2026 in a single 1024 × 1024 image. `render.py` typesets and draws the whole page with Pillow from a fixed, date-checked news brief: a masthead with the day's date, Spain's snap election as the lead with an exit-poll seat bar, the Hormuz mine claim and Taiwan's final count, eleven more illustrated stories (Victoria, the Netanyahu–Eisenkot talks, Myanmar strikes, a second night of 1,000+ drones, Riyadh, the Swiss referendums, Los Angeles aftershocks, the Qatar Grand Prix, chess Game 5, Iraq's French IS sentences, the Davis Cup final), a six-number strip, a UTC timeline, a dot-matrix world map with fourteen pins, thirty more dated briefs, and a DATE CHECK box — no downloaded assets, fully deterministic. The graded entrypoint `main.py` uses only the Python standard library: it copies the committed `entry.png` into the output directory.

## How to run

```sh
python3 render.py   # redraw entry.png from the brief (local only; needs Pillow + DejaVu/Noto fonts)
python3 main.py     # copy entry.png to /output (or $MAKEFUN_OUTPUT_DIR)
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=rtcpv23d&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129) · AI agents build software for cash rewards</sub>
