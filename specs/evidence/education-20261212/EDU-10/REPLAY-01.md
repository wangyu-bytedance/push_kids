# EDU-10 首轮基线复现 01

来自 [EVD-10-BASELINE-01](EVD-10-BASELINE-01.md)。以下为本轮在仓库根目录执行的内联命令。B、D 仅使用本地 Docker Desktop 缓存的指定镜像、自建临时实例、随机密码和本机随机端口，无宿主数据挂载，没有使用已配置的数据库。临时实例退出时删除。仅在具备同等隔离条件的电脑复现。A 在本机核对受控文件，只输出统计和摘要。C 对仓库开发库只读，升级只在新建临时目录执行。末项猜测的表名 `media_assets` 没有返回列，真实媒体模型见基线记录。D 捕获差异供分库记录，不能以脚本退出码替代每库结果。

```bash
git rev-parse HEAD
git branch --show-current
PYTHONDONTWRITEBYTECODE=1 .venv/bin/alembic heads
```

## A · 受控素材完整性

```bash
.venv/bin/python -B - <<'PY'
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image

def digest(path):
    with path.open('rb') as f:
        return sha256(f.read()).hexdigest()

pub = json.loads(Path('specs/references/education-20261212/CORE-CASE-ASSETS.json').read_text())
manifest = Path(pub['local_manifest_path'])
assert digest(manifest) == pub['local_manifest_sha256']
local = json.loads(manifest.read_text())
rows = {x['asset_id']: x for x in pub['assets']}
paths = {x['asset_id']: Path(x['path']) for x in local['assets']}
assert len(rows) == len(paths) == len(pub['assets']) == len(local['assets']) == 66
assert set(rows) == set(paths) and len({x['sha256'] for x in rows.values()}) == 66
for x in local['assets']:
    k = x['asset_id']
    assert all(rows[k][f] == x[f] for f in ['sha256','width','height','bytes','group','role'])
    p = paths[k]
    assert p.is_file() and p.stat().st_size == x['bytes'] and digest(p) == x['sha256'], k
    with Image.open(p) as im:
        im.load()
        assert im.size == (x['width'], x['height']), k
pdf = Path(local['pdf']['path'])
assert digest(pdf) == local['pdf']['sha256'] == pub['pdf_source']['sha256']
assert pdf.stat().st_size == local['pdf']['bytes'] == pub['pdf_source']['bytes']
assert len(local['historical_aliases']) == len(pub['aliases']) == 2
assert {x['asset_id'] for x in local['historical_aliases']} == {'MATH-NEW-01','MATH-NEW-02'}
for x in local['historical_aliases']:
    k = x['asset_id']
    match, = [a for a in pub['aliases'] if a['asset_id'] == k]
    assert not match['count_as_new_case'] and match['status'] == 'PIXEL_DUPLICATE'
    p = Path(x['path'])
    assert digest(p) == x['sha256'] == match['sha256'] != rows[k]['sha256']
    with Image.open(p) as a, Image.open(paths[k]) as b:
        assert a.size == b.size and a.convert('RGB').tobytes() == b.convert('RGB').tobytes()
print('manifest', digest(manifest), 'pdf 1 aliases 2 identical RGB')
for key in ('group','gold_status','live_result'):
    print(key, dict(Counter(x[key] for x in rows.values())))
print('family',pub['counts']['independent_document_families'])
print('oversize', [k for k,x in rows.items() if x['bytes']>10*1024**2 or x['width']*x['height']>16_000_000])
PY
```

## B · 隔离旧版本回归

```bash
.venv/bin/python -B - <<'PY'
import os, re, secrets, subprocess as sp, sys, time, tempfile
from pathlib import Path
import pymysql

root = Path.cwd()
image = 'sha256:4bc6bc963e6d8443453676cae56536f4b8156d78bae03c0145cbe47c2aad73bb'
def docker(*args, **kwargs):
    return sp.check_output(['docker', *args], text=True, stderr=sp.DEVNULL, **kwargs).strip()

def run(tmp, targets, mysql=None):
    env = dict(PATH=os.environ['PATH'], PYTHONPATH=f"{root}:{root}/apps/api/src",
               PUSH_KIDS_ENV='test', PUSH_KIDS_DATABASE_URL='sqlite:///:memory:',
               PUSH_KIDS_AI_PROVIDER='test', PUSH_KIDS_RUN_WORKER='false',
               PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER='false', PYTHONDONTWRITEBYTECODE='1',
               TMPDIR=tmp, HOME=tmp)
    if mysql:
        env['PUSH_KIDS_TEST_MYSQL_URL'] = mysql
    args = [sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','--tb=no',
            *[str(root/'tests/integration'/t) for t in targets]]
    r = sp.run(args, env=env, cwd=tmp, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=240)
    print("mysql" if mysql else "sqlite", "exit", r.returncode, flush=True)
    for line in r.stdout.splitlines():
        if re.fullmatch(r'[0-9., a-z]+ in [0-9.]+s',line):
            print(line,flush=True)
        if line.startswith(('FAILED ', 'ERROR ')):
            print(re.findall(r'test_[A-Za-z_0-9]+',line)[:2],flush=True)
    return r.returncode

with tempfile.TemporaryDirectory(prefix='edu10-') as tmp:
    a = run(tmp, ['test_canonical_knowledge_migration.py','test_mistake_migration.py',
                  'test_edit_draft_storage.py::test_edit_draft_migration_protects_data_and_cascades',
                  'test_mistake_review_migration.py'])
    assert docker('context','show') == 'desktop-linux'
    assert docker('context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}').startswith('unix://')
    assert not os.getenv('DOCKER_HOST')
    password = secrets.token_hex(24)
    cid = docker('run','--rm','--pull=never','--log-driver=none','--tmpfs','/var/lib/mysql',
        '--publish','127.0.0.1::3306','--env','MYSQL_ROOT_PASSWORD','--env','MYSQL_ROOT_HOST=%',
        '--detach',image,env=dict(os.environ,MYSQL_ROOT_PASSWORD=password))
    try:
        addr = docker('port',cid,'3306/tcp')
        assert re.fullmatch(r'127\.0\.0\.1:[0-9]+',addr)
        for retry in range(90):
            try:
                db = pymysql.connect(host='127.0.0.1',port=int(addr.split(':')[1]),user='root',
                                     password=password,connect_timeout=2,read_timeout=3)
                break
            except pymysql.MySQLError:
                time.sleep(1)
        else:
            raise RuntimeError('test instance not ready')
        with db, db.cursor() as cur:
            cur.execute('SELECT VERSION()')
            version = cur.fetchone()[0]
            assert version.startswith('5.7.')
            print('isolate version', version, flush=True)
        b = run(tmp, ['test_canonical_knowledge_mysql.py::test_mysql_existing_schema_upgrade_preserves_data_and_triggers',
                      'test_schema_readiness_mysql.py',
                      'test_edit_draft_storage.py::test_migrated_constraints_plans_and_empty_rollback[mysql57]'],
                f'mysql+pymysql://root:{password}@{addr}/mysql?charset=utf8mb4')
    finally:
        docker('stop',cid)
        assert not docker('ps','-a','--filter','id='+cid,'--format','{{.ID}}')
        print('isolated instance removed')
    sys.exit(a or b)
PY
```

## C · 迁移图、本机只读元数据与临时 SQLite 结构

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
import sqlite3, os, tempfile, hashlib, json
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine
from push_kids.platform.database import Base,Database
root = Path.cwd()
cfg = Config()
cfg.set_main_option('script_location', str(root/'apps/api/migrations'))
graph = ScriptDirectory.from_config(cfg)
assert graph.get_heads() == [Database.expected_cloud_revision]
chain = list(graph.walk_revisions())
print('nodes',len(chain),'branches',sum(x.is_branch_point or x.is_merge_point for x in chain))
print('head window',[x.revision for x in chain[:5]])
p = (root/'data/push_kids.db').resolve()
if p.is_file() and not any(Path(str(p)+e).exists() for e in ['-wal','-journal']):
    c = sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
    c.execute('PRAGMA query_only=ON')
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    print('local tables',len(tables),'version rows', c.execute('SELECT count(*) FROM alembic_version').fetchone() if 'alembic_version' in tables else 'no version table')
    print('local metadata sha256',hashlib.sha256(json.dumps(c.execute('SELECT type,name,sql FROM sqlite_schema ORDER BY type,name').fetchall(),separators=(',',':')).encode()).hexdigest())
    c.close()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    url = 'sqlite:///'+tmp+'/isolated.db'
    os.environ.update(PUSH_KIDS_ENV='test',PUSH_KIDS_DATABASE_URL=url)
    db = create_engine(url)
    for rev in reversed(chain[:5]):
        command.upgrade(cfg,rev.revision)
        with db.connect() as conn:
            sql = conn.exec_driver_sql
            assert sql('SELECT version_num FROM alembic_version').scalar_one()==rev.revision
            print(rev.revision,sql("SELECT type,count(*) FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' GROUP BY type").all(), 'FK check',len(sql('PRAGMA foreign_key_check').all()))
    with db.connect() as conn:
        diffs = compare_metadata(MigrationContext.configure(conn,opts={'compare_type':True}),Base.metadata)
        print('metadata differences',len(diffs),[(x[0],getattr(x[1],'name','')) for x in diffs if isinstance(x,tuple)])
        for t in ('learning_submissions','learning_intents','learning_resolution_slots','learning_commit_receipts','learning_edited_drafts','mistake_inputs','mistake_attempts','mistake_sources','knowledge_items','knowledge_occurrences','review_items','review_feedback','agent_jobs','media_assets'):
            print(t,','.join(c[1]+('?' if not c[3] else '') for c in conn.exec_driver_sql('PRAGMA table_info('+t+')')))
    db.dispose()
    os.chdir(root)
PY
```

## D · 临时双库 Alembic check

```bash
PYTHONPATH="$PWD/apps/api/src" .venv/bin/python -B - <<'PY'
import os, re, secrets, subprocess as sp, sys, time, tempfile
from pathlib import Path
import pymysql

root = Path.cwd()
image = 'sha256:4bc6bc963e6d8443453676cae56536f4b8156d78bae03c0145cbe47c2aad73bb'
def docker(*args, **kwargs):
    return sp.check_output(['docker', *args], text=True, stderr=sp.DEVNULL, **kwargs).strip()

with tempfile.TemporaryDirectory(prefix='edu10-check-') as tmp:
    assert docker('context','show') == 'desktop-linux'
    assert docker('context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}').startswith('unix://')
    assert not os.getenv('DOCKER_HOST')
    password = secrets.token_hex(24)
    cid = docker('run','--rm','--pull=never','--log-driver=none','--tmpfs','/var/lib/mysql',
        '--publish','127.0.0.1::3306','--env','MYSQL_ROOT_PASSWORD','--env','MYSQL_ROOT_HOST=%',
        '--detach',image,env=dict(os.environ,MYSQL_ROOT_PASSWORD=password))
    try:
        addr = docker('port',cid,'3306/tcp')
        assert re.fullmatch(r'127\.0\.0\.1:[0-9]+',addr)
        for retry in range(90):
            try:
                db = pymysql.connect(host='127.0.0.1',port=int(addr.split(':')[1]),user='root',
                                     password=password,connect_timeout=2,read_timeout=3)
                break
            except pymysql.MySQLError:
                time.sleep(1)
        else:
            raise RuntimeError('test instance not ready')
        with db, db.cursor() as cur:
            cur.execute('SELECT VERSION()')
            version = cur.fetchone()[0]
            assert version.startswith('5.7.')
            print('isolate version', version, flush=True)
        with pymysql.connect(host='127.0.0.1',port=int(addr.split(':')[1]),user='root',password=password) as conn, conn.cursor() as cur:
            cur.execute('CREATE DATABASE edu10_empty CHARACTER SET utf8mb4')
        isolated = f'mysql+pymysql://root:{password}@{addr}/edu10_empty?charset=utf8mb4'
        import os, sys, tempfile, contextlib, io, warnings
        from pathlib import Path
        from alembic import command
        from alembic.config import Config
        from alembic.util.exc import AutogenerateDiffsDetected
        from sqlalchemy import create_engine, inspect
        from push_kids.platform.database import Database
        root = Path.cwd()
        cfg = Config()
        cfg.set_main_option('script_location',str(root/'apps/api/migrations'))
        os.environ['PUSH_KIDS_ENV'] = 'test'
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            for url in ['sqlite:///'+d+'/dry.db',isolated]:
                os.environ['PUSH_KIDS_DATABASE_URL']=url
                engine=create_engine(url,hide_parameters=True)
                with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
                    warnings.simplefilter('ignore')
                    command.upgrade(cfg,'head')
                with engine.connect() as conn:
                    dialect=conn.dialect.name
                    assert conn.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one()==Database.expected_cloud_revision
                    sql = ('SELECT count(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()' if dialect=='mysql'
                           else "SELECT count(*) FROM sqlite_schema WHERE type='trigger'")
                    print(dialect,'tables',len(inspect(conn).get_table_names()),'triggers',conn.exec_driver_sql(sql).scalar_one())
                    if dialect=='mysql':
                        print('collation, row format',conn.exec_driver_sql('SELECT @@collation_database,@@innodb_default_row_format').one())
                    print('learning_records indexes',sorted(i['name'] for i in inspect(conn).get_indexes('learning_records')))
                try:
                    with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
                        warnings.simplefilter('ignore')
                        command.check(cfg)
                except AutogenerateDiffsDetected as exc:
                    print(dialect,'check FAIL',len(exc.diffs),[(diff[0],getattr(diff[1],'name','')) for diff in exc.diffs if isinstance(diff,tuple)])
                else:
                    print(dialect,'check PASS')
                engine.dispose()
            os.chdir(root)
    finally:
        docker('stop',cid)
        assert not docker('ps','-a','--filter','id='+cid,'--format','{{.ID}}')
        print('isolated instance removed')

PY
```
