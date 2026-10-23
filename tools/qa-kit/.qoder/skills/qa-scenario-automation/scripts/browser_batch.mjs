/** Run a bound, reviewed read-only browser adapter without per-step model calls.
 * Output is observation evidence, not a team manifest or an approval record.
 * The caller owns its browser session and site-specific selectors.
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { isDeepStrictEqual } from 'node:util';
import { performance } from 'node:perf_hooks';

function pointer(value, expression) {
  if (expression === '') return value;
  if (typeof expression !== 'string' || !expression.startsWith('/')) throw new Error('Invalid JSON pointer');
  for (const piece of expression.slice(1).split('/')) {
    const key = piece.replace(/~1/g, '/').replace(/~0/g, '~');
    if (value === null || typeof value !== 'object' || !Object.hasOwn(value, key)) throw new Error('Missing observed field');
    value = value[key];
  }
  return value;
}

export async function runReadOnlyBatch({ adapter, cases, expectedIdentity, outputDir }) {
  if (adapter?.readOnly !== true || typeof adapter.identity !== 'function' || typeof adapter.observe !== 'function') {
    throw new Error('A reviewed read-only adapter with identity/observe is required');
  }
  if (typeof expectedIdentity !== 'string' || !expectedIdentity.trim() || !Array.isArray(cases) || !cases.length || cases.length > 1000) {
    throw new Error('Explicit identity and bounded cases are required');
  }
  const ids = new Set(), groups = new Map();
  for (const item of cases) {
    if (!/^TC-\d+$/.test(item.id) || !/^[A-Za-z0-9_-]{1,80}$/.test(item.instanceId)) throw new Error('Invalid case/instance');
    const id = `${item.id}-${item.instanceId}`;
    if (ids.has(id)) throw new Error('Duplicate case instance');
    ids.add(id);
    if (!Array.isArray(item.checks) || !item.checks.length) throw new Error('Independent checks are required');
    const aids = new Set();
    for (const check of item.checks) {
      if (typeof check.id !== 'string' || !new RegExp(`^${item.id}-A[1-9][0-9]*$`).test(check.id) || aids.has(check.id) || !Object.hasOwn(check, 'expected') || typeof check.pointer !== 'string' || (check.pointer && !check.pointer.startsWith('/'))) throw new Error('Invalid or duplicate assertion');
      aids.add(check.id);
    }
    if (item.observationGroup !== undefined) {
      if (!/^[A-Za-z0-9_-]{1,80}$/.test(item.observationGroup)) throw new Error('Invalid observation group');
      const signature = JSON.stringify(item.input);
      if (groups.has(item.observationGroup) && groups.get(item.observationGroup) !== signature) throw new Error('One observation group must use identical input');
      groups.set(item.observationGroup, signature);
    }
  }
  await mkdir(outputDir); // Existing output is never overwritten; parent is caller-owned.
  const started = performance.now(), cache = new Map();
  const output = { kind: 'browser_batch_observations', acceptance: 'requires_manifest_verification', startedAt: new Date().toISOString(), instances: [], metrics: { observations: 0, reused: 0 } };
  let sessionLost = false;
  for (const item of cases) {
    let observation, issue, observedAt;
    const reused = !sessionLost && item.observationGroup !== undefined && cache.has(item.observationGroup);
    if (sessionLost) issue = 'IdentityChanged';
    else if (reused) {
      ({ observation, issue, observedAt } = cache.get(item.observationGroup));
      output.metrics.reused += 1;
    } else {
      observedAt = new Date().toISOString();
      try {
        if (await adapter.identity() !== expectedIdentity) {
          sessionLost = true;
          issue = 'IdentityChanged';
        } else {
          output.metrics.observations += 1;
          observation = await adapter.observe(item.input);
          if (observation?.identity !== expectedIdentity) {
            sessionLost = true;
            issue = 'IdentityChanged';
          }
        }
      } catch {
        issue = 'ObservationFailed'; // Do not leak URLs, tokens or raw exceptions.
      }
      if (item.observationGroup !== undefined) cache.set(item.observationGroup, { observation, issue, observedAt });
    }
    const checks = item.checks.map(check => {
      let actual = null, status = issue ? 'blocked' : 'failed';
      if (!issue) {
        try {
          actual = pointer(observation.data, check.pointer);
          status = isDeepStrictEqual(actual, check.expected) ? 'passed' : 'failed';
        } catch { /* Missing fields fail; they never equal a default expected value. */ }
      }
      return { id: check.id, expected: check.expected, actual, status };
    });
    const row = { id: item.id, instanceId: item.instanceId, observedAt: observedAt ?? null, observationGroup: item.observationGroup ?? null, reused, issue: issue ?? null, checks };
    await writeFile(join(outputDir, `${item.id}-${item.instanceId}.json`), JSON.stringify(row, null, 2) + '\n', { flag: 'wx' });
    output.instances.push(row);
  }
  output.finishedAt = new Date().toISOString();
  output.metrics.executionSeconds = (performance.now() - started) / 1000;
  await writeFile(join(outputDir, 'observations.json'), JSON.stringify(output, null, 2) + '\n', { flag: 'wx' });
  return output;
}
