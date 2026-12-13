import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, Lock, ArrowLeft, Database, UserCheck, KeyRound } from 'lucide-react';
import LanguageSelector from '../../components/LanguageSelector';
import { useLanguagePreference } from '../../hooks/useLanguagePreference';
import logo from '../../assets/EduCore_Logo_Transparent.png';
import './LegalPages.css';

export default function Privacy() {
  const { i18n } = useTranslation();
  const isEn = i18n.language?.startsWith('en');
  const { languageCode, setLanguage } = useLanguagePreference();

  return (
    <div className="legal-page">
      <header className="legal-header">
        <div className="legal-header-inner">
          <Link to="/" className="legal-brand">
            <img src={logo} alt="EduCore" className="legal-logo" />
            <span className="legal-badge">Security</span>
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
            <ShieldCheck size={15} />
            <span>{isEn ? 'Data Privacy & Protection' : 'Protection des Données & RGPD'}</span>
          </div>

          <h1 className="legal-title">
            {isEn ? 'Privacy Policy & Student Data Protection' : 'Politique de Confidentialité & Données Scolaires'}
          </h1>

          <p className="legal-updated">
            {isEn
              ? 'Commitment to student privacy, financial security, and compliance with personal data regulations.'
              : 'Engagement formel pour la protection des données des élèves, la sécurité financière et la conformité légale.'}
          </p>

          <div className="legal-card">
            {isEn ? (
              <div className="legal-content">
                <section>
                  <h2>1. Protection of Minor & Student Data</h2>
                  <p>
                    Because school institutions manage sensitive personal information belonging to minor students (identity, photos, grades, conduct, parental contacts),
                    EduCore applies the highest data protection standards:
                  </p>
                  <ul>
                    <li>Student data is strictly partitioned per school (multi-tenant tenant isolation with JWT authentication).</li>
                    <li>No student personal data is ever indexed by public search engines or shared with external advertising entities.</li>
                    <li>Parent contacts and financial statements are strictly restricted to authorized school personnel.</li>
                  </ul>
                </section>

                <section>
                  <h2>2. Data Encryption & Tamper-Proof Cryptography</h2>
                  <p>
                    All communications are encrypted in transit via Transport Layer Security (TLS 1.3 / HTTPS).
                    In addition, official student receipts and fee transactions utilize cryptographic hashing (SHA-256) and RSA digital signatures,
                    guaranteeing that grades and tuition receipts cannot be retroactively falsified.
                  </p>
                </section>

                <section>
                  <h2>3. Purposes of Data Processing</h2>
                  <p>Information processed by EduCore is strictly intended for:</p>
                  <ul>
                    <li>Student enrollment, class rosters, and academic attendance.</li>
                    <li>Automatic computation of term averages, rankings, and generation of bilingual report cards.</li>
                    <li>Official tuition fee receipt printing and cash reconciliation.</li>
                    <li>Audit logging of administrative operations to prevent internal fraud.</li>
                  </ul>
                </section>

                <section>
                  <h2>4. Data Retention & School Archiving</h2>
                  <p>
                    School records are preserved throughout the active subscription and archived across successive academic years.
                    Schools maintain the ability to export their entire student database and grade history in Excel (.xlsx) or PDF formats at any time.
                  </p>
                </section>

                <section>
                  <h2>5. Rights of Rectification & Erasure</h2>
                  <p>
                    In accordance with applicable privacy regulations, parents and legal guardians may exercise their right to inspect and rectify student information directly through the administration of their enrolled school.
                  </p>
                </section>

                <section>
                  <h2>6. Contact Data Protection Officer (DPO)</h2>
                  <p>
                    For any questions regarding personal data protection, audit inquiries, or compliance, contact our security team at{' '}
                    <a href="mailto:privacy@educore.com">privacy@educore.com</a> or via our official WhatsApp Support channel.
                  </p>
                </section>
              </div>
            ) : (
              <div className="legal-content">
                <section>
                  <h2>1. Protection stricte des données des élèves mineurs</h2>
                  <p>
                    Consciente de la sensibilité extrême des données relatives aux élèves mineurs (identités, photos, relevés de notes, appréciations disciplinaires et contacts familiaux),
                    la plateforme EduCore applique des mesures de sécurité renforcées :
                  </p>
                  <ul>
                    <li>Cloisonnement étanche des données de chaque établissement (isolation multi-tenant stricte par jeton JWT).</li>
                    <li>Aucune donnée d'élève n'est indexée par les moteurs de recherche ni cédée à des tiers.</li>
                    <li>L'accès aux coordonnées des parents et aux dossiers scolaires est strictement restreint au personnel habilité par la direction.</li>
                  </ul>
                </section>

                <section>
                  <h2>2. Chiffrement et Authenticité Cryptographique</h2>
                  <p>
                    L’ensemble des échanges est chiffré de bout en bout via le protocole TLS 1.3 (HTTPS).
                    Les reçus financiers et certificats d'excellence bénéficient en outre d'un scellement cryptographique (hachage SHA-256 et signature numérique RSA avec QR code infalsifiable),
                    empêchant toute altération rétroactive ou falsification de document.
                  </p>
                </section>

                <section>
                  <h2>3. Finalités exclusives des traitements</h2>
                  <p>Les données collectées au sein d’EduCore servent exclusivement à :</p>
                  <ul>
                    <li>La gestion administrative des inscriptions et de la vie scolaire (présences, retards, sanctions).</li>
                    <li>Le calcul automatisé des moyennes, rangs et l'impression des bulletins de notes bilingues.</li>
                    <li>L’édition des reçus de frais de scolarité et le suivi de la trésorerie scolaire.</li>
                    <li>La traçabilité des opérations sensibles via le journal d'audit interne anti-fraude.</li>
                  </ul>
                </section>

                <section>
                  <h2>4. Durée de conservation & Récupération des données</h2>
                  <p>
                    Les dossiers scolaires sont conservés pendant toute la durée de la souscription et archivés d'une année scolaire à l'autre.
                    Chaque établissement scolaire peut exporter à tout moment l'intégralité de ses bases d'élèves, de notes et de comptabilité aux formats standards Excel (.xlsx) et PDF.
                  </p>
                </section>

                <section>
                  <h2>5. Droits d’accès, de rectification et d’effacement</h2>
                  <p>
                    Conformément aux lois sur la protection des données personnelles, les parents et tuteurs légaux disposent d'un droit d'accès et de rectification des données de leurs enfants,
                    qu'ils peuvent exercer directement auprès du secrétariat de leur établissement scolaire.
                  </p>
                </section>

                <section>
                  <h2>6. Contact Délégué à la Protection des Données (DPO)</h2>
                  <p>
                    Pour toute question relative à la confidentialité, aux audits de sécurité ou à l'exercice de vos droits, vous pouvez contacter notre équipe à l'adresse{' '}
                    <a href="mailto:privacy@educore.com">privacy@educore.com</a> ou directement via notre assistance officielle WhatsApp.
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
