/**
 * Kit de chargement haut de gamme EduCore
 * Animations GPU pures (composite-only transform/opacity),
 * vocabulaire visuel moderne et élégant, skeletons fidèles à la mise en page.
 */
import React from 'react';
import brandLogo from '../assets/EduCore_Logo_Transparent.png';

/** Barre de progression ultra-fine et discrète ancrée tout en haut de l'écran. */
export const TopLoadingBar = () => (
  <div className="top-loader-bar" role="progressbar" aria-label="Chargement..." aria-valuemin={0} aria-valuemax={100} />
);

/** Bloc squelette animé — brillance GPU ultra-fluide (translate3d). */
export const Skeleton = ({ w = '100%', h = 20, r = 8, className = '', style }) => (
  <div
    className={`sk-shimmer ${className}`}
    style={{ width: w, height: h, borderRadius: r, ...style }}
    aria-hidden="true"
  />
);

/** Spinner moderne avec anneau de fond et arc avant-plan fluide. */
export const Spinner = ({ size = 18, color = 'currentColor', className = '' }) => (
  <svg
    className={`sk-spin ${className}`}
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
  >
    <circle
      cx="12"
      cy="12"
      r="9.5"
      stroke={color}
      strokeOpacity="0.18"
      strokeWidth="2.5"
    />
    <path
      d="M12 2.5C17.2467 2.5 21.5 6.75329 21.5 12"
      stroke={color}
      strokeWidth="2.5"
      strokeLinecap="round"
    />
  </svg>
);

/** Micro-spinner pour boutons d'action (évite tout saut de mise en page). */
export const ButtonSpinner = ({ size = 14, className = 'text-current' }) => (
  <Spinner size={size} className={`shrink-0 ${className}`} />
);

/** Squelette pour une tuile KPI (statistiques de haut de page). */
export const KpiSkeleton = ({ className = '' }) => (
  <div className={`p-4 rounded-2xl bg-white/80 border border-slate-100 shadow-2xs space-y-3 ${className}`}>
    <div className="flex items-center justify-between">
      <Skeleton w="45%" h={12} r={4} />
      <Skeleton w={32} h={32} r={10} />
    </div>
    <Skeleton w="65%" h={26} r={6} />
    <Skeleton w="35%" h={10} r={4} />
  </div>
);

/** Squelette de tableau complet (en-tête + lignes avec colonnes réalistes). */
export const TableSkeleton = ({ rows = 5, cols = 4, rowH = 42, className = '' }) => (
  <div className={`w-full bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-2xs ${className}`} aria-busy="true" aria-live="polite">
    <div className="p-4 bg-slate-50/70 border-b border-slate-100 flex items-center justify-between gap-4">
      <Skeleton w={140} h={16} r={6} />
      <div className="flex items-center gap-2">
        <Skeleton w={70} h={28} r={8} />
        <Skeleton w={90} h={28} r={8} />
      </div>
    </div>
    <div className="divide-y divide-slate-100">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="p-3.5 flex items-center gap-3">
          <Skeleton w={28} h={28} r={9999} className="shrink-0" />
          <Skeleton w={i % 2 === 0 ? '28%' : '22%'} h={16} r={6} />
          <Skeleton w="18%" h={14} r={6} className="hidden sm:block" />
          <Skeleton w="14%" h={14} r={6} className="hidden md:block" />
          <div className="ml-auto flex items-center gap-2">
            <Skeleton w={55} h={22} r={9999} />
            <Skeleton w={26} h={26} r={6} />
          </div>
        </div>
      ))}
    </div>
  </div>
);

/** Squelette de page complet pour Suspense / lazy loading. */
export const PageLoader = ({ label = 'Chargement de la page...' }) => (
  <div className="min-h-[70vh] p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto space-y-6" aria-busy="true" aria-live="polite">
    <TopLoadingBar />
    {/* En-tête de page */}
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div className="space-y-2">
        <Skeleton w={220} h={28} r={8} />
        <Skeleton w={320} h={14} r={6} />
      </div>
      <div className="flex items-center gap-2.5">
        <Skeleton w={110} h={36} r={10} />
        <Skeleton w={130} h={36} r={10} />
      </div>
    </div>

    {/* Rangée de cartes KPI */}
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
      {[0, 1, 2, 3].map((i) => (
        <KpiSkeleton key={i} />
      ))}
    </div>

    {/* Section principale avec tableau / carte de contenu */}
    <TableSkeleton rows={6} />

    {label && (
      <div className="flex items-center justify-center gap-2 pt-2 text-xs text-slate-400 font-medium">
        <Spinner size={13} className="text-primary" />
        <span>{label}</span>
      </div>
    )}
  </div>
);

/** Chargement inline discret (spinner + texte). */
export const InlineLoader = ({ label, size = 16, className = '' }) => (
  <span
    className={`inline-flex items-center gap-2 text-xs font-medium text-slate-500 ${className}`}
    role="status"
    aria-live="polite"
  >
    <Spinner size={size} className="text-primary" />
    <span>{label}</span>
  </span>
);

/**
 * Écran d'amorçage plein écran haute fidélité (App Boot / Authentification / Changement d'école).
 * Badge lumineux de marque avec halo d'aurore, anneau orbital et barre de progression fluide.
 */
export const AppBootLoader = ({
  label = 'Connexion à votre espace EduCore...',
  sublabel = 'Chargement des paramètres et sécurité',
}) => (
  <div className="app-boot-container" role="status" aria-live="polite">
    <TopLoadingBar />
    <div className="app-boot-halo" />

    <div className="app-boot-card">
      <div className="app-boot-logo-wrapper">
        <div className="app-boot-orbit-track" />
        <div className="app-boot-orbit" />
        <img
          src={brandLogo}
          alt="EduCore"
          className="w-11 h-11 object-contain app-boot-logo-pulse"
        />
      </div>

      <div className="mt-4 text-center">
        <h2 className="text-base font-bold text-slate-800 tracking-tight">EduCore</h2>
        <p className="text-xs text-slate-500 font-medium mt-1 transition-opacity duration-300">
          {label}
        </p>
        {sublabel && (
          <p className="text-[11px] text-slate-400 mt-0.5">
            {sublabel}
          </p>
        )}
      </div>

      <div className="app-boot-progress-track">
        <div className="app-boot-progress-bar" />
      </div>
    </div>
  </div>
);
