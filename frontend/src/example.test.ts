import {describe, it, expect} from 'vitest';
import {syntheticExample} from './example';
import {fields} from './processFields';

describe('Synthetic worked example', () => {
  it('fills every process field without a registration date or case link', () => {
    expect(syntheticExample).toMatchObject({checkpoint: 15, family: 'cox', window: 180});
    expect(Object.keys(syntheticExample.values).sort()).toEqual(fields.map(field => field.key).sort());
    expect(syntheticExample).not.toHaveProperty('registered');
    expect(syntheticExample).not.toHaveProperty('url');
    const values = syntheticExample.values;
    expect(Number(values.past_scheduled_hearing_day_count)).toBeLessThanOrEqual(Number(values.past_scheduled_hearing_row_count));
    expect(Number(values.first_hearing_setting_delay_days)).toBeLessThanOrEqual(syntheticExample.checkpoint);
  });
});
