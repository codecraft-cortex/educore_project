import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import { Play } from 'lucide-react';
import MarketingShell from '../../components/MarketingShell';
import MorphingIcon from '../../components/MorphingIcon';
import heroSchool from '../../assets/highschool-hero.jpg';
import {
  DEMO_VIDEOS,
  hasPlayableSource,
  mimeForVideoSrc,
  videoPoster,
  videoSourceKind,
  vimeoEmbedUrl,
  youtubeEmbedUrl,
} from '../../data/demoVideos';
import './MarketingPages.css';

const easeOut = [0.16, 1, 0.3, 1];

function VideoCard({ video, t, activeId, onPlay }) {
  const title = t(`demo.videos.${video.id}.title`);
  const description = t(`demo.videos.${video.id}.description`);
  const playable = hasPlayableSource(video);
  const kind = videoSourceKind(video);
  const poster = videoPoster(video, heroSchool);
  const isPlaying = activeId === video.id && playable;
  const ytEmbed = youtubeEmbedUrl(video.youtubeId);
  const vimEmbed = vimeoEmbedUrl(video.vimeoId);
  const localMime = mimeForVideoSrc(video.src);

  return (
    <article className={`mp-video-card lp-glass lp-glass-tile${video.featured ? ' is-featured' : ''}`}>
      <div className="mp-video-frame">
        {isPlaying && kind === 'local' ? (
          <video
            className="mp-video-el"
            poster={poster}
            controls
            autoPlay
            playsInline
            preload="metadata"
          >
            <source src={video.src} {...(localMime ? { type: localMime } : {})} />
          </video>
        ) : null}
        {isPlaying && kind === 'youtube' && ytEmbed ? (
          <iframe
            title={title}
            src={`${ytEmbed}&autoplay=1`}
            className="mp-video-iframe"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        ) : null}
        {isPlaying && kind === 'vimeo' && vimEmbed ? (
          <iframe
            title={title}
            src={`${vimEmbed}&autoplay=1`}
            className="mp-video-iframe"
            allow="autoplay; fullscreen; picture-in-picture"
            allowFullScreen
          />
        ) : null}
        {!isPlaying ? (
          <button
            type="button"
            className="mp-video-poster"
            onClick={() => onPlay(video)}
            aria-label={
              playable
                ? t('demo.playVideo', { title })
                : t('demo.comingSoonAria', { title })
            }
          >
            <img src={poster} alt="" className="mp-video-poster-img" />
            <span className="mp-video-veil" aria-hidden="true" />
            <span className={`mp-play${playable ? '' : ' is-soon'}`} aria-hidden="true">
              <Play size={22} fill="currentColor" />
            </span>
            <span className="mp-video-duration">{video.duration}</span>
            {!playable ? (
              <span className="mp-video-soon">{t('demo.comingSoon')}</span>
            ) : null}
          </button>
        ) : null}
      </div>
      <div className="mp-video-copy">
        <h3 className="mp-video-title">{title}</h3>
        <p className="mp-video-desc">{description}</p>
      </div>
    </article>
  );
}

export default function Demo() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const [activeId, setActiveId] = useState(null);

  const enter = (delay = 0) =>
    reduced
      ? undefined
      : {
          initial: { opacity: 0, y: 10 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.45, ease: easeOut, delay },
        };

  const onPlay = (video) => {
    if (!hasPlayableSource(video)) return;
    setActiveId(video.id);
  };

  return (
    <MarketingShell titleId="mp-demo-title">
      <motion.header className="mp-page-head" {...enter(0.04)}>
        <p className="mp-kicker">{t('demo.kicker')}</p>
        <h1 id="mp-demo-title" className="mp-title">
          {t('demo.title')}
        </h1>
        <p className="mp-lede">{t('demo.lede')}</p>
        <div className="mp-cta-row">
          <Link to="/register" className="lp-btn lp-btn-primary lp-btn-cta">
            <span className="lp-btn-shine" aria-hidden="true" />
            <span>{t('landing.ctaCreate')}</span>
            <span className="lp-btn-glyph">
              <MorphingIcon name="arrow" size={20} color="#ffffff" />
            </span>
          </Link>
          <Link to="/references" className="lp-btn lp-btn-outline">
            {t('landing.navReferences')}
          </Link>
        </div>
      </motion.header>

      <motion.section
        className="mp-video-grid"
        aria-label={t('demo.gridAria')}
        {...enter(0.1)}
      >
        {DEMO_VIDEOS.map((video) => (
          <VideoCard
            key={video.id}
            video={video}
            t={t}
            activeId={activeId}
            onPlay={onPlay}
          />
        ))}
      </motion.section>

      <motion.aside className="mp-band lp-glass lp-glass-tile" {...enter(0.16)}>
        <div className="mp-band-copy">
          <h2 className="mp-band-title">{t('demo.bandTitle')}</h2>
          <p className="mp-band-lede">{t('demo.bandLede')}</p>
        </div>
        <Link to="/register" className="lp-btn lp-btn-primary">
          <span className="lp-btn-shine" aria-hidden="true" />
          {t('landing.ctaCreate')}
        </Link>
      </motion.aside>
    </MarketingShell>
  );
}
