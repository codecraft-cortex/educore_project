/**
 * Demo videos for /demo (and landing teaser).
 *
 * Three sources (priority: local src → YouTube → Vimeo):
 *
 * A) Local file (screen recording on your PC)
 *    1. Put the file in frontend/public/videos/  (any common video extension)
 *    2. Max size: 100 MB per file (enforced by npm run check:demo-videos)
 *    3. Set src: '/videos/mon-fichier.mp4'  (or .webm, .mov, .mkv, …)
 *    4. Optional poster: '/videos/mon-fichier.jpg'
 *
 * B) YouTube — set youtubeId: 'dQw4w9WgXcQ'
 * C) Vimeo  — set vimeoId: '123456789'
 *
 * Leave all empty → “coming soon”.
 */

export const MAX_LOCAL_VIDEO_BYTES = 100 * 1024 * 1024; // 100 MB

/** Extensions accepted for local demo files (browser support varies). */
export const LOCAL_VIDEO_EXTENSIONS = [
  '.mp4',
  '.webm',
  '.ogg',
  '.ogv',
  '.mov',
  '.m4v',
  '.mkv',
  '.avi',
  '.wmv',
];

const MIME_BY_EXT = {
  '.mp4': 'video/mp4',
  '.m4v': 'video/mp4',
  '.webm': 'video/webm',
  '.ogg': 'video/ogg',
  '.ogv': 'video/ogg',
  '.mov': 'video/quicktime',
  '.mkv': 'video/x-matroska',
  '.avi': 'video/x-msvideo',
  '.wmv': 'video/x-ms-wmv',
};

export const DEMO_VIDEOS = [
  {
    id: 'overview',
    src: null, // e.g. '/videos/overview.mp4'
    poster: null, // e.g. '/videos/overview.jpg'
    youtubeId: null,
    vimeoId: null,
    duration: '2:40',
    featured: true,
  },
  {
    id: 'students',
    src: null,
    poster: null,
    youtubeId: null,
    vimeoId: null,
    duration: '3:10',
  },
  {
    id: 'grades',
    src: null,
    poster: null,
    youtubeId: null,
    vimeoId: null,
    duration: '2:55',
  },
  {
    id: 'payments',
    src: null,
    poster: null,
    youtubeId: null,
    vimeoId: null,
    duration: '3:20',
  },
  {
    id: 'attendance',
    src: null,
    poster: null,
    youtubeId: null,
    vimeoId: null,
    duration: '2:15',
  },
];

export function hasPlayableSource(video) {
  return Boolean(video?.src || video?.youtubeId || video?.vimeoId);
}

/** local | youtube | vimeo | null */
export function videoSourceKind(video) {
  if (video?.src) return 'local';
  if (video?.youtubeId) return 'youtube';
  if (video?.vimeoId) return 'vimeo';
  return null;
}

export function extensionOf(path) {
  if (!path || typeof path !== 'string') return '';
  const clean = path.split('?')[0].split('#')[0];
  const i = clean.lastIndexOf('.');
  if (i < 0) return '';
  return clean.slice(i).toLowerCase();
}

export function mimeForVideoSrc(src) {
  return MIME_BY_EXT[extensionOf(src)] || '';
}

export function youtubeEmbedUrl(youtubeId) {
  if (!youtubeId) return null;
  return `https://www.youtube-nocookie.com/embed/${youtubeId}?rel=0&modestbranding=1`;
}

export function vimeoEmbedUrl(vimeoId) {
  if (!vimeoId) return null;
  return `https://player.vimeo.com/video/${vimeoId}?title=0&byline=0&portrait=0`;
}

export function youtubePosterUrl(youtubeId) {
  if (!youtubeId) return null;
  return `https://i.ytimg.com/vi/${youtubeId}/hqdefault.jpg`;
}

export function videoPoster(video, fallback) {
  if (video?.poster) return video.poster;
  if (video?.youtubeId) return youtubePosterUrl(video.youtubeId);
  return fallback;
}
