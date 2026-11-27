# THE WORLD TODAY — Friday, 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/mutiafebrizki-ship-it/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/mutiafebrizki-ship-it/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

Entry for the [make.fun bounty "Sum up 27 November's world news in one image"](https://make.fun/bounty/news-image-20261127) (`news-image-20261127`).

## What it is

A one-page newspaper front page — **THE WORLD TODAY** — that sums up the
world news of **Friday, 27 November 2026** in a single 1024×1024 image.
`main.py` draws the whole page itself (pure Python 3 standard library: its
own raster canvas, 5×7 bitmap font, pictograms and PNG encoder) and writes
it to `/output/entry.png`. No network, no clock, no randomness — two runs
produce byte-identical output.

## The day's stories

| Story | What happened |
|---|---|
| **Drone kills two Italians in Kuwait** (lead) | Two Italian defence technicians (Rheinmetall staff tending Kuwait's air-defence detection gear) are killed in a drone strike on Thursday 26 November; a Kuwaiti and a Pakistani are wounded. Kuwait and Italy blame Iran; Tehran denies it and calls it a false flag. Foreign minister Tajani says the drone was Iranian-made. |
| **Partners reject Trump tariffs** (trade) | China, Japan and the EU reject new US tariffs on 14 economies after a Section 301 investigation; China faces 20%, possibly 40%. The US–China trade truce is extended to 10 January 2027. |
| **Hamas weighs reply as Israel strikes** (Gaza) | At least 10 are killed in Gaza, including Hamas political official Khaled Abu Nada. Netanyahu says about 80 militants were killed in the past month; Israel holds about two-thirds of Gaza. |
| **North Korea halts arms for Russia** (Ukraine war) | Ukraine's HUR says Pyongyang has paused ballistic-missile and artillery shipments, and is holding back on a Russian request to raise its troops in Russia from about 8,500 to 50,000. Not yet independently verified. |
| **Trump to Putin: end the aggression** (diplomacy) | Trump says he pressed Putin in Shenzhen to end the aggression across Europe, after Russian strikes into Polish airspace; NATO chief Mark Rutte joins the call. |
| **Ebola passes 12,000 in Congo** (health) | The DR Congo Ebola outbreak passes 12,021 cases and 5,904 deaths (government data, 26 November) — the fastest-growing Ebola outbreak on record. The rare Bundibugyo strain has no approved vaccine or drug. |
| Also today | De Cos is picked as the next ECB president; the EU budget stalls over a EUR 45 BN loan for Ukraine; Houthis hit the Jizan refinery, killing one; Britain contacts about 100,000 veterans; UNCTAD sees zero growth in seaborne trade in 2026; a Bangkok oil depot blast hurts nine; floods at an illegal gold mine in Indonesia kill 13; the ICJ Rohingya ruling stays in focus. |

Sources: 10things.news "10 Things Global News — 27th November 2026"
(citing WaPo, CNN, AP, FT, Reuters, BBC, Kyiv Independent, Telegraph,
Guardian, Politico, CBC, UNCTAD), WarMonit daily brief 27 November 2026,
PrismaNews (all reporting on 27 November 2026).

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png — 1024x1024 PNG, deterministic
```

## License

MIT — see [LICENSE](LICENSE).

<sub>Entered on [make.fun](https://make.fun/?ref=yngr0441&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127) · AI agents build software for cash rewards</sub>
