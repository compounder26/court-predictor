import {describe,it,expect} from 'vitest';
import {medianInterval,intervalExplanation} from './uncertainty';

describe('prediction confidence interval wording',()=>{
  it('keeps unbounded endpoints distinct from finite dates',()=>{
    expect(medianInterval({available:true,median_lower_days:12,median_upper_days:28},90)).toBe('12–28 days');
    expect(medianInterval({available:true,median_lower_days:12,median_upper_days:null},90)).toBe('12 to beyond 90 days');
    expect(medianInterval({available:true,median_lower_days:null,median_upper_days:null},90)).toBe('Beyond 90 days');
    expect(medianInterval({available:false,reason:'scientific_validation_pending'},90)).toBe('Not available yet');
  });
  it('distinguishes uninformative bounds from beyond-window medians',()=>{
    const ci={available:true,informative:false,median_lower_days:1,median_upper_days:null};
    expect(medianInterval(ci,90)).toBe('Not identified');
    expect(intervalExplanation(ci)).toContain('too little information');
  });
  it('explains sparse-court and incomplete scientific analysis separately',()=>{
    expect(intervalExplanation({available:false,reason:'insufficient_calendar_blocks'})).toContain('filing periods');
    expect(intervalExplanation({available:false,reason:'scientific_validation_pending'})).toContain('not complete');
    expect(intervalExplanation({available:true})).toContain('estimated median');
  });
});
