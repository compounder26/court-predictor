export const caseLabel=(value:string)=>value;
export const provinceLabels:Record<string,string>={'Aceh':'Aceh','Sumatera Utara':'North Sumatra','Sumatera Barat':'West Sumatra','Riau':'Riau','Jambi':'Jambi','Sumatera Selatan':'South Sumatra','Bengkulu':'Bengkulu','Lampung':'Lampung','Kepulauan Bangka Belitung':'Bangka Belitung Islands','Bangka Belitung':'Bangka Belitung Islands','Kepulauan Riau':'Riau Islands','DKI Jakarta':'Jakarta','Jawa Barat':'West Java','Jawa Tengah':'Central Java','Daerah Istimewa Yogyakarta':'Special Region of Yogyakarta','DI Yogyakarta':'Special Region of Yogyakarta','Jawa Timur':'East Java','Banten':'Banten','Bali':'Bali','Nusa Tenggara Barat':'West Nusa Tenggara','Nusa Tenggara Timur':'East Nusa Tenggara','Kalimantan Barat':'West Kalimantan','Kalimantan Tengah':'Central Kalimantan','Kalimantan Selatan':'South Kalimantan','Kalimantan Timur':'East Kalimantan','Kalimantan Utara':'North Kalimantan','Sulawesi Utara':'North Sulawesi','Sulawesi Tengah':'Central Sulawesi','Sulawesi Selatan':'South Sulawesi','Sulawesi Tenggara':'Southeast Sulawesi','Gorontalo':'Gorontalo','Sulawesi Barat':'West Sulawesi','Maluku':'Maluku','Maluku Utara':'North Maluku','Papua Barat':'West Papua','Papua Barat Daya':'Southwest Papua','Papua':'Papua','Papua Selatan':'South Papua','Papua Tengah':'Central Papua','Papua Pegunungan':'Highland Papua'};
export const provinceLabel=(value:string|null)=>value?(provinceLabels[value]||value):'Province unavailable';
export function courtLabel(name:string):string {
  return name.replace(/^PTA /,'Pengadilan Tinggi Agama ').replace(/^PENGADILAN MILITER TINGGI /,'Pengadilan Militer Tinggi ').replace(/^PENGADILAN MILITER UTAMA /,'Pengadilan Militer Utama ')
    .replace(/^PENGADILAN MILITER /,'Pengadilan Militer ').replace(/^PENGADILAN TINGGI AGAMA /,'Pengadilan Tinggi Agama ')
    .replace(/^PENGADILAN TINGGI /,'Pengadilan Tinggi ').replace(/^PENGADILAN AGAMA /,'Pengadilan Agama ')
    .replace(/^PENGADILAN NEGERI /,'Pengadilan Negeri ').replace(/^MAHKAMAH SYAR[I']*YAH /,"Mahkamah Syar'iyah ")
    .replace(/^PENGADILAN TATA USAHA NEGARA /,'Pengadilan Tata Usaha Negara ').replace(/^PTTUN /,'Pengadilan Tinggi Tata Usaha Negara ')
    .replace(/^PTUN /,'Pengadilan Tata Usaha Negara ');
}
export const sourceLabels:Record<string,string>={court_name:'Court',court_type:'Court type',province:'Province',court_class:'Court class',case_classification:'Case type',history_event_count_to_date:'Procedural history entries',past_scheduled_hearing_day_count:'Recorded hearing days',past_scheduled_hearing_row_count:'Recorded hearing entries',earliest_day_recorded_judge_count:'Earliest recorded judge seats',all_ledger_income_idr_to_date:'Recorded ledger income',all_ledger_outflow_idr_to_date:'Recorded ledger outflow',all_ledger_transaction_count_to_date:'Ledger transactions',first_hearing_setting_delay_days:'First-hearing setting delay'};
export function resolveCourt<T extends {court_name:string}>(courts:T[],query:string):T|undefined {
  const value=query.trim().toLowerCase();
  return courts.find(c=>c.court_name.toLowerCase()===value||courtLabel(c.court_name).toLowerCase()===value);
}
export function categoryLabel(field:string,value:string):string {
  return field==='court_name'?courtLabel(value):field==='province'?provinceLabel(value):field==='case_classification'?caseLabel(value):value==='__UNKNOWN__'?'Unknown':value;
}
export function featureLabel(name:string):string {
  const plain=name.replace(/^(category|numeric|missing)__/,'');const at=plain.indexOf('=');
  const field=at<0?plain:plain.slice(0,at);
  return (name.startsWith('missing__')?'Unknown-value indicator: ':'')+(sourceLabels[field]||field)+(at<0?'':`: ${categoryLabel(field,plain.slice(at+1))}`);
}
export function effectUnit(effect:{feature:string;raw_increment:number},references:Record<string,string>):string {
  const plain=effect.feature.replace(/^(category|numeric|missing)__/,'');
  if(effect.feature.startsWith('category__')) {
    const field=plain.slice(0,plain.indexOf('='));
    return `Encoded 0→1 component; coding reference: ${categoryLabel(field,references[field]||'Unknown')}; other columns held fixed`;
  }
  const amount=plain.includes('_idr_');
  const representation=effect.feature.startsWith('missing__')?'unknown-value indicator':amount?'log1p IDR amount':(sourceLabels[plain]||plain);
  return `1 fitting SD (${Number(effect.raw_increment.toPrecision(5))}) of ${representation}`;
}
