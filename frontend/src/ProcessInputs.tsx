import {fields} from './processFields';

const optionalFields = new Set([
  'earliest_day_recorded_judge_count',
  'first_hearing_setting_delay_days',
]);

type Props = {
  age: number | null;
  checkpoint: number;
  values: Record<string, string>;
  onChange: (key: string, value: string) => void;
};

export default function ProcessInputs({age, checkpoint, values, onChange}: Props) {
  return <>
    <div className="checkpoint-notice">
      <strong>Count records through day {checkpoint}.</strong>
      <p>{age === checkpoint
        ? 'Include records from registration through the end of this day, using only information known then.'
        : `The case is now ${age} days old. Use only records known by the end of day ${checkpoint}.`}</p>
    </div>
    <p className="help">The examples below use fictional values.</p>
    <div className="process-grid">
      {fields.map(({key, label, help, example}) => {
        const optional = optionalFields.has(key);
        return <div key={key}>
          <label htmlFor={key}>{label} {optional && <span className="optional">optional</span>}</label>
          <input
            id={key}
            type="number"
            min={key === 'earliest_day_recorded_judge_count' ? 1 : 0}
            max={key === 'first_hearing_setting_delay_days' ? checkpoint : undefined}
            step={key.includes('_idr_') ? 'any' : 1}
            required={!optional}
            placeholder={optional ? 'Unknown' : 'Enter observed value'}
            value={values[key] ?? ''}
            onChange={event => onChange(key, event.target.value)}
          />
          <p className="help">{help}</p>
          <p className="help">{example}</p>
        </div>;
      })}
    </div>
    <p className="help">Enter 0 only when the records show none or a zero amount. Leave optional fields blank when unknown.</p>
  </>;
}
