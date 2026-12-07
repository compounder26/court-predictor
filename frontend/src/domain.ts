export function ageInDays(mode: 'date'|'days', registered: string, days: string, today: string): number|null {
  if (mode === 'days') {
    if (!/^\d+$/.test(days.trim())) return null;
    const value = Number(days);
    return Number.isSafeInteger(value) && value <= 36525 ? value : null;
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(registered)) return null;
  const value = Date.parse(`${registered}T00:00:00Z`);
  if (!Number.isFinite(value) || new Date(value).toISOString().slice(0,10) !== registered) return null;
  const age = (Date.parse(`${today}T00:00:00Z`) - value) / 86400000;
  return age >= 0 && age <= 36525 ? age : null;
}
export function checkpointsFor(supported: number[], age: number|null): number[] {
  return age === null ? [] : supported.filter(s=>s<=age).sort((a,b)=>a-b);
}
export function shortName(name: string): string {
  return name.replace(/^PENGADILAN AGAMA /,'PA ').replace(/^PENGADILAN NEGERI /,'PN ')
    .replace(/^MAHKAMAH SYAR'IYAH /,'MS ').replace(/^PENGADILAN TINGGI /,'PT ');
}
