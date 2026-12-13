#!/usr/bin/env python3
"""
Construit marketing/educore_whatsapp_90s.html :
Vidéo Motion Design 90s (1920x1080, 60fps, renderAt(t) déterministe),
100% autonome (aucun CDN externe), avec logo EduCore + 2 QR codes réels embarqués,
musique ../music2_hope.mp3 synchronisée, voix-off française Web Speech API activable,
sous-titres synchronisés et mode enregistrement OBS plein écran.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MKT = ROOT / 'marketing'
ASSETS = json.loads((MKT / '_assets_b64.json').read_text())

HTML = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>EduCore — Vidéo Présentation WhatsApp (90s · 1080p)</title>
<style>
  :root {
    --navy-deep: #07122B;
    --navy: #0F214D;
    --blue: #1B4FD8;
    --blue-bright: #3B82F6;
    --emerald: #10B981;
    --emerald-bright: #34D399;
    --gold: #F59E0B;
    --gold-bright: #FBBF24;
    --rose: #EF4444;
    --white: #FFFFFF;
    --slate: #94A3B8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%;
    background: #030816;
    color: var(--white);
    font-family: 'Inter', 'Noto Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
    overflow: hidden;
    user-select: none;
  }

  /* Viewport 16:9 centré & responsive (exactement 1920x1080 interne) */
  #stage-wrap {
    position: fixed; inset: 0;
    display: flex; align-items: center; justify-content: center;
    background: #020612;
  }
  #stage {
    position: relative;
    width: 1920px; height: 1080px;
    background: radial-gradient(circle at 75% 22%, #132C66 0%, #07122B 58%, #040B1B 100%);
    overflow: hidden;
    transform-origin: center center;
    box-shadow: 0 30px 90px rgba(0,0,0,0.75);
  }

  /* Fond particules Canvas */
  #bg-canvas {
    position: absolute; inset: 0;
    width: 1920px; height: 1080px;
    pointer-events: none;
  }

  /* Lueurs ambiantes */
  .glow {
    position: absolute; border-radius: 50%; filter: blur(110px); pointer-events: none; opacity: 0.28;
  }
  .glow-blue { width: 760px; height: 760px; background: var(--blue); top: -180px; right: -140px; }
  .glow-emerald { width: 620px; height: 620px; background: var(--emerald); bottom: -200px; left: -120px; opacity: 0.18; }
  .glow-gold { width: 520px; height: 520px; background: var(--gold); top: 340px; left: 720px; opacity: 0.10; }

  /* Filigrane logo discret en haut à gauche sur les chapitres */
  #corner-brand {
    position: absolute; top: 38px; left: 56px; z-index: 40;
    display: flex; align-items: center; gap: 16px;
    background: rgba(255,255,255,0.96);
    padding: 10px 22px 10px 16px;
    border-radius: 16px;
    box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    border-left: 5px solid var(--emerald);
    opacity: 0;
  }
  #corner-brand img { height: 40px; width: auto; display: block; }

  #chapter-pill {
    position: absolute; top: 44px; right: 56px; z-index: 40;
    padding: 12px 26px; border-radius: 999px;
    background: rgba(16, 185, 129, 0.16);
    border: 1.5px solid rgba(52, 211, 153, 0.55);
    color: var(--emerald-bright);
    font-size: 20px; font-weight: 800; letter-spacing: 1.6px; text-transform: uppercase;
    opacity: 0;
  }

  /* Scènes superposées (contrôlées 100% par renderAt(t)) */
  .scene {
    position: absolute; inset: 0;
    display: flex; align-items: center; justify-content: center;
    opacity: 0; pointer-events: none;
    padding: 110px 80px 140px;
  }

  /* ── INTRO (0..11s) ── */
  .intro-box { text-align: center; max-width: 1460px; }
  .intro-logo-card {
    display: inline-flex; align-items: center; justify-content: center;
    background: #FFFFFF; padding: 28px 54px; border-radius: 28px;
    box-shadow: 0 28px 70px rgba(27, 79, 216, 0.45);
    border-left: 10px solid var(--blue);
    margin-bottom: 42px;
  }
  .intro-logo-card img { height: 96px; width: auto; }
  .intro-headline {
    font-size: 74px; font-weight: 900; line-height: 1.12; letter-spacing: -1.5px;
    margin-bottom: 22px;
  }
  .intro-headline .em { color: var(--emerald-bright); }
  .intro-sub {
    font-size: 32px; color: #CBD5E1; font-weight: 500; margin-bottom: 54px;
  }
  .kpi-row { display: flex; justify-content: center; gap: 36px; }
  .kpi-chip {
    background: rgba(255,255,255,0.07);
    border: 1.5px solid rgba(255,255,255,0.16);
    border-radius: 22px; padding: 24px 44px; min-width: 310px;
    backdrop-filter: blur(12px);
  }
  .kpi-val { font-size: 54px; font-weight: 900; color: var(--gold-bright); line-height: 1.1; }
  .kpi-lbl { font-size: 20px; color: #CBD5E1; font-weight: 600; margin-top: 8px; text-transform: uppercase; letter-spacing: 1px; }

  /* ── Mise en page 2 colonnes pour les chapitres ── */
  .split {
    width: 100%; max-width: 1720px;
    display: grid; grid-template-columns: 0.92fr 1.18fr; gap: 64px; align-items: center;
  }
  .ch-tag {
    display: inline-block; padding: 8px 20px; border-radius: 999px;
    background: rgba(245, 158, 11, 0.16); border: 1px solid rgba(245, 158, 11, 0.5);
    color: var(--gold-bright); font-size: 19px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase;
    margin-bottom: 22px;
  }
  .ch-title { font-size: 62px; font-weight: 900; line-height: 1.1; letter-spacing: -1px; margin-bottom: 24px; }
  .ch-title .hl { color: var(--emerald-bright); }
  .ch-title .gold { color: var(--gold-bright); }
  .ch-desc { font-size: 27px; color: #CBD5E1; line-height: 1.48; margin-bottom: 30px; }
  .bullet-list { list-style: none; display: flex; flex-direction: column; gap: 16px; }
  .bullet-list li {
    display: flex; align-items: center; gap: 16px;
    font-size: 24px; font-weight: 600; color: #F1F5F9;
  }
  .dot {
    width: 14px; height: 14px; border-radius: 50%; background: var(--emerald); flex-shrink: 0;
    box-shadow: 0 0 14px rgba(16,185,129,0.7);
  }

  /* ── Fausses interfaces EduCore en pur HTML/CSS ── */
  .mockup {
    background: #F8FAFC; color: #0F172A;
    border-radius: 26px; overflow: hidden;
    box-shadow: 0 36px 90px rgba(0,0,0,0.55), 0 0 0 1px rgba(255,255,255,0.18);
  }
  .mockup-bar {
    height: 46px; background: #0F172A; display: flex; align-items: center; padding: 0 20px; gap: 10px;
  }
  .m-dot { width: 12px; height: 12px; border-radius: 50%; }
  .m-url {
    margin-left: 16px; background: rgba(255,255,255,0.1); color: #CBD5E1;
    font-size: 14px; padding: 5px 18px; border-radius: 999px; font-weight: 600;
  }
  .mockup-body { padding: 28px; }

  /* Dashboard UI */
  .dash-kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 22px; }
  .dash-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 18px 20px;
  }
  .dash-card .l { font-size: 14px; color: #64748B; font-weight: 700; text-transform: uppercase; }
  .dash-card .v { font-size: 36px; font-weight: 900; color: #0F172A; margin-top: 6px; }
  .dash-card .t { font-size: 14px; color: #059669; font-weight: 700; margin-top: 4px; }
  .dash-bottom { display: grid; grid-template-columns: 1.35fr 0.85fr; gap: 18px; }
  .chart-box {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 18px 20px;
  }
  .chart-bars {
    display: flex; align-items: flex-end; gap: 14px; height: 180px; padding-top: 16px;
  }
  .c-bar {
    flex: 1; border-radius: 10px 10px 4px 4px;
    background: linear-gradient(180deg, #2563EB 0%, #1B4FD8 100%);
    transform-origin: bottom;
  }
  .qr-verify-box {
    background: #0F172A; color: #FFFFFF; border-radius: 16px; padding: 18px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    position: relative; overflow: hidden;
  }
  .qr-scan-frame {
    position: relative; width: 132px; height: 132px; background: #FFF; padding: 8px; border-radius: 12px;
  }
  .qr-scan-frame img { width: 100%; height: 100%; display: block; }
  #scan-laser {
    position: absolute; left: 4px; right: 4px; height: 4px;
    background: #10B981; box-shadow: 0 0 16px #34D399, 0 0 6px #FFFFFF;
    border-radius: 4px; top: 10px;
  }
  .verify-badge {
    margin-top: 12px; padding: 6px 14px; border-radius: 999px;
    background: rgba(16,185,129,0.2); border: 1px solid #34D399;
    color: #34D399; font-size: 14px; font-weight: 800;
  }

  /* Vie scolaire UI */
  .class-pills { display: flex; gap: 12px; margin-bottom: 18px; flex-wrap: wrap; }
  .class-pill {
    padding: 10px 18px; border-radius: 12px; background: #EFF6FF; border: 1.5px solid #BFDBFE;
    color: #1E40AF; font-size: 16px; font-weight: 800;
  }
  .class-pill.active { background: #1B4FD8; color: #FFF; border-color: #1B4FD8; }
  .att-head {
    display: flex; justify-content: space-between; align-items: center;
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px 18px; margin-bottom: 14px;
  }
  .att-rows { display: flex; flex-direction: column; gap: 10px; }
  .att-row {
    display: flex; justify-content: space-between; align-items: center;
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 13px 18px;
  }
  .att-name { font-size: 18px; font-weight: 800; color: #0F172A; }
  .att-mat { font-size: 13px; color: #64748B; font-family: monospace; }
  .att-badge {
    padding: 7px 18px; border-radius: 999px; font-size: 15px; font-weight: 800;
  }
  .att-badge.ok { background: #DCFCE7; color: #166534; }
  .att-badge.abs { background: #FEE2E2; color: #991B1B; }

  /* Pédagogie UI */
  .ped-grid { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 18px; }
  .tt-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 12px; }
  .tt-slot {
    border-radius: 12px; padding: 12px; font-size: 14px; font-weight: 800;
    background: #EFF6FF; color: #1E3A8A; border-left: 4px solid #1B4FD8;
  }
  .tt-slot.conflict { background: #FEF2F2; color: #991B1B; border-left-color: #EF4444; }
  .tt-slot.resolved { background: #ECFDF5; color: #065F46; border-left-color: #10B981; }
  .honor-mini {
    background: #FFFDF5; border: 3px solid #D97706; border-radius: 16px; padding: 20px;
    text-align: center; box-shadow: inset 0 0 0 4px #FFFDF5, inset 0 0 0 6px #1B4FD8;
  }
  .honor-mini .h-t { font-size: 20px; font-weight: 900; color: #0F214D; letter-spacing: 1px; margin-top: 8px; }
  .honor-mini .h-n { font-size: 24px; font-weight: 900; color: #1B4FD8; margin: 10px 0 6px; font-style: italic; }
  .honor-mini .h-m {
    display: inline-block; padding: 6px 16px; border-radius: 999px;
    background: #FEF3C7; color: #92400E; font-weight: 800; font-size: 15px; margin-top: 8px;
  }

  /* Finances & Hors-Ligne UI */
  .fin-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }
  .fin-card { background: #FFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 18px; }
  .prog-track { height: 14px; background: #E2E8F0; border-radius: 999px; overflow: hidden; margin-top: 10px; }
  .prog-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #1B4FD8, #10B981); }
  .offline-banner {
    background: linear-gradient(135deg, #064E3B, #047857); color: #FFF;
    border-radius: 16px; padding: 18px 22px;
    display: flex; align-items: center; justify-content: space-between;
  }

  /* ── CHAPITRE 5 : OFFRE CHOC (66..78s) ── */
  .offer-wrap { width: 100%; max-width: 1620px; text-align: center; }
  .offer-big { font-size: 72px; font-weight: 900; line-height: 1.1; margin-bottom: 16px; }
  .offer-big .gold { color: var(--gold-bright); }
  .offer-sub { font-size: 28px; color: #CBD5E1; margin-bottom: 44px; }
  .price-grid { display: grid; grid-template-columns: 1.15fr 1fr 1fr; gap: 28px; align-items: stretch; }
  .p-card {
    background: rgba(255,255,255,0.07); border: 1.5px solid rgba(255,255,255,0.18);
    border-radius: 26px; padding: 34px 28px; text-align: left;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .p-card.gold-card {
    background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%);
    color: #07122B; border: none;
    box-shadow: 0 28px 70px rgba(245, 158, 11, 0.35);
  }
  .p-badge {
    display: inline-block; padding: 6px 14px; border-radius: 999px; font-size: 15px; font-weight: 800;
    background: rgba(7,18,43,0.14); margin-bottom: 16px; text-transform: uppercase; letter-spacing: 1px;
  }
  .p-price { font-size: 54px; font-weight: 900; line-height: 1.05; }
  .p-note { font-size: 20px; font-weight: 700; margin-top: 12px; opacity: 0.9; }

  /* ── OUTRO CTA (78..90s) ── */
  .outro-wrap { width: 100%; max-width: 1580px; text-align: center; }
  .outro-title { font-size: 66px; font-weight: 900; margin-bottom: 14px; }
  .outro-sub { font-size: 28px; color: var(--emerald-bright); font-weight: 700; margin-bottom: 36px; }
  .qr-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 36px; max-width: 1180px; margin: 0 auto 34px; }
  .qr-card {
    background: #FFFFFF; color: #0F172A; border-radius: 24px; padding: 24px 28px;
    display: flex; align-items: center; gap: 26px; text-align: left;
    box-shadow: 0 24px 60px rgba(0,0,0,0.45);
  }
  .qr-card img { width: 170px; height: 170px; border-radius: 12px; flex-shrink: 0; }
  .qr-card h3 { font-size: 26px; font-weight: 900; margin-bottom: 8px; }
  .qr-card p { font-size: 19px; color: #475569; line-height: 1.4; }
  .contact-strip {
    display: inline-flex; align-items: center; gap: 36px;
    background: rgba(255,255,255,0.10); border: 1.5px solid rgba(255,255,255,0.22);
    border-radius: 999px; padding: 16px 42px; font-size: 24px; font-weight: 800;
  }

  /* ── Barre de sous-titres & progression chapitre (intégrée à la vidéo) ── */
  #subtitle-bar {
    position: absolute; left: 80px; right: 80px; bottom: 48px; z-index: 45;
    display: flex; flex-direction: column; align-items: center; gap: 14px;
    pointer-events: none;
  }
  #subtitle-text {
    background: rgba(4, 11, 27, 0.82);
    border: 1px solid rgba(255,255,255,0.16);
    padding: 12px 28px; border-radius: 14px;
    font-size: 23px; font-weight: 600; color: #F8FAFC;
    max-width: 1460px; text-align: center;
    backdrop-filter: blur(8px);
  }
  #video-progress-wrap {
    width: 100%; height: 6px; background: rgba(255,255,255,0.15); border-radius: 999px; overflow: hidden;
  }
  #video-progress-fill {
    height: 100%; width: 0%;
    background: linear-gradient(90deg, var(--blue-bright), var(--emerald-bright), var(--gold-bright));
  }

  /* ── HUD Contrôles (caché automatiquement en mode OBS / enregistrement) ── */
  #hud {
    position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%); z-index: 999;
    display: flex; align-items: center; gap: 10px; flex-wrap: wrap; justify-content: center;
    background: rgba(7, 18, 43, 0.92); border: 1px solid rgba(255,255,255,0.2);
    padding: 10px 18px; border-radius: 16px; backdrop-filter: blur(12px);
    box-shadow: 0 12px 35px rgba(0,0,0,0.6);
  }
  body.obs-mode #hud { opacity: 0; pointer-events: none; }
  .hud-btn {
    background: #1E293B; color: #FFF; border: 1px solid rgba(255,255,255,0.16);
    padding: 7px 14px; border-radius: 10px; font-size: 13px; font-weight: 700; cursor: pointer;
    transition: all 0.15s;
  }
  .hud-btn:hover { background: #334155; }
  .hud-btn.primary { background: var(--blue); border-color: var(--blue-bright); }
  .hud-btn.active { background: var(--emerald); border-color: var(--emerald-bright); color: #04120C; }
  #scrubber { width: 220px; accent-color: var(--emerald); cursor: pointer; }
  #time-readout { font-family: monospace; font-size: 13px; font-weight: 700; color: #CBD5E1; min-width: 88px; text-align: center; }
</style>
</head>
<body>
<div id="stage-wrap">
  <div id="stage">
    <canvas id="bg-canvas" width="1920" height="1080"></canvas>
    <div class="glow glow-blue"></div>
    <div class="glow glow-emerald"></div>
    <div class="glow glow-gold"></div>

    <!-- Header permanent hors Intro -->
    <div id="corner-brand"><img src="__LOGO_B64__" alt="EduCore" /></div>
    <div id="chapter-pill">CHAPITRE</div>

    <!-- SCÈNE 0 : INTRO (0 - 11s) -->
    <section class="scene" id="scene-0">
      <div class="intro-box">
        <div class="intro-logo-card" id="s0-logo"><img src="__LOGO_B64__" alt="EduCore" /></div>
        <h1 class="intro-headline" id="s0-title">Toute votre école,<br /><span class="em">dans une seule plateforme.</span></h1>
        <p class="intro-sub" id="s0-sub">Gestion scolaire moderne pour écoles Francophones, Anglophones &amp; Bilingues</p>
        <div class="kpi-row" id="s0-kpis">
          <div class="kpi-chip"><div class="kpi-val" id="kpi-mod">0</div><div class="kpi-lbl">Modules intégrés</div></div>
          <div class="kpi-chip"><div class="kpi-val">Illimité</div><div class="kpi-lbl">Nombre d'élèves</div></div>
          <div class="kpi-chip"><div class="kpi-val">0 Papier</div><div class="kpi-lbl">100% Automatisé</div></div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 1 : PILOTAGE & SÉCURITÉ (11 - 24s) -->
    <section class="scene" id="scene-1">
      <div class="split">
        <div>
          <span class="ch-tag">Chapitre 1 · Pilotage</span>
          <h2 class="ch-title">Pilotez votre école <span class="hl">en temps réel</span></h2>
          <p class="ch-desc">Visualisez vos effectifs, vos encaissements et la présence quotidienne en un coup d'œil.</p>
          <ul class="bullet-list">
            <li><span class="dot"></span>Tableau de bord direction instantané</li>
            <li><span class="dot"></span>Archives scolaires sécurisées multi-années</li>
            <li><span class="dot"></span>Reçus officiels vérifiables par QR Code anti-fraude</li>
          </ul>
        </div>
        <div class="mockup">
          <div class="mockup-bar">
            <span class="m-dot" style="background:#EF4444"></span>
            <span class="m-dot" style="background:#F59E0B"></span>
            <span class="m-dot" style="background:#10B981"></span>
            <span class="m-url">myeducoreapp.com/dashboard</span>
          </div>
          <div class="mockup-body">
            <div class="dash-kpis">
              <div class="dash-card"><div class="l">Élèves inscrits</div><div class="v" id="d-students">0</div><div class="t">+18% cette rentrée</div></div>
              <div class="dash-card"><div class="l">Présence du jour</div><div class="v" id="d-att">0%</div><div class="t">Suivi par matière</div></div>
              <div class="dash-card"><div class="l">Recettes du mois</div><div class="v" id="d-rev" style="color:#1B4FD8">0 M</div><div class="t">FCFA encaissés</div></div>
            </div>
            <div class="dash-bottom">
              <div class="chart-box">
                <div style="font-size:15px;font-weight:800;color:#0F172A">Évolution des encaissements</div>
                <div class="chart-bars">
                  <div class="c-bar" id="bar-0" style="height:45%"></div>
                  <div class="c-bar" id="bar-1" style="height:68%"></div>
                  <div class="c-bar" id="bar-2" style="height:56%"></div>
                  <div class="c-bar" id="bar-3" style="height:82%"></div>
                  <div class="c-bar" id="bar-4" style="height:95%;background:linear-gradient(180deg,#10B981,#059669)"></div>
                </div>
              </div>
              <div class="qr-verify-box">
                <div style="font-size:13px;font-weight:800;color:#94A3B8;margin-bottom:10px">VÉRIFICATION REÇU QR</div>
                <div class="qr-scan-frame">
                  <img src="__QR_WEB_B64__" alt="QR" />
                  <div id="scan-laser"></div>
                </div>
                <div class="verify-badge" id="verify-status">✓ Document authentifié</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 2 : VIE SCOLAIRE (24 - 38s) -->
    <section class="scene" id="scene-2">
      <div class="split">
        <div>
          <span class="ch-tag">Chapitre 2 · Vie Scolaire</span>
          <h2 class="ch-title">Élèves, classes &amp; <span class="hl">présences par matière</span></h2>
          <p class="ch-desc">Un suivi précis de chaque élève, de son inscription jusqu'au passage en classe supérieure.</p>
          <ul class="bullet-list">
            <li><span class="dot"></span>Systèmes Francophone, Anglophone &amp; Bilingue</li>
            <li><span class="dot"></span>Appel par classe, matière &amp; durée (1h à 4h)</li>
            <li><span class="dot"></span>Cumul automatique des heures d'absence sur le bulletin</li>
          </ul>
        </div>
        <div class="mockup">
          <div class="mockup-bar">
            <span class="m-dot" style="background:#EF4444"></span>
            <span class="m-dot" style="background:#F59E0B"></span>
            <span class="m-dot" style="background:#10B981"></span>
            <span class="m-url">myeducoreapp.com/attendance</span>
          </div>
          <div class="mockup-body">
            <div class="class-pills">
              <span class="class-pill">6ème A</span>
              <span class="class-pill active">3ème ALL · Maths (2h)</span>
              <span class="class-pill">F4 Science</span>
              <span class="class-pill">Terminale C</span>
            </div>
            <div class="att-head">
              <div><strong style="font-size:18px">Feuille d'appel — Mathématiques</strong><div style="font-size:14px;color:#64748B">Durée : 2 heures · Cumul bulletin activé</div></div>
              <span style="padding:8px 16px;border-radius:10px;background:#DBEAFE;color:#1E40AF;font-weight:800;font-size:15px" id="att-rate-pill">Taux : 100%</span>
            </div>
            <div class="att-rows">
              <div class="att-row"><div><div class="att-name">Abega Julie</div><div class="att-mat">EDU-26-0142</div></div><span class="att-badge ok">✓ Présent</span></div>
              <div class="att-row"><div><div class="att-name">Bella Paul</div><div class="att-mat">EDU-26-0151</div></div><span class="att-badge abs" id="att-toggle-1">✕ Absent (2h)</span></div>
              <div class="att-row"><div><div class="att-name">Ekongolo Claire</div><div class="att-mat">EDU-26-0152</div></div><span class="att-badge ok">✓ Présent</span></div>
              <div class="att-row"><div><div class="att-name">Njike Laurent</div><div class="att-mat">EDU-26-0146</div></div><span class="att-badge ok">✓ Présent</span></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 3 : PÉDAGOGIE & EXAMENS (38 - 52s) -->
    <section class="scene" id="scene-3">
      <div class="split">
        <div>
          <span class="ch-tag">Chapitre 3 · Pédagogie</span>
          <h2 class="ch-title">Bulletins &amp; examens <span class="gold">en 1 clic</span></h2>
          <p class="ch-desc">Saisissez les notes par séquence et laissez EduCore calculer moyennes, rangs et mentions.</p>
          <ul class="bullet-list">
            <li><span class="dot"></span>Emplois du temps avec détection automatique de conflits</li>
            <li><span class="dot"></span>Bulletins PDF professionnels signés &amp; archivés</li>
            <li><span class="dot"></span>4 modèles de Tableaux d'honneur personnalisés</li>
          </ul>
        </div>
        <div class="mockup">
          <div class="mockup-bar">
            <span class="m-dot" style="background:#EF4444"></span>
            <span class="m-dot" style="background:#F59E0B"></span>
            <span class="m-dot" style="background:#10B981"></span>
            <span class="m-url">myeducoreapp.com/academics/honor-roll</span>
          </div>
          <div class="mockup-body">
            <div class="ped-grid">
              <div>
                <div style="font-size:17px;font-weight:900;color:#0F172A">Emploi du temps — Auto-vérifié</div>
                <div class="tt-grid">
                  <div class="tt-slot">Lun 08h<br />Maths</div>
                  <div class="tt-slot">Mar 10h<br />Physique</div>
                  <div class="tt-slot conflict" id="tt-conflict-slot">Mer 08h<br />Conflit !</div>
                  <div class="tt-slot">Jeu 08h<br />Anglais</div>
                  <div class="tt-slot">Ven 10h<br />SVT</div>
                  <div class="tt-slot">Ven 14h<br />Histoire</div>
                </div>
                <div style="margin-top:16px;background:#FFF;border:1px solid #E2E8F0;border-radius:12px;padding:14px">
                  <div style="font-size:14px;color:#64748B;font-weight:700">MOYENNE GÉNÉRALE CLASSE</div>
                  <div style="font-size:32px;font-weight:900;color:#1B4FD8" id="ped-avg">0.00 / 20</div>
                </div>
              </div>
              <div class="honor-mini">
                <div style="font-size:12px;font-weight:800;color:#D97706;letter-spacing:1.5px">EXCELLENCE ACADÉMIQUE</div>
                <div class="h-t">TABLEAU D'HONNEUR</div>
                <div class="h-n">Ekongolo Claire</div>
                <div style="font-size:14px;color:#475569;font-weight:700">1er / 45 · 3ème ALL</div>
                <div class="h-m">17.85 / 20 · Très Bien</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 4 : FINANCES, RH & HORS-LIGNE (52 - 66s) -->
    <section class="scene" id="scene-4">
      <div class="split">
        <div>
          <span class="ch-tag">Chapitre 4 · Gestion &amp; Fiabilité</span>
          <h2 class="ch-title">Finances, RH &amp; <span class="hl">Mode Hors-Ligne</span></h2>
          <p class="ch-desc">Maîtrisez chaque franc encaissé, la paie de vos équipes et vos stocks — même sans connexion internet.</p>
          <ul class="bullet-list">
            <li><span class="dot"></span>Suivi des pensions, tranches, impayés &amp; comptabilité</li>
            <li><span class="dot"></span>Gestion RH, contrats, heures de cours &amp; salaires</li>
            <li><span class="dot"></span>Application PWA : continuez hors-ligne, synchro auto</li>
          </ul>
        </div>
        <div class="mockup">
          <div class="mockup-bar">
            <span class="m-dot" style="background:#EF4444"></span>
            <span class="m-dot" style="background:#F59E0B"></span>
            <span class="m-dot" style="background:#10B981"></span>
            <span class="m-url">myeducoreapp.com/finances</span>
          </div>
          <div class="mockup-body">
            <div class="fin-cards">
              <div class="fin-card">
                <div style="font-size:14px;color:#64748B;font-weight:800">RECOUVREMENT PENSIONS</div>
                <div style="font-size:34px;font-weight:900;color:#1B4FD8;margin-top:6px" id="fin-pct">0%</div>
                <div class="prog-track"><div class="prog-fill" id="fin-bar" style="width:0%"></div></div>
              </div>
              <div class="fin-card">
                <div style="font-size:14px;color:#64748B;font-weight:800">RH &amp; PAIE ENSEIGNANTS</div>
                <div style="font-size:34px;font-weight:900;color:#0F172A;margin-top:6px">34 agents</div>
                <div style="font-size:14px;color:#059669;font-weight:700;margin-top:6px">✓ Bulletins de paie prêts</div>
              </div>
            </div>
            <div class="offline-banner">
              <div>
                <div style="font-size:20px;font-weight:900">Mode Hors-Ligne Intelligent (PWA)</div>
                <div style="font-size:15px;opacity:0.9;margin-top:4px">Coupure réseau ? Vos encaissements &amp; appels se synchronisent automatiquement au retour.</div>
              </div>
              <span style="padding:10px 18px;border-radius:999px;background:rgba(255,255,255,0.2);font-weight:900;font-size:15px">100% SÉCURISÉ</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 5 : OFFRE CHOC (66 - 78s) -->
    <section class="scene" id="scene-5">
      <div class="offer-wrap">
        <span class="ch-tag">Tarification transparente · Élèves illimités</span>
        <h2 class="offer-big">1 an d'EduCore = <span class="gold">moins que la pension d'UN seul élève !</span></h2>
        <p class="offer-sub">Tous les modules inclus · Paiement Mobile Money (MTN / Orange) · +2 mois OFFERTS à la 1ère souscription</p>
        <div class="price-grid">
          <div class="p-card gold-card">
            <div>
              <span class="p-badge">Offre 20 premières écoles</span>
              <div class="p-price">70 000 FCFA</div>
              <div class="p-note">par an à vie · soit 5 833 FCFA / mois</div>
            </div>
            <div style="margin-top:22px;font-size:18px;font-weight:800">★ Même tarif garanti dès 3 parrainages</div>
          </div>
          <div class="p-card">
            <div>
              <span class="p-badge" style="background:rgba(16,185,129,0.2);color:#34D399">Annuel Standard (-30%)</span>
              <div class="p-price" style="color:#34D399">84 000 FCFA</div>
              <div class="p-note">par an · soit 7 000 FCFA / mois</div>
            </div>
            <div style="margin-top:22px;font-size:18px;color:#CBD5E1;font-weight:600">Économisez 36 000 FCFA sur l'année</div>
          </div>
          <div class="p-card">
            <div>
              <span class="p-badge" style="background:rgba(59,130,246,0.25);color:#93C5FD">Essai sans engagement</span>
              <div class="p-price">10 000 FCFA</div>
              <div class="p-note">pour 1 mois complet</div>
            </div>
            <div style="margin-top:22px;font-size:18px;color:#CBD5E1;font-weight:600">3 mois : 27 000 · 6 mois : 48 000 FCFA</div>
          </div>
        </div>
      </div>
    </section>

    <!-- SCÈNE 6 : OUTRO CTA (78 - 90s) -->
    <section class="scene" id="scene-6">
      <div class="outro-wrap">
        <div class="intro-logo-card" style="padding:18px 40px;margin-bottom:24px"><img src="__LOGO_B64__" alt="EduCore" style="height:68px" /></div>
        <h2 class="outro-title">Prêt à moderniser votre école ?</h2>
        <p class="outro-sub">Demandez votre démonstration gratuite en 10 minutes dès aujourd'hui</p>
        <div class="qr-pair">
          <div class="qr-card">
            <img src="__QR_WA_B64__" alt="QR WhatsApp" />
            <div>
              <h3 style="color:#16A34A">Discussion WhatsApp</h3>
              <p>Scannez ce code pour échanger immédiatement avec un conseiller EduCore.</p>
            </div>
          </div>
          <div class="qr-card">
            <img src="__QR_WEB_B64__" alt="QR Site Web" />
            <div>
              <h3 style="color:#1B4FD8">Plateforme en ligne</h3>
              <p>Visitez <strong>myeducoreapp.com</strong> pour découvrir la démo et créer votre école.</p>
            </div>
          </div>
        </div>
        <div class="contact-strip">
          <span style="color:#93C5FD">myeducoreapp.com</span>
          <span>•</span>
          <span style="color:#FBBF24">+237 671 48 57 18</span>
          <span>•</span>
          <span style="color:#34D399">contact@myeducoreapp.com</span>
        </div>
      </div>
    </section>

    <!-- Barre de sous-titres & progression chapitre -->
    <div id="subtitle-bar">
      <div id="subtitle-text">EduCore — Toute votre école, dans une seule plateforme.</div>
      <div id="video-progress-wrap"><div id="video-progress-fill"></div></div>
    </div>
  </div>
</div>

<!-- Audio musique locale -->
<audio id="bg-music" src="../music2_hope.mp3" preload="auto"></audio>

<!-- Contrôles Lecteur / Enregistrement OBS -->
<div id="hud">
  <button class="hud-btn primary" id="btn-play">▶ Lecture</button>
  <button class="hud-btn" id="btn-restart">↺ 0:00</button>
  <input type="range" id="scrubber" min="0" max="90" step="0.05" value="0" />
  <span id="time-readout">0:00 / 1:30</span>
  <button class="hud-btn active" id="btn-music">♫ Musique: ON</button>
  <button class="hud-btn active" id="btn-voice">🎙 Voix-off: ON</button>
  <button class="hud-btn" id="btn-obs" title="Masque les contrôles pendant 90s (Échap pour réafficher)">🎬 Mode OBS (H)</button>
  <button class="hud-btn" id="btn-fs">⛶ Plein écran</button>
</div>

<script>
const DURATION = 90.0;

const SCENES = [
  {
    id: 'scene-0', start: 0, end: 11, chapter: 'INTRO',
    sub: "Diriger une école ne devrait plus être un casse-tête. Découvrez EduCore : toute votre école, dans une seule plateforme.",
    voice: "Diriger une école aujourd'hui ne devrait plus être un casse-tête de papiers et de cahiers. Découvrez EduCore : toute votre école, réunie dans une seule plateforme moderne.",
  },
  {
    id: 'scene-1', start: 11, end: 24, chapter: 'CHAPITRE 1 · PILOTAGE & SÉCURITÉ',
    sub: "Pilotez effectifs, présences et encaissements en temps réel — avec reçus sécurisés par QR Code anti-fraude.",
    voice: "Depuis votre tableau de bord, pilotez tout en temps réel : effectifs, taux de présence et encaissements. Et chaque reçu imprimé est protégé par un QR code vérifiable instantanément.",
  },
  {
    id: 'scene-2', start: 24, end: 38, chapter: 'CHAPITRE 2 · VIE SCOLAIRE',
    sub: "Classes francophones, anglophones ou bilingues — pointage des présences par matière et cumul d'heures automatique.",
    voice: "Inscrivez vos élèves en quelques secondes, gérez vos classes francophones, anglophones ou bilingues, et pointez les présences matière par matière avec cumul automatique des heures sur les bulletins.",
  },
  {
    id: 'scene-3', start: 38, end: 52, chapter: 'CHAPITRE 3 · PÉDAGOGIE & EXAMENS',
    sub: "Emplois du temps sans conflit, bulletins PDF automatisés et 4 modèles de tableaux d'honneur en un seul clic.",
    voice: "Finies les nuits blanches de fin de trimestre. Saisissez les notes, générez tous les bulletins, les tableaux d'honneur et les emplois du temps sans conflit, en un seul clic.",
  },
  {
    id: 'scene-4', start: 52, end: 66, chapter: 'CHAPITRE 4 · FINANCES, RH & HORS-LIGNE',
    sub: "Suivi des pensions, comptabilité, paie RH, stocks — et Mode Hors-Ligne (PWA) qui continue même sans internet.",
    voice: "Suivez chaque franc encaissé, les impayés, la paie de vos enseignants, votre comptabilité et vos stocks. Et même si internet coupe, EduCore continue de fonctionner hors connexion.",
  },
  {
    id: 'scene-5', start: 66, end: 78, chapter: 'CHAPITRE 5 · OFFRE DE LANCEMENT',
    sub: "1 an d'EduCore = moins que la pension d'1 seul élève ! 70 000 FCFA/an pour les 20 premières écoles (+2 mois offerts).",
    voice: "Le meilleur ? Un an d'EduCore coûte moins que la pension d'un seul élève : quatre-vingt-quatre mille francs par an pour un nombre illimité d'élèves, et seulement soixante-dix mille francs à vie pour les vingt premières écoles, avec deux mois offerts.",
  },
  {
    id: 'scene-6', start: 78, end: 90, chapter: 'DÉMARRER AVEC EDUCORE',
    sub: "Demandez votre démo gratuite en 10 min : myeducoreapp.com  •  WhatsApp  •  +237 671 48 57 18",
    voice: "Testez EduCore dès aujourd'hui. Écrivez-nous sur WhatsApp ou rendez-vous sur myeducoreapp.com pour votre démonstration gratuite en dix minutes.",
  },
];

// Mise à l'échelle 1920x1080 responsive
const stage = document.getElementById('stage');
function fitStage() {
  const scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
  stage.style.transform = `scale(${scale})`;
}
window.addEventListener('resize', fitStage);
fitStage();

// Particules déterministes (zéro aléatoire au rendu → 100% reproductible)
const bgCanvas = document.getElementById('bg-canvas');
const ctx = bgCanvas.getContext('2d');
const PARTICLES = Array.from({ length: 68 }, (_, i) => {
  const seed = (i * 2654435761) % 4294967296;
  return {
    x: (seed % 1920),
    y: ((seed >> 8) % 1080),
    r: 1.8 + (i % 4) * 1.1,
    vx: ((i % 7) - 3) * 8,
    vy: -12 - (i % 5) * 6,
    color: i % 3 === 0 ? '#F59E0B' : (i % 3 === 1 ? '#34D399' : '#60A5FA'),
    phase: (i * 0.7) % (Math.PI * 2),
  };
});

function clamp01(v) { return Math.max(0, Math.min(1, v)); }
function easeOutCubic(x) { return 1 - Math.pow(1 - clamp01(x), 3); }

// ── Moteur de rendu déterministe renderAt(t) ──
window.renderAt = function renderAt(t) {
  t = Math.max(0, Math.min(DURATION, t));

  // 1. Particules de fond
  ctx.clearRect(0, 0, 1920, 1080);
  for (const p of PARTICLES) {
    const px = ((p.x + p.vx * t) % 1920 + 1920) % 1920;
    const py = ((p.y + p.vy * t) % 1080 + 1080) % 1080;
    const alpha = 0.22 + 0.28 * Math.sin(t * 1.6 + p.phase);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(px, py, p.r, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;

  // 2. Scènes actives + fondu d'entrée/sortie propre (0.55s)
  let activeScene = SCENES[0];
  for (const sc of SCENES) {
    const el = document.getElementById(sc.id);
    const fadeIn = easeOutCubic((t - sc.start) / 0.55);
    const fadeOut = sc.end >= DURATION ? 1 : easeOutCubic((sc.end - t) / 0.45);
    const vis = (t >= sc.start && t <= sc.end) ? Math.min(fadeIn, fadeOut) : 0;
    el.style.opacity = vis.toFixed(3);
    const yShift = (1 - fadeIn) * 28;
    el.style.transform = `translateY(${yShift.toFixed(1)}px)`;
    if (t >= sc.start && t < sc.end) activeScene = sc;
  }
  if (t >= DURATION) activeScene = SCENES[SCENES.length - 1];

  // Header coin (visible sur scènes 1..5)
  const showCorner = (t >= 11 && t < 78) ? 1 : 0;
  document.getElementById('corner-brand').style.opacity = showCorner;
  const pill = document.getElementById('chapter-pill');
  pill.style.opacity = t >= 11 ? 1 : 0;
  pill.textContent = activeScene.chapter;

  // Sous-titre & barre de progression
  document.getElementById('subtitle-text').textContent = activeScene.sub;
  document.getElementById('video-progress-fill').style.width = `${(t / DURATION) * 100}%`;

  // 3. Micro-animations déterministes par scène
  // Scène 0 (0..11s) : compteur 18 Modules
  const p0 = easeOutCubic((t - 2.0) / 2.2);
  document.getElementById('kpi-mod').textContent = `${Math.round(18 * p0)} Modules`;

  // Scène 1 (11..24s) : Dashboard KPIs + barres + laser QR
  const p1 = easeOutCubic((t - 11.4) / 2.6);
  document.getElementById('d-students').textContent = Math.round(482 * p1);
  document.getElementById('d-att').textContent = `${(96.4 * p1).toFixed(1)}%`;
  document.getElementById('d-rev').textContent = `${(12.4 * p1).toFixed(1)} M`;
  for (let i = 0; i < 5; i++) {
    const bp = easeOutCubic((t - 11.8 - i * 0.22) / 1.1);
    document.getElementById(`bar-${i}`).style.transform = `scaleY(${bp.toFixed(3)})`;
  }
  const laserY = 10 + (Math.sin((t - 11) * 3.2) * 0.5 + 0.5) * 104;
  document.getElementById('scan-laser').style.top = `${laserY.toFixed(1)}px`;
  document.getElementById('verify-status').style.opacity = easeOutCubic((t - 14.5) / 0.8);

  // Scène 2 (24..38s) : bascule présence matière
  const absFixed = t >= 30.5;
  const b1 = document.getElementById('att-toggle-1');
  b1.className = `att-badge ${absFixed ? 'ok' : 'abs'}`;
  b1.textContent = absFixed ? '✓ Excusé (2h)' : '✕ Absent (2h)';
  document.getElementById('att-rate-pill').textContent = absFixed ? 'Taux : 98% · 2h cumulées' : 'Taux : 94% · 2h absent';

  // Scène 3 (38..52s) : résolution de conflit EDT + moyenne classe
  const resolved = t >= 44.0;
  const cSlot = document.getElementById('tt-conflict-slot');
  cSlot.className = `tt-slot ${resolved ? 'resolved' : 'conflict'}`;
  cSlot.innerHTML = resolved ? 'Mer 10h<br />✓ Résolu' : 'Mer 08h<br />⚠ Conflit !';
  const p3 = easeOutCubic((t - 39.0) / 2.5);
  document.getElementById('ped-avg').textContent = `${(14.65 * p3).toFixed(2)} / 20`;

  // Scène 4 (52..66s) : jauge recouvrement pensions
  const p4 = easeOutCubic((t - 53.0) / 2.8);
  const pct = Math.round(88 * p4);
  document.getElementById('fin-pct').textContent = `${pct}%`;
  document.getElementById('fin-bar').style.width = `${pct}%`;
};

// ── Lecteur temps réel + Musique + Voix-off ──
let playing = false;
let currentTime = 0;
let lastFrame = null;
let musicOn = true;
let voiceOn = true;
let lastSpokenIdx = -1;

const audio = document.getElementById('bg-music');
const btnPlay = document.getElementById('btn-play');
const scrubber = document.getElementById('scrubber');
const timeReadout = document.getElementById('time-readout');

function fmtTime(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

function pickFrenchVoice() {
  const voices = window.speechSynthesis?.getVoices?.() || [];
  return (
    voices.find((v) => /fr[-_]?FR/i.test(v.lang) && /henri|denise|google|natural|thomas|amelie/i.test(v.name))
    || voices.find((v) => /^fr/i.test(v.lang))
    || null
  );
}

function speakScene(idx) {
  if (!voiceOn || !('speechSynthesis' in window)) return;
  const sc = SCENES[idx];
  if (!sc) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(sc.voice);
  u.lang = 'fr-FR';
  u.rate = 1.02;
  u.pitch = 1.0;
  const v = pickFrenchVoice();
  if (v) u.voice = v;
  window.speechSynthesis.speak(u);
}

function syncAudioVolume(t) {
  if (!musicOn) { audio.volume = 0; return; }
  const base = voiceOn ? 0.18 : 0.45;
  const fadeIn = clamp01(t / 2.0);
  const fadeOut = clamp01((DURATION - t) / 3.0);
  audio.volume = base * fadeIn * fadeOut;
}

function tick(now) {
  if (!playing) return;
  if (lastFrame !== null) {
    currentTime += (now - lastFrame) / 1000;
  }
  lastFrame = now;
  if (currentTime >= DURATION) {
    currentTime = DURATION;
    pause();
  }
  scrubber.value = currentTime.toFixed(2);
  timeReadout.textContent = `${fmtTime(currentTime)} / 1:30`;
  window.renderAt(currentTime);
  syncAudioVolume(currentTime);

  const idx = SCENES.findIndex((s) => currentTime >= s.start && currentTime < s.end);
  if (idx !== -1 && idx !== lastSpokenIdx) {
    lastSpokenIdx = idx;
    speakScene(idx);
  }
  if (playing) requestAnimationFrame(tick);
}

function play() {
  if (currentTime >= DURATION - 0.1) currentTime = 0;
  playing = true;
  lastFrame = null;
  lastSpokenIdx = -1;
  btnPlay.textContent = '⏸ Pause';
  if (musicOn) {
    audio.currentTime = currentTime;
    audio.play().catch(() => {});
  }
  requestAnimationFrame(tick);
}

function pause() {
  playing = false;
  btnPlay.textContent = '▶ Lecture';
  audio.pause();
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
}

btnPlay.onclick = () => (playing ? pause() : play());
document.getElementById('btn-restart').onclick = () => {
  currentTime = 0;
  lastSpokenIdx = -1;
  scrubber.value = 0;
  timeReadout.textContent = '0:00 / 1:30';
  window.renderAt(0);
  if (playing) { audio.currentTime = 0; speakScene(0); }
};
scrubber.oninput = (e) => {
  currentTime = parseFloat(e.target.value);
  lastSpokenIdx = -1;
  timeReadout.textContent = `${fmtTime(currentTime)} / 1:30`;
  window.renderAt(currentTime);
  if (playing && musicOn) audio.currentTime = currentTime;
};
document.getElementById('btn-music').onclick = (e) => {
  musicOn = !musicOn;
  e.target.textContent = musicOn ? '♫ Musique: ON' : '♫ Musique: OFF';
  e.target.classList.toggle('active', musicOn);
  if (playing && musicOn) { audio.currentTime = currentTime; audio.play().catch(() => {}); }
  else audio.pause();
};
document.getElementById('btn-voice').onclick = (e) => {
  voiceOn = !voiceOn;
  e.target.textContent = voiceOn ? '🎙 Voix-off: ON' : '🎙 Voix-off: OFF';
  e.target.classList.toggle('active', voiceOn);
  if (!voiceOn && 'speechSynthesis' in window) window.speechSynthesis.cancel();
};
document.getElementById('btn-obs').onclick = () => {
  document.body.classList.toggle('obs-mode');
};
document.getElementById('btn-fs').onclick = () => {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
  else document.exitFullscreen?.();
};
window.addEventListener('keydown', (e) => {
  if (e.code === 'Space') { e.preventDefault(); playing ? pause() : play(); }
  if (e.key === 'h' || e.key === 'H' || e.key === 'Escape') document.body.classList.remove('obs-mode');
});

// Rendu initial à t = 0
window.renderAt(0);
</script>
</body>
</html>
"""

out_html = (
    HTML
    .replace('__LOGO_B64__', ASSETS['logo'])
    .replace('__QR_WA_B64__', ASSETS['qr_wa'])
    .replace('__QR_WEB_B64__', ASSETS['qr_web'])
)

out_path = MKT / 'educore_whatsapp_90s.html'
out_path.write_text(out_html, encoding='utf-8')
print(f'Built {out_path} ({out_path.stat().st_size} bytes)')
