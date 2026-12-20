# Cubrickle renderer

Portable Python renderer compatible with the existing n8n Gemini pilot's job JSON (episode_id, hook, scenes with narration, label, clip and effect). The black-hole pilot's two source URLs are whitelisted, NASA Goddard / Jeremy Schnittman. Rendering uses Kokoro speech, FFmpeg, timed subtitles and pan/zoom effects; MP4 output is 1080 × 1920.

## GitHub Actions

The included workflow tests the renderer software on push or manual dispatch using generated diagnostic footage and short diagnostic narration. No account/API secrets, uploads or recurring content production. GitHub-hosted Actions are intended for software development, testing and deployment, and are not used here as an ongoing production video-rendering service.

## Production renderer

Run on an authorized compute service with FFmpeg, espeak-ng, Python 3.11 and the libraries from requirements.txt. Export the `job` object from n8n's Validate Scene Plan. Save as job.json and run `python render_job.py job.json output.mp4` on that host. The current n8n workflow uses Modal-specific HTTP endpoints; connecting it to another authorized production cloud host requires an API adapter or workflow changes. GitHub software tests do not provide a production API.

NASA footage source https://svs.gsfc.nasa.gov/13326/ — NASA Goddard/Jeremy Schnittman. Check individual media usage guidelines, fact accuracy and commercial rights before publication. No model or service watermark added. No YouTube publishing functionality.

Local offline FFmpeg compositor smoke test passed. Kokoro and GitHub-hosted test runs are not yet verified.
