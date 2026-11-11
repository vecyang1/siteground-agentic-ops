import assert from 'node:assert/strict';
import test from 'node:test';

import {
  normalizePlanId,
  parsePaymentMethodLabels,
  parseStatisticsText,
} from './_schema.js';


test('normalizePlanId accepts exact opaque ids and rejects path fragments', () => {
  assert.equal(normalizePlanId('EXAMPLEPLANID005'), 'EXAMPLEPLANID005');
  assert.throws(() => normalizePlanId('../billing/renew'), /provider plan id/i);
});


test('parseStatisticsText returns numeric web-space and inode rows', () => {
  const rows = parseStatisticsText(`
    Web Space 100 GB 86.4% 13.64 GB Used, 86.36 GB Free
    Inodes 600,000 41.9% 495,048 Used, 104,952 Free
  `);

  assert.deepEqual(rows, [
    { metric: 'web_space_limit', value: 100, unit: 'GB' },
    { metric: 'web_space_used', value: 13.64, unit: 'GB' },
    { metric: 'web_space_free', value: 86.36, unit: 'GB' },
    { metric: 'web_space_used_percent', value: 13.64, unit: 'percent' },
    { metric: 'inodes_limit', value: 600000, unit: 'count' },
    { metric: 'inodes_used', value: 495048, unit: 'count' },
    { metric: 'inodes_free', value: 104952, unit: 'count' },
    { metric: 'inodes_used_percent', value: 82.508, unit: 'percent' },
  ]);
});


test('parseStatisticsText includes program executions when present', () => {
  const rows = parseStatisticsText(`
    Web Space 100 GB 86.4% 18.9 GB Used, 81.1 GB Free
    Inodes 600,000 90.4% 542,722 Used, 57,278 Free
    Program Executions 4,000 / hour 15,899 peak
  `);

  assert.deepEqual(rows, [
    { metric: 'web_space_limit', value: 100, unit: 'GB' },
    { metric: 'web_space_used', value: 18.9, unit: 'GB' },
    { metric: 'web_space_free', value: 81.1, unit: 'GB' },
    { metric: 'web_space_used_percent', value: 18.9, unit: 'percent' },
    { metric: 'inodes_limit', value: 600000, unit: 'count' },
    { metric: 'inodes_used', value: 542722, unit: 'count' },
    { metric: 'inodes_free', value: 57278, unit: 'count' },
    { metric: 'inodes_used_percent', value: 90.454, unit: 'percent' },
    { metric: 'program_executions_limit', value: 4000, unit: 'COUNT' },
    { metric: 'program_executions_used', value: 15899, unit: 'COUNT' },
    { metric: 'program_executions_used_percent', value: 397.475, unit: 'percent' },
  ]);
});


test('parseStatisticsText ignores chart Y-axis zeros and extracts per-site breakdown', () => {
  const rows = parseStatisticsText(`
    Web Space 100 GB 15.85 GB Used, 84.15 GB Free
    example-main.com (6.38 GB) example-shop.com (966.00 MB) Free Space (84.15 GB)
    Inodes 600,000 451,870 Used, 148,130 Free
    example-main.com (168,693) example-shop.com (41,806) Free Inodes (148,130)
    Program Executions 4,000/Hour View By Select a Day 0 1,000 2,000 3,000 4,000
    03:23 AM Select All All Websites example-main.com (6513)
    CPU Seconds 4,000/Hour View By Select a Day 0 1,000 2,000 3,000 4,000
  `);

  assert.equal(rows.find((r) => r.metric === 'program_executions_used'), undefined);
  assert.deepEqual(rows.find((r) => r.metric === 'program_executions_limit'), {
    metric: 'program_executions_limit',
    value: 4000,
    unit: 'COUNT',
  });
  assert.deepEqual(rows.find((r) => r.metric === 'cpu_seconds_limit'), {
    metric: 'cpu_seconds_limit',
    value: 4000,
    unit: 'COUNT',
  });
  assert.deepEqual(rows.find((r) => r.metric === 'site_web_space:example-main.com'), {
    metric: 'site_web_space:example-main.com',
    value: 6.38,
    unit: 'GB',
  });
  assert.deepEqual(rows.find((r) => r.metric === 'site_web_space:example-shop.com'), {
    metric: 'site_web_space:example-shop.com',
    value: 966,
    unit: 'MB',
  });
  assert.deepEqual(rows.find((r) => r.metric === 'site_inodes:example-main.com'), {
    metric: 'site_inodes:example-main.com',
    value: 168693,
    unit: 'count',
  });
  assert.deepEqual(rows.find((r) => r.metric === 'site_inodes:example-shop.com'), {
    metric: 'site_inodes:example-shop.com',
    value: 41806,
    unit: 'count',
  });
});


test('parsePaymentMethodLabels excludes card endings from normal output', () => {
  const rows = parsePaymentMethodLabels([
    'Payment method Primary card PayPal ending at expires at',
    'Payment method Alternative card Visa ending at 9048 expires at 10/31',
  ]);

  assert.deepEqual(rows, [
    { role: 'Primary', method: 'card', brand: 'PayPal', expires: '' },
    { role: 'Alternative', method: 'card', brand: 'Visa', expires: '10/31' },
  ]);
  assert.equal(JSON.stringify(rows).includes('9048'), false);
});
