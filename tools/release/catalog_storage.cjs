// Official wxcloud/COS transport. Input and credentials stay in process memory;
// stdout contains counts only. No prefix deletion or public bucket policy edits.
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
console.log = console.error = console.warn = () => {};

async function main(input) {
  const executable = process.env.PATH.split(path.delimiter)
    .map(dir => path.join(dir, 'wxcloud')).find(file => fs.existsSync(file));
  if (!executable) throw Error('catalog_storage_sdk_unavailable');
  const root = path.resolve(fs.realpathSync(executable), '../..');
  const logger = require(path.join(root, 'lib/utils/log')).logger;
  for (const method of ['debug', 'info', 'warn', 'error', 'log']) logger[method] = () => {};
  const localRequire = createRequire(path.join(root, 'package.json'));
  const { CloudAPI } = localRequire('@wxcloud/core');
  const { appid } = await require(path.join(root, 'lib/utils/auth')).readLoginState();
  require(path.join(root, 'lib/api/adapter')).initCloudAPI(appid);
  require(path.join(root, 'lib/api/common')).setApiCommonParameters({ region: 'ap-shanghai' });
  const envs = await Promise.all([
    CloudAPI.tcbGetEnvironments({}),
    CloudAPI.tcbDescribeWxCloudBaseRunEnvs({ allRegions: true }),
  ]);
  const env = envs.flatMap(result => result.envList || []).find(row => row.envId === input.env);
  const storage = env?.storages?.[0];
  if (!storage?.bucket || !storage?.region) throw Error('catalog_storage_environment');
  if (input.mode === 'probe') return { ready: true, storageFields: Object.keys(storage) };
  if (!['delete', 'verify', 'inventory'].includes(input.mode) ||
      !Array.isArray(input.objects) || input.objects.length > 5000) throw Error('catalog_storage_input');
  const objects = input.objects;
  const keys = objects.map(row => row.path);
  if (new Set(keys).size !== keys.length) throw Error('catalog_storage_duplicate');
  for (const row of objects) {
    if (typeof row.path !== 'string' || !/^[A-Za-z0-9._/-]{1,500}$/.test(row.path) ||
        row.path.split('/').some(part => !part || part === '.' || part === '..'))
      throw Error('catalog_storage_path');
    for (const ref of row.refs || []) {
      if (ref.startsWith('cloud://') && ref !== `cloud://${input.env}.${storage.bucket}/${row.path}`)
        throw Error('catalog_storage_resource');
    }
  }
  const COS = localRequire('cos-nodejs-sdk-v5');
  const { getAuthorizationThunk } = require(path.join(root, 'lib/utils/storage'));
  const cos = new COS({ getAuthorization: await getAuthorizationThunk(storage) });
  const scope = { Bucket: storage.bucket, Region: storage.region };
  let abandonedChecked = 0;
  if (input.mode === 'delete' || input.mode === 'inventory') {
    for (const row of objects.filter(row => row.abandoned_upload)) {
      const head = async () => {
        try {
          const value = await cos.headObject({ ...scope, Key: row.path });
          const headers = value.headers || {};
          const modified = Date.parse(headers['last-modified']);
          if (!Number.isFinite(modified) || modified >= Date.now() - 86400000)
            throw Error('catalog_storage_abandoned_recent');
          return JSON.stringify([headers.etag, headers['content-length'], headers['last-modified']]);
        } catch (error) {
          if (error.statusCode === 404) return 'absent';
          throw error;
        }
      };
      const first = await head();
      await new Promise(resolve => setTimeout(resolve, 1000));
      if (await head() !== first) throw Error('catalog_storage_abandoned_changed');
      abandonedChecked += 1;
    }
  }
  if (input.mode === 'delete') {
    for (let offset = 0; offset < keys.length; offset += 100) {
      const result = await cos.deleteMultipleObject({ ...scope,
        Objects: keys.slice(offset, offset + 100).map(Key => ({ Key })) });
      if (result.Error?.length) throw Error('catalog_storage_delete_rejected');
    }
  }
  let absent = 0;
  for (let offset = 0; offset < keys.length; offset += 8) {
    await Promise.all(keys.slice(offset, offset + 8).map(async Key => {
      let missing = false;
      try { await cos.headObject({ ...scope, Key }); }
      catch (error) {
        if (error.statusCode !== 404) throw Error('catalog_storage_head_failed');
        missing = true;
      }
      const listing = await cos.getBucket({ ...scope, Prefix: Key, MaxKeys: 1000 });
      if (listing.IsTruncated === 'true' || listing.IsTruncated === true)
        throw Error('catalog_storage_list_truncated');
      const exists = (listing.Contents || []).some(row => row.Key === Key);
      if (input.mode !== 'inventory' && (exists || !missing))
        throw Error('catalog_storage_late_object');
      if (missing) absent += 1;
    }));
  }
  if (input.mode !== 'inventory' && absent !== keys.length) throw Error('catalog_storage_not_absent');
  return { checked: keys.length, absent, present: keys.length - absent, abandonedChecked,
    headVerified: true, exactPrefixVerified: true };
}

let input;
try { input = JSON.parse(fs.readFileSync(0, 'utf8')); }
catch { process.exitCode = 1; }
if (input) main(input).then(result => process.stdout.write(JSON.stringify(result) + '\n'))
  .catch(error => {
    const code = /^catalog_storage_[a-z_]+$/.test(error.message) ? error.message : 'catalog_storage_failed';
    process.stdout.write(JSON.stringify({ error: code }) + '\n');
    process.exitCode = 1;
  });
