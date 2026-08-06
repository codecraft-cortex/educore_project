# Demo videos (`/demo`)

Drop screen recordings here, then point to them in `src/data/demoVideos.js`.

## Rules

- **Max size:** 100 MB per file
- **Extensions:** `.mp4`, `.webm`, `.ogg`, `.ogv`, `.mov`, `.m4v`, `.mkv`, `.avi`, `.wmv`
- Prefer **MP4 (H.264)** for widest browser support
- If heavier than 100 MB → upload to **YouTube** or **Vimeo** and set `youtubeId` / `vimeoId` instead

## Example

```bash
cp ~/Videos/educore-overview.mp4 frontend/public/videos/overview.mp4
```

```js
// src/data/demoVideos.js
{ id: 'overview', src: '/videos/overview.mp4', youtubeId: null, vimeoId: null, … }
```

Check sizes:

```bash
npm run check:demo-videos
```
