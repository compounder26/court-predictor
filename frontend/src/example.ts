// The court and classification are catalog categories. The profile is fictional.
export const syntheticExample = {
  courtName: 'PENGADILAN NEGERI SURABAYA',
  classification: 'Perbuatan Melawan Hukum',
  checkpoint: 15,
  family: 'cox' as const,
  window: 180,
  values: {
    history_event_count_to_date: '11',
    past_scheduled_hearing_day_count: '2',
    past_scheduled_hearing_row_count: '3',
    earliest_day_recorded_judge_count: '3',
    all_ledger_income_idr_to_date: '725000',
    all_ledger_outflow_idr_to_date: '275000',
    all_ledger_transaction_count_to_date: '5',
    first_hearing_setting_delay_days: '2',
  },
};
