# Performance report

Measured with `python benchmarks/run.py` on a Linux cloud machine: 4 processor cores, **no graphics card**, nothing else running. Raw data: `benchmarks/results/`. Four frames were timed per case, so treat the numbers as good to about 20%.

## Seconds per rendered frame

A 13-second episode has about 156 rendered frames.

| Scene | Draft 288p | 720p | 1080p |
|---|---|---|---|
| One character | 0.17 | 1.76 | 8.01 |
| Two characters | 0.22 | 2.34 | 7.64 |
| Falling objects | 0.15 | 1.46 | 6.44 |
| Busy place, three characters | 0.27 | 2.65 | 11.25 |
| Seamless loop | 0.21 | 2.44 | 11.63 |

1080p also uses more samples per pixel, which is why it costs more than its extra pixels.

## Other steps

| Step | Time |
|---|---|
| Write and score 20 ideas | 1.2 s |
| Check a storyboard | 0.1 s |
| Turn a storyboard into motion and sound | 0.2 to 0.3 s |
| Load a scene in Blender | about 1 s |
| Encode H.264 | 3.4 s |
| Encode VP9 | 8.5 s |

Highest memory use while rendering the launch episodes: 666 MB.

## What to expect

- **720p:** 4 to 7 minutes an episode, so about 200 a day if the machine does nothing else.
- **1080p:** 17 to 30 minutes an episode, about 60 a day.
- The 30 launch episodes took 3.4 hours of rendering, partly while other work was running.

**No Mac numbers exist.** Run the same command on the Mac, once as is and once with `CF_DEVICE=METAL`, before planning daily volume.

## Running cost

No prices were looked up. Assumptions are stated so you can replace them.

- **On your own Mac:** electricity only. Assuming 60 W and 7 minutes, one 720p episode uses 0.007 kWh.
- **Rented server:** price per hour × 7 ÷ 60 per 720p episode.
- **AI writer, off by default:** tokens × your provider's price. The daily token limit caps it.
- **Website:** GitHub Pages, free. It has bandwidth limits, so move the videos if traffic grows.
