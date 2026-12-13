# 包体与发布预检候选独立设计核对 R2

2026-12-13，独立只读评审 source_and_webp_design，主会话记录。按 REVIEW-20261028-01 核对基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [EDU-PACKAGE-SPEC-04](package-04/EDU-PACKAGE-SPEC-04.md)。[申请清单](package-04/DRAFT-04.sha256) a5e419f537f71bcc333d636634a0bfd676bf862d8157f95bcb17c0607c8ee535 共 6/6，输入 300/300，附加 8/8。两项均 APPROVE，限分别呈审，未授予实施和发布权限。

- A。旧日程只转发，未发现现用页面和组件读取台历角色。保留日程图标、报表装饰和五主题 hero。核实模拟差异仅移出一图、删一个注册角色、九图样例替换一项。1,542,966 − 62,147 − 59 = 1,480,760 字节。核对 71/71 记录，未独立重跑。放弃提额消除 FEC-SRC-R1-02。生产树仍超限。
- B。非指定路径核同一字节的 RIFF/WEBP，指定路径先核常规文件，真实候选在工作树、冻结和 generated 三阶段都须两原件在场，首次检查先于 unchanged。解决 WEBP-R1-01 和 02 设计缺口。发布成功替身也应提供两件，不能替换强制守卫。历史清单不追补文件。

[首评](REVIEW-EDU-PACKAGE-DESIGN-R1.md)的 FEC-SRC-R1-01 仍须单独处理。候选不改变历史账本与恢复。正式实现、W2–W6、原生与上传均未验。收益 NOT_MEASURED。

## 主会话追加的隔离回放

在同一模拟树以 Asia/Shanghai 运行 education-api、education-learning、education-mistakes 三个 Node 文件。首次缺两个合同样例，52 过、2 失败。补复制冻结 examples-02.json 1e35ccf7 与 examples-03.json f1404466 后原命令 154 过、无跳过。仅补副本测试依赖，未改生产。两次运行的测试和小程序输入与模拟清单相同。

~~~sh
TZ=Asia/Shanghai node --test --test-concurrency=1 tests/frontend/{education-api,education-learning,education-mistakes}.test.js
~~~
