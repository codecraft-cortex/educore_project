export function translateAlert(al, t) {
  if (!al) return { title: '', message: '' };
  if (al.code === 'UNPAID_STUDENTS') {
    const countMatch = (al.title || '').match(/(\d+)/);
    const count = countMatch ? countMatch[1] : '';
    const amountMatch = (al.message || '').match(/:\s*(.+)$/);
    const amount = amountMatch ? amountMatch[1] : '';
    return {
      title: t('dashboard.alertUnpaidStudents', { count, defaultValue: al.title }),
      message: t('dashboard.alertEstimatedDebts', { amount, defaultValue: al.message }),
    };
  }
  if (al.code === 'SUBSCRIPTION_EXPIRING') {
    const daysMatch = (al.title || '').match(/(\d+)/);
    const days = daysMatch ? daysMatch[1] : '';
    return {
      title: t('dashboard.alertSubExpiring', { days, defaultValue: al.title }),
      message: t('dashboard.alertSubRenewHint', { defaultValue: al.message }),
    };
  }
  if (al.code === 'SUBSCRIPTION_GRACE') {
    const daysMatch = (al.title || '').match(/(\d+)/);
    const days = daysMatch ? daysMatch[1] : '';
    return {
      title: t('dashboard.alertSubGrace', { days, defaultValue: al.title }),
      message: t('dashboard.alertSubRenewHint', { defaultValue: al.message }),
    };
  }
  if (al.code === 'ACTIVITY_NOTES') {
    const user = (al.title || '').replace(/^Notes saisies par\s*/i, '').trim();
    const match = (al.message || '').match(/(\d+)\s*note\(s\)(?:\s*—\s*(.+))?/i);
    const count = match ? match[1] : '';
    const period = match && match[2] ? match[2].trim() : '';
    return {
      title: t('dashboard.activityNotesTitle', { user, defaultValue: al.title }),
      message: t('dashboard.activityNotesMsg', { count, period, defaultValue: al.message }),
    };
  }
  if (al.code === 'ACTIVITY_ATTENDANCE') {
    const user = (al.title || '').replace(/^Pointage de présence par\s*/i, '').trim();
    const match = (al.message || '').match(/(\d+)\s*appel\(s\)(?:\s*—\s*(.+))?/i);
    const count = match ? match[1] : '';
    const classes = match && match[2] ? match[2].trim() : '';
    return {
      title: t('dashboard.activityAttendanceTitle', { user, defaultValue: al.title }),
      message: t('dashboard.activityAttendanceMsg', { count, classes, defaultValue: al.message }),
    };
  }
  if (al.code === 'ACTIVITY_PAYMENT') {
    const user = (al.title || '').replace(/^Encaissements par\s*/i, '').trim();
    const match = (al.message || '').match(/(\d+)\s*paiement\(s\)(?:\s*—\s*(.+))?/i);
    const count = match ? match[1] : '';
    const total = match && match[2] ? match[2].trim() : '';
    return {
      title: t('dashboard.activityPaymentTitle', { user, defaultValue: al.title }),
      message: t('dashboard.activityPaymentMsg', { count, total, defaultValue: al.message }),
    };
  }
  if (al.code === 'ACTIVITY_BULLETINS') {
    const match = (al.message || '').match(/(\d+)\s*bulletin\(s\)(?:\s*—\s*(.+))?/i);
    const count = match ? match[1] : '';
    const periods = match && match[2] ? match[2].trim() : '';
    return {
      title: t('dashboard.activityBulletinsTitle', { defaultValue: al.title }),
      message: t('dashboard.activityBulletinsMsg', { count, periods, defaultValue: al.message }),
    };
  }
  return { title: al.title, message: al.message };
}
