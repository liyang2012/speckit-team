#!/usr/bin/env node
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';

const source = process.env.GITNEXUS_ROOT;
assert.ok(source, 'Set GITNEXUS_ROOT to the installed or isolated runtime');
const here = path.dirname(fileURLToPath(import.meta.url));
const full = path.join(here, 'patches/gitnexus@1.6.12.patch');
const legacy = path.join(here, 'patches/legacy/gitnexus@1.6.12-before-mybatis-plus.patch');
const preFrontend = path.join(here, 'patches/legacy/gitnexus@1.6.12-before-frontend-http.patch');
const root = await fs.mkdtemp(path.join(os.tmpdir(), 'gitnexus-plus-install-'));
const command = (cmd, args, cwd) => spawnSync(cmd, args, { cwd, encoding: 'utf8' });
function success(result) {
    assert.equal(result.status, 0, result.stdout + result.stderr);
}
async function clone(from, name) {
    const target = path.join(root, name);
    await fs.mkdir(target);
    await fs.cp(path.join(from, 'dist'), path.join(target, 'dist'), { recursive: true });
    await fs.copyFile(path.join(from, 'package.json'), path.join(target, 'package.json'));
    return target;
}
const install = (target, flags = []) => command('bash', [path.join(here, 'apply-patch.sh'), '--root', target, ...flags], here);
const digest = async (target) => {
    const hash = createHash('sha256');
    for (const file of (await fs.readdir(path.join(target, 'dist'), { recursive: true })).sort()) {
        const abs = path.join(target, 'dist', file);
        if ((await fs.stat(abs)).isFile()) {
            hash.update(file).update(await fs.readFile(abs));
        }
    }
    return hash.digest('hex');
};
try {
    const baseline = await clone(source, 'official');
    const applied = command('git', ['apply', '--reverse', '--check', full], baseline).status === 0 ? full : legacy;
    success(command('git', ['apply', '--reverse', applied], baseline));
    for (const [name, previous] of [['fresh', null], ['previous-plus', legacy], ['previous-frontend', preFrontend]]) {
        const target = await clone(baseline, name);
        if (previous) {
            success(command('git', ['apply', previous], target));
        }
        const before = await digest(target);
        assert.equal(install(target, ['--check']).status, 2, `${name}: pending update`);
        assert.equal(await digest(target), before, `${name}: check is read-only`);
        success(install(target));
        success(command('git', ['apply', '--reverse', '--check', full], target));
        assert.equal((await fs.readdir(path.join(target, '.gitnexus-patch-backups'))).length, 1);
        const after = await digest(target);
        success(install(target));
        success(install(target, ['--check']));
        assert.equal(await digest(target), after, `${name}: repeat is idempotent`);
        console.log(`PASS: ${name}, pending check, backup, install, full integrity, idempotence`);
    }
    const conflict = await clone(baseline, 'conflict');
    success(command('git', ['apply', legacy], conflict));
    const mapper = path.join(conflict, 'dist/core/group/extractors/mybatis-extractor.js');
    await fs.writeFile(mapper, (await fs.readFile(mapper, 'utf8')).replace('XML_SCAN_GLOB', 'UNRECOGNIZED_CHANGE'));
    const before = await digest(conflict);
    assert.notEqual(install(conflict).status, 0, 'unknown same-file modification must fail');
    assert.equal(await digest(conflict), before, 'conflicting installation must remain unchanged');
    console.log('PASS: conflict rejection leaves all runtime files unchanged');
} finally {
    await fs.rm(root, { recursive: true, force: true });
}
