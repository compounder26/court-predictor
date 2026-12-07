export const fields = [
  {
    key: 'history_event_count_to_date', label: 'Case history entries',
    help: 'In the Case history tab, count each dated row from registration through the checkpoint. Keep separate rows with the same date.',
    example: 'Four rows on day 0 and three on day 4 give 7 entries. A row after the checkpoint is out of scope.',
  },
  {
    key: 'past_scheduled_hearing_day_count', label: 'Different hearing dates recorded',
    help: 'In the Hearing schedule tab, count the distinct hearing dates from registration through the checkpoint.',
    example: 'Two rows for day 8 and one for day 12 give 2 distinct dates.',
  },
  {
    key: 'past_scheduled_hearing_row_count', label: 'Hearing schedule entries',
    help: 'Count each Hearing schedule row dated from registration through the checkpoint, regardless of the agenda.',
    example: 'Two rows for day 8 and one for day 12 give 3 entries.',
  },
  {
    key: 'earliest_day_recorded_judge_count', label: 'Judges on the first appointment date',
    help: 'In Assignments and orders, count judge positions on the earliest appointment date through the checkpoint. Include the presiding judge. Exclude clerks and later appointments. Leave blank if the first roster is missing or unclear.',
    example: 'One presiding judge and two member judges on the first appointment date give a count of 3.',
  },
  {
    key: 'all_ledger_income_idr_to_date', label: 'Court-cost money received (IDR)',
    help: 'In the Court costs tab, add the money received through the checkpoint, including the initial deposit and later receipts. Use transaction amounts and skip running balances.',
    example: 'A deposit of IDR 500,000 and a later receipt of IDR 225,000 give 725000.',
  },
  {
    key: 'all_ledger_outflow_idr_to_date', label: 'Court-cost money paid out (IDR)',
    help: 'Add the money paid out through the checkpoint. Include each recorded refund once, using the transaction amounts.',
    example: 'Payments of IDR 125,000 and IDR 100,000 plus a refund of IDR 50,000 give 275000.',
  },
  {
    key: 'all_ledger_transaction_count_to_date', label: 'Court-cost transaction entries',
    help: 'Count each dated transaction through the checkpoint, including deposits, payments, refunds and zero amounts. Skip headers and totals.',
    example: 'Two receipts, two payments and one refund give 5 entries.',
  },
  {
    key: 'first_hearing_setting_delay_days', label: 'Days until the first hearing date was set',
    help: 'In Assignments and orders, count calendar days from registration to the order that set the first hearing date. Leave blank if the order was missing or had yet to be made at the checkpoint.',
    example: 'An order on day 2 scheduling the hearing for day 8 gives a delay of 2 days.',
  },
] as const;
