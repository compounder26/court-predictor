import type {ConfidenceInterval} from './api';

const days = new Intl.NumberFormat('en-US',{maximumFractionDigits:1});
export function medianInterval(ci:ConfidenceInterval,window:number):string {
  if(!ci.available) return 'Not available yet';
  if(ci.informative===false) return 'Not identified';
  if(ci.median_lower_days==null) return `Beyond ${window} days`;
  if(ci.median_upper_days==null) return `${days.format(ci.median_lower_days)} to beyond ${window} days`;
  return `${days.format(ci.median_lower_days)}–${days.format(ci.median_upper_days)} days`;
}
export function intervalExplanation(ci:ConfidenceInterval):string {
  if(ci.available&&ci.informative===false) return 'The fitted data provide too little information to give a useful interval for these inputs.';
  if(ci.available) return 'Describes uncertainty in the estimated median. Individual judgment dates can fall outside it.';
  if(ci.reason==='insufficient_calendar_blocks'||ci.reason==='too_few_calendar_blocks') return 'Too few filing periods to estimate a reliable interval for this court.';
  if(ci.reason==='insufficient_court_cases') return 'Too few development cases to estimate a reliable interval for this court.';
  return 'The offline uncertainty analysis is not complete.';
}
