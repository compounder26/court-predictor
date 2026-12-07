export type Training = {n:number;province:string;court_class:string;classifications:string[]};
export type Court = {court_name:string;court_type:string;court_level:string;province:string|null;
  latitude:number|null;longitude:number|null;coordinates_source_url:string|null;coordinates_basis:string;
  coordinate_evidence?:string;training:Record<string,Training>;supported_checkpoints:number[]};
export type Family = 'cox'|'rsf'|'km'|'loglogistic_aft';
export type Support = {available:boolean;reason:string;test_n:number};
export type Model = {family:Family;checkpoint:number;window:number;arm:string;support:Record<string,Record<string,Support>>};
export type Meta = {checkpoints:number[];windows:number[];courts:Court[];coverage:Record<string,number>;today:string;models:Model[];coordinates:number;catalog_created_utc:string};
export type Effect = {feature:string;coefficient:number;ratio:number|null;ratio_type:string;unit:string;raw_increment:number;comparison_scope:'encoded_component';lower:number|null;upper:number|null;active:boolean;uncertainty:string};
export type ConfidenceInterval = {available:boolean;informative?:boolean;reason?:string;confidence_level?:number;method?:string;approximate?:boolean;band_method?:string;scope?:string;coverage_claim?:string;joint_coverage_supported?:boolean;
  median_lower_days?:number|null;median_upper_days?:number|null;median_lower_beyond_window?:boolean;median_upper_beyond_window?:boolean;
  judgment_probability_lower?:number;judgment_probability_upper?:number;conditioning?:string[];successful_replicates?:number|null};
export type Prediction = {court_name:string;case_classification:string;curve:{day:number;survival:number;lower?:number;upper?:number}[];
  model:{family:Family;checkpoint:number;window:number;arm:string;sha256:string;parameters:Record<string,unknown>;exploratory:boolean};
  summary:{median_days:number|null;median_total_days:number|null;median_date:string|null;judgment_probability:number;window:number;confidence_interval:ConfidenceInterval};
  effects:Effect[];references:Record<string,string>;training_cases:number;support:Support;limitations:string[]};
export async function getJSON<T>(url:string, options?:RequestInit):Promise<T> {
  const response = await fetch(url,options);
  const body = await response.json();
  if(!response.ok) {
    const detail = typeof body.detail === 'string' ? body.detail : body.detail?.map((x:{msg:string})=>x.msg).join('; ');
    throw new Error(detail || 'The request failed. Please try again.');
  }
  return body as T;
}
