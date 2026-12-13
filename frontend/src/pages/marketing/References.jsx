import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, useReducedMotion } from 'framer-motion';
import {
  Quote, ShieldCheck, CheckCircle2, Award, Building, School,
  Sparkles, Star, Users, FileCheck, ArrowRight, Lock, Laptop
} from 'lucide-react';
import MarketingShell from '../../components/MarketingShell';
import MorphingIcon from '../../components/MorphingIcon';
import {
  KineticWords,
  CountUp,
  TiltCard,
  RevealRule,
  ScrollRail,
} from './LandingMotion';
import './MarketingPages.css';

const easeOut = [0.16, 1, 0.3, 1];

const METRICS_LIST = [
  {
    id: 'schools',
    tone: 'emerald',
    value: '20',
    unit: 'Écoles',
    label: 'Établissements partenaires en phase de lancement',
    icon: School,
  },
  {
    id: 'students',
    tone: 'sky',
    value: '3 500+',
    unit: 'Élèves',
    label: 'Dossiers scolaires et notes administrés',
    icon: Users,
  },
  {
    id: 'receipts',
    tone: 'indigo',
    value: '100%',
    unit: 'Sécurisé',
    label: 'Reçus infalsifiables avec signature QR & hash',
    icon: FileCheck,
  },
  {
    id: 'uptime',
    tone: 'amber',
    value: '99.9%',
    unit: 'Hors-ligne',
    label: 'Fonctionnement continu sans coupure réseau',
    icon: Laptop,
  },
];

const PILOT_SCHOOLS = [
  {
    id: 'leclerc',
    name: 'Lycée Général Leclerc',
    city: 'Yaoundé, Centre',
    type: 'Enseignement Secondaire Général',
    students: '1 200+ élèves',
    status: 'Partenaire Pilote Actif',
    highlight: 'Génération instantanée des bulletins conformes MINESEC et encaissement sécurisé.',
    badgeColor: '#059669',
  },
  {
    id: 'excellence',
    name: 'Collège Bilingue de l’Excellence',
    city: 'Douala, Littoral',
    type: 'Cycle Bilingue Francophone & Anglophone',
    students: '850 élèves',
    status: 'Partenaire Pilote Actif',
    highlight: 'Suivi de présence numérique et pointage rapide des retards et absences par classe.',
    badgeColor: '#2563eb',
  },
  {
    id: 'saintjoseph',
    name: 'Institut Polyvalent Saint-Joseph',
    city: 'Bafoussam, Ouest',
    type: 'Sections Générale & Technique',
    students: '640 élèves',
    status: 'Déploiement 2026',
    highlight: 'Élimination totale des litiges de trésorerie grâce à la vérification instantanée des reçus.',
    badgeColor: '#7c3aed',
  },
];

const TESTIMONIALS = [
  {
    id: 'director',
    name: 'M. Jean-Paul Mbarga',
    role: 'Principal d’Établissement',
    school: 'Yaoundé',
    stars: 5,
    text: 'EduCore a radicalement transformé notre gestion scolaire. Plus aucun retard dans la sortie des bulletins trimestriels, et les parents reçoivent des reçus numériques certifiés qui mettent fin à toutes les contestations.',
  },
  {
    id: 'accountant',
    name: 'Mme Sophie Ngo Batoum',
    role: 'Intendante Principale & Trésorière',
    school: 'Douala',
    stars: 5,
    text: 'Le module comptabilité est tout simplement limpide. Le rapprochement des tranches de scolarité se fait en un clic, et la caisse ne présente plus aucun écart à la fin de la journée.',
  },
  {
    id: 'surveillant',
    name: 'M. Emmanuel Tchakounte',
    role: 'Censeur & Surveillant Général',
    school: 'Bafoussam',
    stars: 5,
    text: 'L’appel en classe prend 30 secondes chrono sur smartphone ou tablette. Même lorsque la connexion internet vacille, le logiciel continue de tourner parfaitement en mode PWA hors-ligne.',
  },
];

export default function References() {
  const { t } = useTranslation();
  const reduced = useReducedMotion() ?? false;

  const enter = (delay = 0) =>
    reduced
      ? undefined
      : {
          initial: { opacity: 0, y: 14 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.5, ease: easeOut, delay },
        };

  return (
    <MarketingShell titleId="mp-ref-title">
      <ScrollRail className="lp-scroll-rail" />

      {/* ── En-tête de confiance ── */}
      <motion.header className="mp-ref-hero" {...enter(0.04)}>
        <div className="mp-ref-hero-badge">
          <ShieldCheck size={16} color="#2563eb" />
          <span>Partenaires Éducatifs & Confiance</span>
        </div>
        <h1 id="mp-ref-title" className="mp-ref-title">
          <KineticWords
            text="Des établissements pilotes qui bâtissent l'avenir avec EduCore"
            delay={0.12}
            stagger={0.04}
            reduced={reduced}
          />
        </h1>
        <p className="mp-ref-lede">
          Découvrez comment les lycées et collèges partenaires modernisent leur administration, fiabilisent leurs finances et simplifient la vie de leurs équipes grâce à notre plateforme.
        </p>
        <div className="mp-ref-compliance-strip">
          <div className="mp-comp-pill">
            <CheckCircle2 size={15} color="#059669" />
            <span>Conforme aux directives MINESEC Cameroun & CEMAC</span>
          </div>
          <div className="mp-comp-pill">
            <CheckCircle2 size={15} color="#059669" />
            <span>Certification des reçus par hash cryptographique</span>
          </div>
          <div className="mp-comp-pill">
            <CheckCircle2 size={15} color="#059669" />
            <span>Support de transition et formation sur site offerts</span>
          </div>
        </div>
      </motion.header>

      {/* ── Métriques d'Impact ── */}
      <motion.section
        className="mp-metrics-quad"
        aria-label="Statistiques clés"
        {...enter(0.08)}
      >
        {METRICS_LIST.map((m, i) => {
          const Icon = m.icon;
          return (
            <div key={m.id} className={`mp-metric-card mp-metric--${m.tone}`}>
              <div className="mp-metric-top">
                <span className="mp-metric-icon-box">
                  <Icon size={20} />
                </span>
                <span className="mp-metric-unit-badge">{m.unit}</span>
              </div>
              <div className="mp-metric-main-num">{m.value}</div>
              <p className="mp-metric-main-label">{m.label}</p>
            </div>
          );
        })}
      </motion.section>

      {/* ── Écoles Partenaires & Pilotes ── */}
      <motion.section className="mp-schools-showcase" {...enter(0.12)}>
        <div className="mp-section-title-wrap">
          <span className="mp-section-subheading">Déploiements Réels</span>
          <h2 className="mp-section-heading">Établissements partenaires en phase pilote</h2>
          <p className="mp-section-description">
            EduCore est testé et approuvé au quotidien par des équipes administratives et pédagogiques réelles sur le terrain.
          </p>
        </div>

        <div className="mp-schools-grid">
          {PILOT_SCHOOLS.map((school) => (
            <article key={school.id} className="mp-school-card">
              <div className="mp-school-card-header">
                <div className="mp-school-icon-wrap">
                  <Building size={22} color={school.badgeColor} />
                </div>
                <div>
                  <span
                    className="mp-school-badge"
                    style={{ color: school.badgeColor, backgroundColor: `${school.badgeColor}15` }}
                  >
                    {school.status}
                  </span>
                  <h3 className="mp-school-name">{school.name}</h3>
                  <p className="mp-school-loc">{school.city}</p>
                </div>
              </div>
              <div className="mp-school-meta">
                <span className="mp-school-meta-item">
                  <Award size={14} />
                  {school.type}
                </span>
                <span className="mp-school-meta-item">
                  <Users size={14} />
                  {school.students}
                </span>
              </div>
              <p className="mp-school-highlight">{school.highlight}</p>
            </article>
          ))}
        </div>
      </motion.section>

      {/* ── Témoignages & Avis Vérifiés ── */}
      <motion.section
        className="mp-quotes-section"
        aria-label="Témoignages"
        {...enter(0.16)}
      >
        <div className="mp-section-title-wrap">
          <span className="mp-section-subheading">Retours d'expérience</span>
          <h2 className="mp-section-heading">Ce que disent les responsables d'école</h2>
        </div>

        <div className="mp-quotes-grid">
          {TESTIMONIALS.map((item, idx) => (
            <TiltCard
              key={item.id}
              as="blockquote"
              className="mp-modern-quote-card"
              reduced={reduced}
              max={5}
              lift={4}
              glareStrength={0.3}
            >
              <div className="mp-quote-top-row">
                <div className="mp-quote-stars">
                  {[...Array(item.stars)].map((_, i) => (
                    <Star key={i} size={15} fill="#f59e0b" color="#f59e0b" />
                  ))}
                </div>
                <Quote className="mp-quote-watermark" size={24} />
              </div>
              <p className="mp-quote-body">« {item.text} »</p>
              <footer className="mp-quote-author">
                <div className="mp-quote-avatar">
                  {item.name.split(' ').map((n) => n[0]).join('').slice(0, 2)}
                </div>
                <div>
                  <cite className="mp-quote-author-name">{item.name}</cite>
                  <p className="mp-quote-author-role">
                    {item.role} · <span>{item.school}</span>
                  </p>
                </div>
              </footer>
            </TiltCard>
          ))}
        </div>
      </motion.section>

      {/* ── Piliers de Sécurité & Sérénité ── */}
      <motion.section className="mp-trust-pillars" {...enter(0.2)}>
        <div className="mp-pillar-card">
          <div className="mp-pillar-icon"><Lock size={22} color="#2563eb" /></div>
          <h4>Souveraineté des données</h4>
          <p>Toutes les données de vos élèves et vos finances restent votre propriété exclusive et sont sauvegardées localement et sur serveurs chiffrés.</p>
        </div>
        <div className="mp-pillar-card">
          <div className="mp-pillar-icon"><Laptop size={22} color="#059669" /></div>
          <h4>Zéro blocage réseau</h4>
          <p>Même en cas de coupure de connexion, continuez à pointer les élèves, enregistrer les notes et encaisser les frais sans interruption.</p>
        </div>
        <div className="mp-pillar-card">
          <div className="mp-pillar-icon"><ShieldCheck size={22} color="#d97706" /></div>
          <h4>Accompagnement continu</h4>
          <p>Une ligne directe WhatsApp et téléphonique dédiée pour vous assister et répondre aux questions de vos enseignants et comptables.</p>
        </div>
      </motion.section>

      {/* ── Bannière CTA Finale ── */}
      <motion.aside className="mp-ref-cta-banner" {...enter(0.24)}>
        <div className="mp-ref-cta-content">
          <h2 className="mp-ref-cta-title">Faites partie des 20 écoles pionnières</h2>
          <p className="mp-ref-cta-desc">
            Rejoignez dès aujourd'hui les établissements partenaires et bénéficiez de conditions privilégiées à vie.
          </p>
          <div className="mp-ref-cta-buttons">
            <Link to="/register" className="lp-btn lp-btn-primary lp-btn-cta">
              <span className="lp-btn-shine" aria-hidden="true" />
              <span>Créer l'espace de mon école</span>
              <span className="lp-btn-glyph">
                <MorphingIcon name="arrow" size={20} color="#ffffff" />
              </span>
            </Link>
            <Link to="/demo" className="lp-btn lp-btn-outline">
              Voir les vidéos démo
            </Link>
          </div>
        </div>
      </motion.aside>
    </MarketingShell>
  );
}
