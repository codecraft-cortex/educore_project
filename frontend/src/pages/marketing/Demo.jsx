import React, { useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion, AnimatePresence } from 'framer-motion';
import {
  Play, Sparkles, CheckCircle2, MonitorPlay, ArrowRight,
  GraduationCap, Wallet, ClipboardCheck, Users, BookOpen, Clock, ShieldCheck
} from 'lucide-react';
import MarketingShell from '../../components/MarketingShell';
import MorphingIcon from '../../components/MorphingIcon';
import { KineticWords, RevealRule, ScrollRail } from './LandingMotion';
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

const CATEGORY_ICONS = {
  overview: MonitorPlay,
  students: Users,
  grades: BookOpen,
  payments: Wallet,
  attendance: ClipboardCheck,
};

function VideoCard({ video, t, activeId, onPlay, isFeatured = false }) {
  const title = t(`demo.videos.${video.id}.title`);
  const description = t(`demo.videos.${video.id}.description`);
  const playable = hasPlayableSource(video);
  const kind = videoSourceKind(video);
  const poster = videoPoster(video, heroSchool);
  const isPlaying = activeId === video.id && playable;
  const ytEmbed = youtubeEmbedUrl(video.youtubeId);
  const vimEmbed = vimeoEmbedUrl(video.vimeoId);
  const localMime = mimeForVideoSrc(video.src);
  const Icon = CATEGORY_ICONS[video.id] || MonitorPlay;

  return (
    <article
      className={`mp-demo-card${isFeatured ? ' is-featured' : ''}${
        isPlaying ? ' is-playing' : ''
      }`}
    >
      <div className="mp-demo-screen">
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
            className="mp-demo-poster-btn"
            onClick={() => onPlay(video)}
            aria-label={
              playable
                ? t('demo.playVideo', { title })
                : t('demo.comingSoonAria', { title })
            }
          >
            <img src={poster} alt="" className="mp-demo-poster-img" />
            <div className="mp-demo-poster-overlay" />
            <div className="mp-demo-play-halo">
              <span className="mp-demo-play-btn">
                <Play size={24} fill="currentColor" />
              </span>
            </div>
            <div className="mp-demo-time-tag">
              <Clock size={12} />
              <span>{video.duration}</span>
            </div>
            {!playable ? (
              <span className="mp-demo-badge-soon">
                <Sparkles size={11} />
                <span>{t('demo.comingSoon')}</span>
              </span>
            ) : null}
          </button>
        ) : null}
      </div>

      <div className="mp-demo-info">
        <div className="mp-demo-tag-row">
          <span className="mp-demo-cat-badge">
            <Icon size={13} />
            <span>{isFeatured ? 'Module Principal' : 'Visite Guidée'}</span>
          </span>
          <span className="mp-demo-hd-badge">Full HD · 60 FPS</span>
        </div>

        <h3 className="mp-demo-title">{title}</h3>
        <p className="mp-demo-desc">{description}</p>

        <div className="mp-demo-footer-action">
          <button
            type="button"
            className="mp-demo-watch-btn"
            onClick={() => onPlay(video)}
          >
            <Play size={15} fill="currentColor" />
            <span>{playable ? 'Visionner la démonstration' : 'Aperçu vidéo bientôt disponible'}</span>
          </button>
        </div>
      </div>
    </article>
  );
}

export default function Demo() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;
  const [activeId, setActiveId] = useState(null);
  const [selectedCategory, setSelectedCategory] = useState('all');

  const enter = (delay = 0) =>
    reduced
      ? undefined
      : {
          initial: { opacity: 0, y: 14 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.5, ease: easeOut, delay },
        };

  const onPlay = (video) => {
    if (!hasPlayableSource(video)) return;
    setActiveId(video.id);
  };

  const categories = [
    { id: 'all', label: 'Toutes les vidéos', icon: MonitorPlay },
    { id: 'overview', label: "Vue d'ensemble", icon: MonitorPlay },
    { id: 'students', label: 'Élèves & Inscriptions', icon: Users },
    { id: 'grades', label: 'Notes & Bulletins', icon: BookOpen },
    { id: 'payments', label: 'Finances & Reçus', icon: Wallet },
    { id: 'attendance', label: 'Présences & Appels', icon: ClipboardCheck },
  ];

  const filteredVideos = useMemo(() => {
    if (selectedCategory === 'all') return DEMO_VIDEOS;
    return DEMO_VIDEOS.filter((v) => v.id === selectedCategory);
  }, [selectedCategory]);

  const featuredVideo = DEMO_VIDEOS.find((v) => v.featured) || DEMO_VIDEOS[0];
  const gridVideos = selectedCategory === 'all'
    ? DEMO_VIDEOS.filter((v) => v.id !== featuredVideo.id)
    : filteredVideos;

  return (
    <MarketingShell titleId="mp-demo-title">
      <ScrollRail className="lp-scroll-rail" />

      {/* ── En-tête de page moderne ── */}
      <motion.header className="mp-demo-hero" {...enter(0.04)}>
        <div className="mp-demo-hero-kicker">
          <span className="mp-hero-pill">
            <Sparkles size={14} />
            <span>Visite Virtuelle Guidée</span>
          </span>
        </div>
        <h1 id="mp-demo-title" className="mp-demo-main-title">
          <KineticWords
            text={t('demo.title')}
            delay={0.12}
            stagger={0.05}
            reduced={reduced}
          />
        </h1>
        <p className="mp-demo-main-lede">{t('demo.lede')}</p>
        <div className="mp-demo-hero-pills">
          <span className="mp-trust-item">
            <CheckCircle2 size={16} color="#059669" />
            <span>Sans carte bancaire requise</span>
          </span>
          <span className="mp-trust-item">
            <CheckCircle2 size={16} color="#059669" />
            <span>Démos réelles filmées sur le logiciel</span>
          </span>
          <span className="mp-trust-item">
            <CheckCircle2 size={16} color="#059669" />
            <span>Support francophone & anglophone</span>
          </span>
        </div>
      </motion.header>

      {/* ── Catégories / Filtres interactifs ── */}
      <motion.nav
        className="mp-demo-filter-bar"
        aria-label="Filtrer les modules de démo"
        {...enter(0.08)}
      >
        {categories.map((cat) => {
          const CatIcon = cat.icon;
          const active = selectedCategory === cat.id;
          return (
            <button
              key={cat.id}
              type="button"
              className={`mp-demo-filter-btn${active ? ' is-active' : ''}`}
              onClick={() => setSelectedCategory(cat.id)}
            >
              <CatIcon size={15} />
              <span>{cat.label}</span>
            </button>
          );
        })}
      </motion.nav>

      {/* ── Vidéo Vedette (Hero Video Card) ── */}
      {selectedCategory === 'all' && (
        <motion.section
          className="mp-featured-section"
          aria-label="Vidéo principale"
          {...enter(0.12)}
        >
          <VideoCard
            video={featuredVideo}
            t={t}
            activeId={activeId}
            onPlay={onPlay}
            isFeatured
          />
        </motion.section>
      )}

      {/* ── Grille moderne des modules ── */}
      <motion.section
        className="mp-clean-video-grid"
        aria-label={t('demo.gridAria')}
        {...enter(0.16)}
      >
        {gridVideos.map((video) => (
          <VideoCard
            key={video.id}
            video={video}
            t={t}
            activeId={activeId}
            onPlay={onPlay}
            isFeatured={false}
          />
        ))}
      </motion.section>

      {/* ── Bannière CTA d'inscription ── */}
      <motion.aside className="mp-demo-cta-banner" {...enter(0.2)}>
        <div className="mp-demo-cta-glow" aria-hidden="true" />
        <div className="mp-demo-cta-content">
          <span className="mp-cta-subhead">Prêt à tester par vous-même ?</span>
          <h2 className="mp-demo-cta-title">
            Activez l'espace complet de votre établissement en moins de 3 minutes
          </h2>
          <p className="mp-demo-cta-desc">
            Bénéficiez immédiatement des 2 mois offerts et de l'accompagnement personnalisé de notre équipe technique.
          </p>
          <div className="mp-demo-cta-btns">
            <Link to="/register" className="lp-btn lp-btn-primary lp-btn-cta">
              <span className="lp-btn-shine" aria-hidden="true" />
              <span>{t('landing.ctaCreate')}</span>
              <span className="lp-btn-glyph">
                <MorphingIcon name="arrow" size={20} color="#ffffff" />
              </span>
            </Link>
            <Link to="/references" className="lp-btn lp-btn-outline">
              Découvrir les avis & références
            </Link>
          </div>
        </div>
      </motion.aside>
    </MarketingShell>
  );
}
