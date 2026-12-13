import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, FileText, ArrowLeft, Building2, CheckCircle2 } from 'lucide-react';
import SwooshNavBar from '../../components/SwooshNavBar';
import LanguageSelector from '../../components/LanguageSelector';
import { useLanguagePreference } from '../../hooks/useLanguagePreference';
import logo from '../../assets/EduCore_Logo_Transparent.png';
import './LegalPages.css';

export default function Terms() {
  const { i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');
  const { languageCode, setLanguage } = useLanguagePreference();

  return (
    <div className="legal-page">
      <header className="legal-header">
        <div className="legal-header-inner">
          <Link to="/" className="legal-brand">
            <img src={logo} alt="EduCore" className="legal-logo" />
            <span className="legal-badge">SaaS</span>
          </Link>

          <div className="legal-header-actions">
            <LanguageSelector
              compact
              value={languageCode}
              onChange={setLanguage}
            />
            <Link to="/" className="legal-back-btn">
              <ArrowLeft size={16} />
              <span>{isEn ? 'Back to home' : 'Retour à l’accueil'}</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="legal-main">
        <div className="legal-container">
          <div className="legal-badge-pill">
            <FileText size={15} />
            <span>{isEn ? 'Legal Notice & Terms' : 'Cadre Contractuel'}</span>
          </div>

          <h1 className="legal-title">
            {isEn ? 'Terms of Service (ToS)' : 'Conditions Générales d’Utilisation (CGU)'}
          </h1>

          <p className="legal-updated">
            {isEn
              ? 'Last updated: November 2026 — Applicable to all client educational institutions.'
              : 'Dernière mise à jour : Novembre 2026 — En vigueur pour tout établissement scolaire client.'}
          </p>

          <div className="legal-card">
            {isEn ? (
              <div className="legal-content">
                <section>
                  <h2>1. Purpose of the Service</h2>
                  <p>
                    EduCore provides a comprehensive multi-tenant cloud-based Educational Resource Planning (ERP) platform designed for primary, secondary, and high schools (colleges, lycées, and private academies).
                    Services include student enrollment, attendance monitoring, grade calculation, official bilingual report card generation, tuition fee receipts, and accounting ledgers.
                  </p>
                </section>

                <section>
                  <h2>2. Data Ownership</h2>
                  <p>
                    <strong>The client institution retains 100% full and exclusive ownership of all school data</strong>, including student profiles, grades, parent phone numbers, academic records, and financial transactions.
                    EduCore acts strictly as a secure hosting and software processing provider. Under no circumstances will school data be sold, rented, or monetized for commercial advertising.
                  </p>
                </section>

                <section>
                  <h2>3. Subscription, Pricing & Billing</h2>
                  <p>
                    Access to EduCore is billed on a periodic subscription basis (1 month, 3 months, 6 months, 9 months, or 12 months annual plan).
                    Payments are collected in CFA Francs (XAF) via certified payment processors (NotchPay, Mobile Money MTN, Orange Money, or banking cards).
                    Subscriptions activate instantly upon transaction confirmation and are non-refundable after software provisioning.
                  </p>
                </section>

                <section>
                  <h2>4. Service Availability & Resilience</h2>
                  <p>
                    EduCore commits to a 99.5% service level availability target on core cloud infrastructure.
                    Offline capabilities (PWA local caching) are provided to allow schools to record attendance or consult rosters even during local internet disruptions.
                    EduCore cannot be held liable for local telecom operator outages or electrical power disruptions at the school premises.
                  </p>
                </section>

                <section>
                  <h2>5. School Responsibilities & Account Security</h2>
                  <p>
                    The school administrator is solely responsible for creating and distributing credentials (usernames and passwords) to authorized teachers and accountants.
                    All critical actions (such as receipt cancellation or student record archival) require admin password confirmation and are recorded permanently in the institution’s audit log.
                  </p>
                </section>

                <section>
                  <h2>6. Applicable Law & Jurisdiction</h2>
                  <p>
                    These terms are governed by the applicable commercial and telecommunication regulations of OHADA member states and national cybersecurity legislations.
                    Any dispute will be resolved amicably, or failing that, before the competent commercial jurisdictions.
                  </p>
                </section>
              </div>
            ) : (
              <div className="legal-content">
                <section>
                  <h2>1. Objet du Service</h2>
                  <p>
                    EduCore est une plateforme SaaS (Logiciel en tant que Service) d'administration et de gestion scolaire tout-en-un, conçue pour les écoles primaires, collèges, lycées et instituts d'enseignement privés et confessionnels.
                    Elle inclut la gestion des inscriptions, le suivi des présences, la saisie des notes, l’émission des bulletins officiels bilingues certifiés par QR code, la gestion des scolarités et la tenue du grand livre de caisse.
                  </p>
                </section>

                <section>
                  <h2>2. Propriété exclusive des données scolaires</h2>
                  <p>
                    <strong>L’établissement scolaire client conserve la pleine et entière propriété juridique et intellectuelle de toutes ses données</strong> (dossiers des élèves, notes, moyennes, coordonnées des parents, états financiers).
                    EduCore intervient exclusivement en tant qu’opérateur technique et hébergeur sécurisé. En aucun cas, les données scolaires ne font l’objet de vente, cession ou exploitation publicitaire.
                  </p>
                </section>

                <section>
                  <h2>3. Abonnements, Tarifs et Règlements</h2>
                  <p>
                    L’accès à la plateforme est souscrit sous forme d’abonnement périodique (1 mois, 3 mois, 6 mois, 9 mois ou annuel 12 mois).
                    Les règlements s’effectuent en Francs CFA (XAF) via notre passerelle de paiement agréée (NotchPay, MTN Mobile Money, Orange Money ou cartes bancaires).
                    L’activation du service est instantanée dès la validation de la transaction. Tout abonnement entamé n’est pas remboursable une fois le service ouvert.
                  </p>
                </section>

                <section>
                  <h2>4. Disponibilité du Service & Continuité Hors-Ligne</h2>
                  <p>
                    EduCore s’engage à assurer une disponibilité cible de 99,5 % sur son infrastructure cloud.
                    Une technologie de cache local (PWA) permet aux établissements de poursuivre la saisie et la consultation des listes même en cas de coupure temporaire de la connexion internet locale.
                    EduCore ne saurait être tenu responsable des pannes d’opérateurs télécoms ou des coupures d’électricité survenant dans l’enceinte de l’établissement.
                  </p>
                </section>

                <section>
                  <h2>5. Sécurité des Accès et Responsabilité de l’Établissement</h2>
                  <p>
                    La direction de l’établissement est responsable de la confidentialité des identifiants attribués à ses collaborateurs (enseignants, comptables, surveillants).
                    Toute opération critique (annulation de reçu de scolarité, modification sensible) requiert obligatoirement le mot de passe de l’administrateur et est consignée de manière inaltérable dans le journal d’audit interne.
                  </p>
                </section>

                <section>
                  <h2>6. Droit Applicable et Juridiction</h2>
                  <p>
                    Les présentes conditions générales sont régies par le droit des affaires OHADA et les dispositions législatives relatives aux transactions électroniques et à la cybersécurité.
                    Tout différend relatif à l’exécution des présentes sera soumis à un règlement amiable avant toute action devant les juridictions commerciales compétentes.
                  </p>
                </section>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
