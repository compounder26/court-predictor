import {describe, it, expect} from 'vitest';
import {ageInDays, checkpointsFor, shortName} from './domain';

describe('Jakarta calendar clock and retained court availability',()=>{
  it('treats equivalent registration and elapsed-day input identically',()=>{
    expect(ageInDays('date','2026-10-06','30','2026-11-05')).toBe(30);
    expect(ageInDays('days','','30','2026-11-05')).toBe(30);
  });
  it('rejects future, fractional and malformed clocks instead of rounding',()=>{
    expect(ageInDays('date','2026-11-06','','2026-11-05')).toBeNull();
    expect(ageInDays('date','2026-02-30','','2026-11-05')).toBeNull();
    expect(ageInDays('days','','15.5','2026-11-05')).toBeNull();
    expect(ageInDays('days','','','2026-11-05')).toBeNull();
  });
  it('never selects a later checkpoint or one absent for the court',()=>{
    expect(checkpointsFor([0,15,30,60],47)).toEqual([0,15,30]);
    expect(checkpointsFor([0],60)).toEqual([0]);
    expect(checkpointsFor([],60)).toEqual([]);
  });
  it('offers readable institution abbreviations without changing identity',()=>{
    expect(shortName('PENGADILAN AGAMA JAKARTA SELATAN')).toBe('PA JAKARTA SELATAN');
    expect(shortName("MAHKAMAH SYAR'IYAH BANDA ACEH")).toBe('MS BANDA ACEH');
  });
});
