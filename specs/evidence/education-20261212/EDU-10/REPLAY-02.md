# EDU-10 本地重放 02

在仓库根目录使用已安装的本地环境。测试只用临时 SQLite 和一次性 MySQL，不读取真实配置或外部资料。不要复用有数据的实例。下列脚本只在本地 Unix Docker Desktop 上使用已核实的本地镜像，命令不带固定密码，不打印连接字符串和原始失败载荷。MySQL 夹具在该一次性实例内创建测试库。

```bash
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_operations.py tests/integration/test_education_migration.py -k 'replay_is_tenant or scoped_receipt or expand_preserves'
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py tests/integration/test_education_operations.py tests/integration/test_education_migration.py
PYTHONPATH=apps/api/src .venv/bin/python -B -m tools.evaluate_education
.venv/bin/ruff check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py
.venv/bin/ruff format --check apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/migrations/env.py apps/api/migrations/versions/20261212_0036_education_expand.py tests/integration/test_education_migration.py tests/integration/test_education_operations.py tests/integration/test_education_end_to_end.py tools/evaluate_education.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py apps/api/migrations/versions/20261212_0037_education_snapshot_guard.py
.venv/bin/mypy apps/api/src/push_kids/persistence/education_operations.py apps/api/src/push_kids/bootstrap/education_selection.py apps/api/src/push_kids/platform/database.py apps/api/src/push_kids/planning/service.py apps/api/src/push_kids/platform/config.py tools/evaluate_education.py --follow-imports=silent
.venv/bin/python -B tools/check_architecture.py
```

## 0037 隔离组合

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
    args = [sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','--tb=short','-x',
            *[str(root/'tests/integration'/t) for t in targets]]
    r = sp.run(args, env=env, cwd=tmp, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=480)
    print("mysql" if mysql else "sqlite", "exit", r.returncode, flush=True)
    for line in r.stdout.splitlines():
        if re.fullmatch(r'[0-9., a-z]+ in [0-9.]+s',line):
            print(line,flush=True)
        if re.match('^E +[A-Za-z0-9._]+:',line): print(line.split(':')[0],flush=True)
        if line.startswith(('FAILED ', 'ERROR ')):
            print(re.findall(r'test_[A-Za-z_0-9]+',line)[:2],flush=True)
    return r.returncode

with tempfile.TemporaryDirectory(prefix='edu10-') as tmp:
    a = 0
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
        b = run(tmp, ['test_education_operations.py','test_schema_readiness_mysql.py','test_education_migration.py','test_education_end_to_end.py','test_mistake_migration.py','test_canonical_knowledge_mysql.py::test_mysql_existing_schema_upgrade_preserves_data_and_triggers'],
                f'mysql+pymysql://root:{password}@{addr}/mysql?charset=utf8mb4')
    finally:
        docker('stop',cid)
        for _ in range(30):
            if not docker('ps','-a','--filter','id='+cid,'--format','{{.ID}}'):
                break
            time.sleep(0.25)
        else:
            raise RuntimeError('isolated instance removal unverified')
        print('isolated instance removed')
    sys.exit(a or b)
PY
```
