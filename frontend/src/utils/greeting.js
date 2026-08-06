/**
 * Daypart greeting key for dashboards (local clock).
 * morning → midday → afternoon → evening → night
 */
export function getGreetingKey(date = new Date()) {
  const hour = date.getHours();
  if (hour >= 5 && hour < 12) return 'greetingMorning';
  if (hour >= 12 && hour < 14) return 'greetingMidday';
  if (hour >= 14 && hour < 18) return 'greetingAfternoon';
  if (hour >= 18 && hour < 22) return 'greetingEvening';
  return 'greetingNight';
}

/** Localized greeting word only (no name). */
export function getDaypartGreeting(t, date = new Date()) {
  return t(`dashboard.${getGreetingKey(date)}`);
}
