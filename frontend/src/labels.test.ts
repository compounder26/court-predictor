import {existsSync, readFileSync} from 'node:fs';
import {it,expect} from 'vitest';
import {caseLabel,provinceLabel,provinceLabels,resolveCourt,courtLabel} from './labels';

const deploymentCatalog = new URL('../../data/catalog.json', import.meta.url);

it('Indonesian court selection preserves the canonical model identity',()=>{
  const court={court_name:'PENGADILAN NEGERI BANDA ACEH'};
  expect(resolveCourt([court],'Pengadilan Negeri BANDA ACEH')).toBe(court);
  expect(resolveCourt([court],court.court_name)).toBe(court);
  expect(courtLabel('PENGADILAN AGAMA JAKARTA SELATAN')).toBe('Pengadilan Agama JAKARTA SELATAN');
  expect(courtLabel("MAHKAMAH SYAR'IYAH BANDA ACEH")).toBe("Mahkamah Syar'iyah BANDA ACEH");
});

it('preserves a case type and translates a known province', () => {
  expect(caseLabel('Perbuatan Melawan Hukum')).toBe('Perbuatan Melawan Hukum');
  expect(provinceLabel('Jawa Timur')).toBe('East Java');
});

it.skipIf(!existsSync(deploymentCatalog))('the deployed catalog has labels for its full coverage', () => {
  const catalog=JSON.parse(readFileSync(deploymentCatalog,'utf8'));
  const classes=new Set<string>();
  for(const court of catalog.courts) {
    for(const training of Object.values(court.training) as {classifications:string[];province:string}[]) {
      training.classifications.forEach(label=>classes.add(label));
      expect(provinceLabels[training.province]).toBeDefined();
    }
    expect(courtLabel(court.court_name)).not.toMatch(/Religious Court|District Court|Sharia Court/);
  }
  for(const label of classes) expect(caseLabel(label)).toBe(label);
});
