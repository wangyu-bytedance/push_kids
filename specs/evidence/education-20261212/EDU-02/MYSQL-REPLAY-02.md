# EDU-02 仅限本地临时 MySQL 5.7 的复现步骤

在仓库根目录运行。沿用 10 的隔离约束，固定本机已缓存镜像，回环随机端口、临时目录、无宿主挂载，凭据只由进程临时生成。测试仅创建和移除自己随机命名的库。脚本退出前核对容器已移除。禁止向共享库或生产库传入测试 URL。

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
    args = [sys.executable,'-B','-m','pytest','-p','no:cacheprovider','-q','--tb=short',
            *[str(root/'tests/integration'/t) for t in targets]]
    r = sp.run(args, env=env, cwd=tmp, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=240)
    print("mysql" if mysql else "sqlite", "exit", r.returncode, flush=True)
    for line in r.stdout.splitlines():
        if re.fullmatch(r'[0-9., a-z]+ in [0-9.]+s',line):
            print(line,flush=True)
        if line.startswith("E   "): print(line.replace(mysql,'[redacted]').replace(password,'[redacted]')[:180])
        if line.startswith(('FAILED ', 'ERROR ')):
            print(re.findall(r'test_[A-Za-z_0-9]+',line)[:2],flush=True)
    return r.returncode

with tempfile.TemporaryDirectory(prefix='edu02-') as tmp:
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
        b = run(tmp, ['test_ordered_knowledge_collections.py'], f'mysql+pymysql://root:{password}@{addr}/mysql?charset=utf8mb4')
    finally:
        docker('stop',cid)
        assert not docker('ps','-a','--filter','id='+cid,'--format','{{.ID}}')
        print('isolated instance removed')
    sys.exit(b)
PY
```
