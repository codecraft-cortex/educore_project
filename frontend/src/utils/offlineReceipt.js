/**
 * Client-side printable A5 receipt for offline-queued payments.
 * Layout aligned with the official PDF receipt model.
 */
export function printOfflineReceipt({
  schoolName = 'École',
  schoolCountry = '',
  schoolCity = '',
  schoolEmail = '',
  schoolPhone = '',
  educationSystem = 'fr',
  logoUrl = '',
  studentName = '',
  matricule = '',
  gender = '',
  className = '',
  track = '',
  amount = '',
  feeType = '',
  remaining = '',
  paymentMethod = '',
  receiptNumber = '',
  paymentCode = '',
  session = '',
  cashier = '',
  offlineUuid = '',
  notes = '',
  createdAt = new Date().toISOString(),
} = {}) {
  const en = String(educationSystem || '').toLowerCase() === 'en';

  const L = en
    ? {
        republic: 'DEMOCRATIC REPUBLIC OF CAMEROON',
        receipt: 'RECEIPT',
        provisional: 'Provisional offline receipt — confirmed on server sync.',
        date: 'Date',
        time: 'Time',
        receiptNo: 'Receipt No.',
        paymentCode: 'Payment Code',
        session: 'Session',
        cashier: 'Cashier',
        student: 'STUDENT',
        gender: 'Gender',
        track: 'Track',
        class: 'Class',
        operation: 'OPERATION',
        amountPaid: 'Amount paid in FCFA',
        feeType: 'FEE TYPE',
        motif: 'STATUS',
        amount: 'AMOUNT',
        remaining: 'BALANCE DUE',
        installment: 'Installment',
        settled: 'Settled in full',
        nb1: 'NB: Fees paid at the cashier are non-refundable.',
        nb2: 'Any altered or falsified receipt is void.',
        signature: 'Signature',
        method: 'Method',
      }
    : {
        republic: 'REPUBLIQUE DEMOCRATIQUE DU CAMEROUN',
        receipt: 'REÇU',
        provisional: 'Reçu provisoire hors-ligne — confirmé à la synchronisation serveur.',
        date: 'Date',
        time: 'Heure',
        receiptNo: 'N° Reçu',
        paymentCode: 'Code Paiement',
        session: 'Session',
        cashier: 'Percepteur (rice)',
        student: 'ELEVE',
        gender: 'Genre',
        track: 'Filière',
        class: 'Classe',
        operation: 'OPERATION',
        amountPaid: 'Montant versé en FCFA',
        feeType: 'TYPE DE FRAIS',
        motif: 'MOTIF',
        amount: 'MONTANT',
        remaining: 'RESTE A PAYER',
        installment: 'Acompte',
        settled: 'Soldé',
        nb1: 'NB : Tous les frais payés à la caisse ne sont pas remboursables.',
        nb2: 'Tout reçu raturé ou falsifié est sans valeur.',
        signature: 'Signature',
        method: 'Mode',
      };

  const when = (() => {
    try {
      const d = new Date(createdAt);
      return {
        date: d.toLocaleDateString(en ? 'en-GB' : 'fr-FR', {
          day: '2-digit',
          month: '2-digit',
          year: 'numeric',
        }),
        time: d.toLocaleTimeString(en ? 'en-GB' : 'fr-FR', {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        }),
      };
    } catch {
      return { date: String(createdAt), time: '' };
    }
  })();

  const esc = (v) =>
    String(v ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

  const loc = [schoolCountry, schoolCity].filter(Boolean).join(', ');
  const contact = [schoolEmail, schoolPhone].filter(Boolean).join(' · ');
  const code =
    paymentCode
    || (offlineUuid
      ? `${String(offlineUuid).replace(/-/g, '').slice(0, 4).toUpperCase()}-${String(offlineUuid).replace(/-/g, '').slice(4, 8).toUpperCase()}`
      : '—');
  const motif =
    remaining === '' || remaining == null
      ? L.installment
      : String(remaining).replace(/[^\d]/g, '') === '000'
        || Number(String(remaining).replace(/[^\d.,-]/g, '').replace(',', '.')) === 0
        ? L.settled
        : L.installment;

  const html = `<!DOCTYPE html>
<html lang="${en ? 'en' : 'fr'}">
<head>
  <meta charset="utf-8" />
  <title>${esc(receiptNumber)} — ${esc(L.receipt)}</title>
  <style>
    /* A4 paysage — contenu sur la moitié gauche (2 reçus / feuille) */
    @page { size: A4 landscape; margin: 9mm; }
    * { box-sizing: border-box; }
    body {
      font-family: Helvetica, Arial, sans-serif;
      color: #111827;
      margin: 0;
      padding: 8px;
      font-size: 10px;
    }
    .sheet {
      max-width: 48%;
      margin: 0;
      padding-right: 12px;
      border-right: 1px dashed #9CA3AF;
    }

    .header {
      display: grid;
      grid-template-columns: 56px 1fr;
      gap: 10px;
      align-items: center;
      margin-bottom: 6px;
    }
    .header.no-logo { grid-template-columns: 1fr; }
    .logo {
      width: 56px;
      height: 56px;
      object-fit: contain;
    }
    .identity { text-align: center; }
    .republic {
      font-weight: 700;
      font-size: 10px;
      letter-spacing: 0.02em;
      margin: 0 0 2px;
    }
    .school {
      font-weight: 700;
      font-size: 14px;
      text-transform: uppercase;
      margin: 0 0 4px;
      line-height: 1.15;
    }
    .contact {
      color: #374151;
      font-size: 9px;
      line-height: 1.35;
      margin: 0;
    }
    .dash {
      border: none;
      border-top: 1px dashed #6b7280;
      margin: 8px 0;
    }
    .title {
      text-align: center;
      font-size: 16px;
      font-weight: 700;
      letter-spacing: 0.04em;
      margin: 0;
      text-decoration: underline;
    }
    .banner {
      margin: 6px 0 0;
      padding: 6px 8px;
      background: #fffbeb;
      border: 1px solid #fcd34d;
      font-size: 10px;
      color: #92400e;
      text-align: center;
    }
    .cols {
      display: grid;
      grid-template-columns: 1.1fr 0.9fr;
      gap: 12px;
    }
    .meta p, .student p { margin: 0 0 4px; line-height: 1.35; }
    .student .h {
      font-weight: 700;
      margin-bottom: 6px;
    }
    .student .name { font-weight: 700; }
    .op-title {
      font-weight: 700;
      margin: 14px 0 4px;
      font-size: 12px;
    }
    .op-amount { font-weight: 700; margin-bottom: 8px; }
    table.fees {
      width: 100%;
      border-collapse: collapse;
      font-size: 10px;
    }
    table.fees th {
      border-bottom: 1px dashed #6b7280;
      padding: 4px 2px;
      text-align: center;
      font-size: 9px;
    }
    table.fees td {
      padding: 6px 2px;
      text-align: center;
      border-bottom: 1px solid #e5e7eb;
      vertical-align: top;
    }
    table.fees td.left { text-align: left; }
    .foot {
      display: grid;
      grid-template-columns: 1.4fr 0.6fr;
      gap: 10px;
      margin-top: 18px;
    }
    .nb { color: #4b5563; font-size: 9px; line-height: 1.4; }
    .sig {
      text-align: center;
      font-weight: 700;
      min-height: 48px;
    }
    .uuid {
      margin-top: 12px;
      padding-top: 8px;
      border-top: 1px dashed #cbd5e1;
      font-size: 9px;
      color: #94a3b8;
      word-break: break-all;
    }
    @media print {
      body { padding: 0; }
    }
  </style>
</head>
<body>
  <div class="sheet">
    <div class="header${logoUrl ? '' : ' no-logo'}">
      ${logoUrl ? `<img class="logo" src="${esc(logoUrl)}" alt="" />` : ''}
      <div class="identity">
        <p class="republic">${esc(L.republic)}</p>
        <p class="school">${esc(schoolName)}</p>
        ${loc ? `<p class="contact">${esc(loc)}</p>` : ''}
        ${contact ? `<p class="contact">${esc(contact)}</p>` : ''}
      </div>
    </div>
    <hr class="dash" />
    <p class="title">${esc(L.receipt)}</p>
    <div class="banner">${esc(L.provisional)}</div>
    <hr class="dash" />
    <div class="cols">
      <div class="meta">
        <p><b>${esc(L.date)} :</b> ${esc(when.date)}&nbsp;&nbsp;<b>${esc(L.time)} :</b> ${esc(when.time)}</p>
        <p><b>${esc(L.receiptNo)} :</b> ${esc(receiptNumber || '—')}</p>
        <p><b>${esc(L.paymentCode)} :</b> ${esc(code)}</p>
        <p><b>${esc(L.session)} :</b> ${esc(session || '—')}</p>
        <p><b>${esc(L.cashier)} :</b> ${esc(cashier || '—')}</p>
        ${paymentMethod ? `<p><b>${esc(L.method)} :</b> ${esc(paymentMethod)}</p>` : ''}
      </div>
      <div class="student">
        <p class="h">${esc(L.student)}</p>
        <p>${esc(matricule || '—')}</p>
        <p class="name">${esc(studentName || '—')}</p>
        ${gender ? `<p><b>${esc(L.gender)} :</b> ${esc(gender)}</p>` : ''}
        ${track ? `<p><b>${esc(L.track)} :</b> ${esc(track)}</p>` : ''}
        <p><b>${esc(L.class)} :</b> ${esc(className || '—')}</p>
      </div>
    </div>
    <p class="op-title">${esc(L.operation)}</p>
    <p class="op-amount">${esc(L.amountPaid)} : ${esc(amount)}</p>
    <table class="fees">
      <thead>
        <tr>
          <th>${esc(L.feeType)}</th>
          <th>${esc(L.motif)}</th>
          <th>${esc(L.amount)}</th>
          <th>${esc(L.remaining)}</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td class="left">${esc(feeType || '—')}</td>
          <td>${esc(motif)}</td>
          <td>${esc(amount)}</td>
          <td>${esc(remaining || '—')}</td>
        </tr>
      </tbody>
    </table>
    ${notes ? `<p style="margin-top:8px;color:#4b5563;font-size:10px;">${esc(notes)}</p>` : ''}
    <div class="foot">
      <div class="nb">
        <div>${esc(L.nb1)}</div>
        <div>${esc(L.nb2)}</div>
      </div>
      <div class="sig">${esc(L.signature)}</div>
    </div>
    <div class="uuid">UUID local : ${esc(offlineUuid || '—')}</div>
  </div>
  <script>
    window.onload = function () {
      window.focus();
      window.print();
    };
  </script>
</body>
</html>`;

  const win = window.open('', '_blank', 'noopener,noreferrer,width=640,height=800');
  if (!win) {
    throw new Error('popup_blocked');
  }
  win.document.open();
  win.document.write(html);
  win.document.close();
}
