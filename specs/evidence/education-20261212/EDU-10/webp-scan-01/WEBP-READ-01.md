# 两个现用 WebP 的只读验证

2026-12-13 · 本地保留的 UI05 交接副本与 [HOST-04 全树](../../EDU-07/host-04/app.sha256)各实读一遍。两边 `scan_client` 都抛出「候选小程序包含不允许的文件类型」。检查路径不调用 CLI，不产生候选目录，不外发。两个图文件与 [UI05 对照](../fec-source-01/source-bytes.tsv)逐字节同摘要，原始风格预览、学习和上传分别见 [registry.js](../../../../../apps/miniprogram/presentation/theme/registry.js) 159、196、199 行。两个图都在用，合计 61,772 B。

| 相对 apps/miniprogram 的完整路径 | 字节 | SHA-256 |
|---|---:|---|
| assets/illustrations/record-books.webp | 24,152 | c1c39f0314bbf5bcdaf952b7c80624e96c42d056ae215dcdd02a3d75000cfbda |
| assets/illustrations/record-camera.webp | 37,620 | b3696d9cab9096c0c7a943e9783386a185fbc5862452998d59024bece5344bd6 |

两版解码均为单帧 RGBA，alpha 极值 0、255。仅有一个 VP8L 数据块。工具采用项目既有 Pillow，libwebp 1.5.0。RGBA 摘要按原尺寸和解码行序计算。

| 文件 | RIFF 长度 | VP8L 长度 | 零填充字节 | 宽 × 高 | RGBA SHA-256 |
|---|---:|---:|---:|---|---|
| record-books.webp | 24,144 | 24,131 | 1 | 220 × 220 | db0ee64685804ce83a7c62a720445ef8ec0cfc47d305e64b55be76cbc51e6d75 |
| record-camera.webp | 37,612 | 37,600 | 0 | 320 × 213 | 63dc4eaa77e200c169ef00f8e49a7e5d6a62d53c4798505b7590703dc956a991 |

以下为当前仓库的只读复跑命令。若保有 UI05 交接副本可同时传入其仓库根目录作为附加参数。先分别验证格式与摘要，再调用原预检，预期两边均被原策略拦截。

```bash
.venv/bin/python -B - . <<'PY'
from hashlib import sha256
from pathlib import Path
from io import BytesIO
from PIL import Image, features
from tools.release.frontend import scan_client, release
import sys
print("libwebp", features.version("webp"))
for root in map(Path,sys.argv[1:]):
    app=root/'apps/miniprogram'
    for stem in ("record-books","record-camera"):
        path=app/"assets/illustrations"/(stem+".webp")
        b=path.read_bytes()
        assert b[:4]==b'RIFF' and b[8:16]==b'WEBPVP8L' and b[20]==0x2f
        le=lambda i:int.from_bytes(b[i:i+4],"little")
        n=le(16)
        assert le(4)==len(b)-8 and len(b)==20+n+(n%2) and b[20+n:]==bytes(n%2)
        with Image.open(BytesIO(b)) as im:
            im.load()
            assert im.format=="WEBP" and im.n_frames==1 and im.mode=="RGBA"
            print(stem,len(b),sha256(b).hexdigest(),le(4),n,im.size,im.getchannel('A').getextrema(),sha256(im.tobytes()).hexdigest())
    try:
        scan_client(app)
    except release.ReleaseError as exc:
        assert str(exc)=="候选小程序包含不允许的文件类型"
        print("BLOCK",str(exc))
    else:
        raise AssertionError("expected block")
PY
```

本次 BLOCK 先于发布工具的源码上限判断。两张图的解码成功不代表工具或微信已接受候选；实际上传、生产安全检查、六主题原生与真机均未运行。
