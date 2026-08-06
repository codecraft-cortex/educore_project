/** Prénom / nom affiché pour les salutations (jamais le libellé de rôle). */
export function displayUserName(user, fallback = 'Utilisateur') {
  if (!user) return fallback;
  const first = String(user.first_name || '').trim();
  const last = String(user.last_name || '').trim();
  if (first && last) return `${first} ${last}`;
  if (first) return first;
  if (last) return last;
  const username = String(user.username || '').trim();
  return username || fallback;
}

export function displayFirstName(user, fallback = 'Utilisateur') {
  if (!user) return fallback;
  const first = String(user.first_name || '').trim();
  if (first) return first;
  const last = String(user.last_name || '').trim();
  if (last) return last;
  const username = String(user.username || '').trim();
  return username || fallback;
}
