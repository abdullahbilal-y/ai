# Shorts: three pilot episodes, one per niche

1080×1920, 30 fps, 35–40 s, narrated, word-by-word captions, −14 LUFS. Every ending runs into its own first line so the Short loops.

| Rank | Niche | Pilot | Opening line |
|---|---|---|---|
| 1 | **Animal engineering**: how a body solves an impossible problem | `giraffe` | "Every time a giraffe takes a drink, its brain should explode." |
| 2 | **Split-second machines**: what happens inside, in slow motion | `airbag` | "In a crash, your airbag has to beat your face to the steering wheel." |
| 3 | **Space "what if"**: one continuous fall with a live depth counter | `jupiter` | "If you jumped into Jupiter, you would never hit the ground." |

> **Updated recommendation:** animal superpowers *measured against the viewer's own body*. Scored against attention psychology, animals and the human body tied. See [`genres.md`](../.claude/skills/shorts-psychology/genres.md), and [`lessons.md`](../.claude/skills/shorts-psychology/lessons.md) for the script rules and an audit of these three Shorts.

## How the niches were picked

**Nobody publishes viewed-vs-swiped data by niche.** The ranking is a judgement from the evidence below, not a measured result. YouTube Studio numbers from these three pilots are the real test.

- 3D explainers have proven demand: Zack D. Films has about 30M subscribers and trackers put it at roughly 6–8M views per video ([vidIQ](https://vidiq.com/youtube-stats/channel/@zackdfilms/), [Modash](https://www.modash.io/find-influencers/youtube/zackdfilms), [OutlierKit](https://outlierkit.com/channel/zackdfilms)).
- Facts/trivia was the only faceless niche in one small sample (514 Shorts) where about half passed 10,000 views in 14 days ([Echoetch](https://echoetch.com/blog/faceless-youtube-shorts-niches)).
- Target: 70–90% viewed. Below about 60%, distribution reportedly drops ([ContentMatch](https://contentmatch.io/youtube-shorts-algorithm-viewed-vs-swiped-ratio-2026/)). This is third-party guidance, not an official YouTube figure.
- Education has the highest median long-form RPM in AIR's 300-channel data ($10.22), but Shorts pay a small fraction of long-form ([AIR](https://air.io/en/air-data-findings/youtube-monetization-statistics-2026)).
- Risk: since July 2026 YouTube removes monetization from channels of near-identical, templated videos, AI or not ([Tubefilter](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/), [TechCrunch](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/)). Give each episode its own idea, set and visuals.

Why animals rank first: every species is a new episode, the "this should kill it, but it doesn't" hook repeats without feeling templated, and few large channels turned up in the search. Pick **one** niche for the channel; mixing all three muddies the audience.

**Next ten for niche 1:** woodpecker (why its brain survives, and it isn't a cushioned skull), elephant trunk (no bones, tens of thousands of muscle bundles), mantis shrimp punch, whale heart, owl neck, gecko feet, camel in heat, electric eel, hummingbird heart, octopus with three hearts.

## Publishing copy

- **giraffe**: *Why Giraffes' Brains Don't Explode* · #giraffe #animals #science
- **airbag**: *Your Airbag vs Your Face* · #cars #engineering #howitworks
- **jupiter**: *What If You Jumped Into Jupiter?* · #space #jupiter #whatif

## Fact check

| Claim | Source |
|---|---|
| Giraffe heart up to 25 lb; blood stored in the neck returns on raising the head | [EarthDate](https://www.earthdate.org/files/000/003/245/EarthDate_321_BW.pdf) |
| Head about 2 m above heart; pressure around 220/180, roughly double a human's | [Smithsonian](https://www.smithsonianmag.com/science-nature/cardiovascular-secrets-giraffes-180977785/) |
| Net of vessels (carotid rete) dampens pressure at the brain; jugular valves | [Annual Reviews](https://annualreviews.org/doi/pdf/10.1146/annurev-physiol-031620-094629). Valves are *presumed* to block backflow, and the full mechanism is still debated. |
| Airbag full about 50 ms after detection, about 200 mph | [Clemson](https://cecas.clemson.edu/cvel/auto/systems/airbag_deployment.html). The other values on the on-screen counter are illustrative. |
| Galileo probe: 58 minutes of data, around 100 miles down | [NASA](https://science.nasa.gov/mission/galileo-jupiter-atmospheric-probe). NASA pages give both 97 and 124 miles. |
| Ammonia clouds about −171 to −184 °F | [Berkeley](https://news.berkeley.edu/2016/06/02/new-radio-map-of-jupiter-reveals-whats-beneath-colorful-clouds/), [EBSCO](https://ebsco.com/research-starters/astronomy-and-astrophysics/jupiters-atmosphere) |
| No surface; gas to liquid to metallic hydrogen; core tens of thousands of kelvin | [NASA Space Place](https://spaceplace.nasa.gov/jupiter/en), [Astronomy](https://www.astronomy.com/science/do-gas-giant-planets-like-jupiter-hand-saturn-have-solid-surfaces/). Depths on the counter past 100 miles are approximate. |

## Rebuild

Built on [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video) (MIT). Voice: [Kokoro](https://github.com/thewh1teagle/kokoro-onnx). Models, textures, music and effects are generated by the code here. Font: Montserrat (OFL).

```bash
git clone --depth 1 https://github.com/doorlessai/explainer-video && (cd explainer-video && npm install --ignore-scripts)
export EXPLAINER_ROOT=$PWD/explainer-video CHROME_PATH=/path/to/chromium
pip install numpy scipy scikit-image pillow soundfile kokoro-onnx sherpa-onnx
python tools/sculpt.py giraffe organs dummy car astro          # 3D models
node tools/render.mjs giraffe out events && python tools/mix.py giraffe out
node tools/render.mjs giraffe out 0 1                          # shard 0 of 1
mkdir -p renders && ffmpeg -i out/giraffe.0.mp4 -i out/giraffe.mix.wav -c:v copy -c:a aac -b:a 256k -shortest renders/giraffe.mp4
```

To change narration, edit `src/scripts.json` and run `tools/voice.py <id> <models_dir>` (the folder with the Kokoro files and the sherpa-onnx Parakeet 110m model in `asr/`). Animation follows the new word timings, but words used as cues in the page must still exist.
