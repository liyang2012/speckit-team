import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { runReadOnlyBatch } from './browser_batch.mjs';

const cases = () => ['first', 'second'].map(instanceId => ({
  id: 'TC-001', instanceId, input: { product: 'synthetic-1' }, observationGroup: 'one-query',
  checks: [{ id: 'TC-001-A1', pointer: '/id', expected: 'synthetic-1' }, { id: 'TC-001-A2', pointer: '/name', expected: 'independent-name' }]
}));
async function isolated(t) {
  const dir = await mkdtemp(join(tmpdir(), 'qa-browser-batch-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  return join(dir, 'observations');
}
function adapter(value = { id: 'synthetic-1', name: 'independent-name' }) {
  return { readOnly: true, calls: 0, identity: async () => 'synthetic-store', async observe() {
    this.calls++; return { identity: 'synthetic-store', data: value };
  } };
}
test('explicit shared observation executes once and preserves every check', async t => {
  const a = adapter(), outputDir = await isolated(t);
  const result = await runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir });
  assert.equal(a.calls, 1);
  assert.equal(result.instances.length, 2);
  assert.equal(result.metrics.reused, 1);
  assert.equal(result.instances.flatMap(x => x.checks).length, 4);
  assert.ok(result.instances.every(x => x.checks.every(c => c.status === 'passed')));
  assert.equal(result.acceptance, 'requires_manifest_verification');
  assert.equal(JSON.parse(await readFile(join(outputDir, 'observations.json'))).kind, 'browser_batch_observations');
});
test('fresh observations are default and no cache crosses batches', async t => {
  const a = adapter(), rows = cases().map(({ observationGroup, ...x }) => x);
  await runReadOnlyBatch({ adapter: a, cases: rows, expectedIdentity: 'synthetic-store', outputDir: await isolated(t) });
  assert.equal(a.calls, 2);
  await runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir: await isolated(t) });
  assert.equal(a.calls, 3);
});
test('wrong object and absent fields fail deterministic assertions', async t => {
  const result = await runReadOnlyBatch({ adapter: adapter({ id: 'other' }), cases: cases(), expectedIdentity: 'synthetic-store', outputDir: await isolated(t) });
  assert.ok(result.instances.every(x => x.checks.every(c => c.status === 'failed')));
});
test('identity change stops subsequent browser interactions', async t => {
  const a = adapter();
  a.identity = async () => 'other-store';
  const result = await runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir: await isolated(t) });
  assert.equal(a.calls, 0);
  assert.ok(result.instances.every(x => x.checks.every(c => c.status === 'blocked')));
});
test('different inputs in a shared group rejected before touching browser', async t => {
  const a = adapter(), rows = cases(); rows[1].input.product = 'other';
  await assert.rejects(runReadOnlyBatch({ adapter: a, cases: rows, expectedIdentity: 'synthetic-store', outputDir: await isolated(t) }), /identical input/);
  assert.equal(a.calls, 0);
});
test('malformed assertion identifiers rejected before touching browser', async t => {
  const a = adapter(), rows = cases(); rows[0].checks[0].id = 'TC-001-Anything';
  await assert.rejects(runReadOnlyBatch({ adapter: a, cases: rows, expectedIdentity: 'synthetic-store', outputDir: await isolated(t) }), /Invalid or duplicate assertion/);
  assert.equal(a.calls, 0);
});
test('existing outputs and undeclared writable adapter are rejected', async t => {
  const a = adapter(), outputDir = await isolated(t);
  await runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir });
  await assert.rejects(runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir }), /EEXIST/);
  a.readOnly = false;
  await assert.rejects(runReadOnlyBatch({ adapter: a, cases: cases(), expectedIdentity: 'synthetic-store', outputDir: await isolated(t) }), /reviewed read-only/);
});
