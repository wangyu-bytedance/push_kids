# DREV-20261207-REVIEW-DETAILS-02 — 候选设计审批清单

Superseded by: 2026-12-07用户取消本设计对应的未发布前端/API增量，保留旧前端/旧接口；[Spec01历史](../../../../../../specs/rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)与[Spec02 DONE](../../../../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)。以下原审批、源与导出SHA作为冻结历史保持，不作为当前界面或交付。

- Status: APPROVED
- UI ID: UI-001
- Design Revision: DREV-20261207-REVIEW-DETAILS-02
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md / REUSE-DETAILS-SPEC-01
- Frontend spec path: docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/FRONTEND-SPEC.md
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/index.html=54cc26d63db087cacae4c52b5dd190e6e31257de5ff3471355836e0d3408b770
- Approved by: 产品负责人（用户）
- Approved at: 2026-12-07
- Approval evidence: 本聊天“批准复用 Spec01 + Architecture01 + DREV02，按这个方案实施。”明确批准REUSE-DETAILS-SPEC-01 / ARCH-01与本DREV02。源、120精确视口和36辅助滚动导出SHA冻结。

HTML候选固定视口导出120份，六主题×两视口×十状态。另有36份完整滚动辅助图，SHA见scroll-exports.json。不隐藏溢出。横向溢出与44px热区检查PASS。原生节点、截图、系统大字、读屏与真机NOT_RUN；不将HTML作原生验收。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
| original-inventory-390x844.png | original/inventory | 390x844 | 1x | 7a29e9b10cc96bd01c4c31dca0c9a9550c5d2299b1f897367a43a27c9af57094 |
| original-details-390x844.png | original/details | 390x844 | 1x | 13f4393116469acc1c5869bbff55f2a5156f021b633025e4524a54867bbca830 |
| original-answer-390x844.png | original/answer | 390x844 | 1x | 2e717817e45c35438cd222e537b3e2cf42be2bdf36f78064870560cb3a1f926a |
| original-record-390x844.png | original/record | 390x844 | 1x | 83b8039d6499bf855472c73055975eec76e0b0364c9a575cc594fe429b53f7e6 |
| original-today-390x844.png | original/today | 390x844 | 1x | 61677765f2da64631a4f134100d2ba917802c55cee0afb7ad1508f56615edbcd |
| original-loading-390x844.png | original/loading | 390x844 | 1x | 2287bae89532a512698650e1ee4f8f60965021a7c814017dbada9e913372b590 |
| original-error-390x844.png | original/error | 390x844 | 1x | 52e3ad7af7f8c0c5f2fe9ce6547749771b6152439666f44131ad8efaa6bce4c0 |
| original-missing-390x844.png | original/missing | 390x844 | 1x | 81ba0e0139eb3cf355f04686dd0db770357029924cb8d0c5c6bc42d9b2d96679 |
| original-readonly-long-390x844.png | original/readonly-long | 390x844 | 1x | 9d2b22f6f0d980ce4e9e5cf80fdb35a43011415fb42092c6a746d469fda9132c |
| original-empty-390x844.png | original/empty | 390x844 | 1x | 5b76ea3e066cc029da1b4049391931c13f95070f11dbfb3511bbfc36354a1ea8 |
| garden-inventory-390x844.png | garden/inventory | 390x844 | 1x | 5722120dabbbe543182b8566a4dc189c8f9ab6252966071baa377f8ff150d448 |
| garden-details-390x844.png | garden/details | 390x844 | 1x | 166476aa7342f6476a10a12cb3c872aa205e6cc3e7246e485eb5c474c0a2b9cc |
| garden-answer-390x844.png | garden/answer | 390x844 | 1x | f9e3426a88e4fecbc3514f6a951f2b01ed50f3b885654aed708810c896809d48 |
| garden-record-390x844.png | garden/record | 390x844 | 1x | 6e4dbbec4b572f161f7169cc48a0a9f3a44e993a375167a39f9f1ca56088d302 |
| garden-today-390x844.png | garden/today | 390x844 | 1x | 61f330fc42494873b4665fc7d08255ac58c11c807b1f40753dc0ae0bf33414ff |
| garden-loading-390x844.png | garden/loading | 390x844 | 1x | c2b50362bc85706a091aa1101b1de6b46b386517b97da8509b691b78e7840ce8 |
| garden-error-390x844.png | garden/error | 390x844 | 1x | b47729502fb78cc94da96e45f82a662ce67e4abc2364d457fe846a3d02532ac8 |
| garden-missing-390x844.png | garden/missing | 390x844 | 1x | 1a7bfa0ce381576c49df439302b5ad12289c21162ad987cc7901c79db2c7d302 |
| garden-readonly-long-390x844.png | garden/readonly-long | 390x844 | 1x | 06ffe3d53a4c185947419dc81696cd8cff688d867315390e83f1d28c8fe2de0e |
| garden-empty-390x844.png | garden/empty | 390x844 | 1x | 3020a8f48b479ffdc047a5a667a65213ccfa5497adf2d4cc1e029eb769a1071b |
| space-inventory-390x844.png | space/inventory | 390x844 | 1x | a3aef92d9569e43d6f1ce77afa32d8378517eeafb3a917e7f3fb23f067ca8f9d |
| space-details-390x844.png | space/details | 390x844 | 1x | 98218faa916fce1799011a9c23b3f2639c902e41fd09c0b8f33c54227947bfb2 |
| space-answer-390x844.png | space/answer | 390x844 | 1x | 3e6387bf2eb1f8c71b63389f59ea41ca496dd0fe47a780b354e1ac26d0b99a60 |
| space-record-390x844.png | space/record | 390x844 | 1x | 0f117b93d8ecb3a9abdac86e4f9fc0ff27b84661a29453ee84f73c3487715f86 |
| space-today-390x844.png | space/today | 390x844 | 1x | 25ee923035a49d69c86fff5788a1c7635144ed753bc65e0c2708f586ea1e69bd |
| space-loading-390x844.png | space/loading | 390x844 | 1x | a245d8aa6340a0d8d9e59b37bc6dbeead6d02c33c4e124d9411d66cbff991856 |
| space-error-390x844.png | space/error | 390x844 | 1x | e1d97df10d47a8bd85d3da6811df7d3d5e6b5276cbb80e04f3e860ec1580665a |
| space-missing-390x844.png | space/missing | 390x844 | 1x | fc353932e9b32f6c22fe3bc779457b0cbcedff21bd0815bd4238f7a92f12b6b1 |
| space-readonly-long-390x844.png | space/readonly-long | 390x844 | 1x | 9d5b0fe3927f97453bfd9b8489a5a346a65aecaf958e3fd55ea484d795c4405d |
| space-empty-390x844.png | space/empty | 390x844 | 1x | e2d6f9476c90054628f87d158ec1474065fee4d7ac31cf707e325dfc19130007 |
| midnight-inventory-390x844.png | midnight/inventory | 390x844 | 1x | 73d569374dd2a4c5b3d01d2c6ef02f520bcfd974866437125e0836c74e7e14a7 |
| midnight-details-390x844.png | midnight/details | 390x844 | 1x | 88c33b6deca19f1a90acb9fee99675c36f022a9de7cce77ff5a34c6735977b41 |
| midnight-answer-390x844.png | midnight/answer | 390x844 | 1x | 4b70225f9e2ad263deee9a020542f027c91f75a4423254ec7e70d175682cff68 |
| midnight-record-390x844.png | midnight/record | 390x844 | 1x | b37d322ccc15e035258e1bce81f5f923d55a3e76d258ae51ffc932b4007681e1 |
| midnight-today-390x844.png | midnight/today | 390x844 | 1x | b45efd6f8b793be4ee73c075af040eba0d02fc9b162dcf06bc8bf7e0bdfec0ce |
| midnight-loading-390x844.png | midnight/loading | 390x844 | 1x | 5e0c260e8e2207885c9e33f76f74d1f704291670ee7d7781fa70d4f475a54827 |
| midnight-error-390x844.png | midnight/error | 390x844 | 1x | 8e7eb4b3e94df7c54ee2b320e0617ea4fe5407e4bfaee55a242b995549c9fe2c |
| midnight-missing-390x844.png | midnight/missing | 390x844 | 1x | 47931efdbee511ce4f2c8220b3f1d58bb1b1a1c37fae2211ca2131a51d27b265 |
| midnight-readonly-long-390x844.png | midnight/readonly-long | 390x844 | 1x | 7f1b1b760ca129ee01baf5e2271b0af6d2396d282fb801a9223d6f739aa35fda |
| midnight-empty-390x844.png | midnight/empty | 390x844 | 1x | 371e770a7a017694542b457bb4401e3f36d3eee2a3d1891ef09a4b6a5cef62d3 |
| ocean-inventory-390x844.png | ocean/inventory | 390x844 | 1x | 9444da1f5cfd8ed631ae5f22c4abfa4d86bfbef6e80c43a093fd851635ce7667 |
| ocean-details-390x844.png | ocean/details | 390x844 | 1x | c6a54b35ab932cf5e1c2663ffd24b4092326841c6eaa27031022e379abd1d631 |
| ocean-answer-390x844.png | ocean/answer | 390x844 | 1x | 39af986231558439e7723f9bed0621372fd4afe4bfd445c00c201127717e68c4 |
| ocean-record-390x844.png | ocean/record | 390x844 | 1x | 5f1e936ec2e3db381e6d9bd366d2869f66f054bd9b7dbf05549c54021935c20d |
| ocean-today-390x844.png | ocean/today | 390x844 | 1x | dd0aac8096b223fe50c823230c5513cdc5a1e2d105585e87b84f739b49853882 |
| ocean-loading-390x844.png | ocean/loading | 390x844 | 1x | ca9fadc3815aab5f49c577e107febcb2852950c33953a3e3243fef1d85a7068b |
| ocean-error-390x844.png | ocean/error | 390x844 | 1x | e2e95b5f10966f65b2dc407dd64359c7d85ba750ab063475f04eec275ba9a0a2 |
| ocean-missing-390x844.png | ocean/missing | 390x844 | 1x | b8e9ed2a481065c8d82c70751adcc77462e17e42986b79fd69aa37172174c4a2 |
| ocean-readonly-long-390x844.png | ocean/readonly-long | 390x844 | 1x | 698df807cccb43cc63b068e7a8522f513be2d984cfb93f9f1aea7e032409cc81 |
| ocean-empty-390x844.png | ocean/empty | 390x844 | 1x | 4938d9d577c0fd6a1b176ed070040ec13e370cecc87133b22aeaa1e082c86b7e |
| tech-inventory-390x844.png | tech/inventory | 390x844 | 1x | 2de8965f4be60f2f5618d12867be4d515ccd496baa7bff063ee05055f23fad8e |
| tech-details-390x844.png | tech/details | 390x844 | 1x | 3e1dc42ae4098a79191ee8a15fd05090feb37f412c467f99e513448e92fad399 |
| tech-answer-390x844.png | tech/answer | 390x844 | 1x | 83f35d4f6ae6e848717359a82ad893e38fa59a6b7dae70b87ee74b54298a1a1d |
| tech-record-390x844.png | tech/record | 390x844 | 1x | 4e9368ed8eddcc46217c16a9de4f54242777d6796539472dd05363a6659876e7 |
| tech-today-390x844.png | tech/today | 390x844 | 1x | 50a9820a9cfd43318c0924ef8557ad572559b927253213408acceb03a410ae84 |
| tech-loading-390x844.png | tech/loading | 390x844 | 1x | 2373efefea5829536de94e450efd6f4b24ce2713af90d6e1c8ed455624aafd4e |
| tech-error-390x844.png | tech/error | 390x844 | 1x | 851e0eab09cf94e06bf7b8b0f7d00cd22bf004d24834a99234e9591838e0d721 |
| tech-missing-390x844.png | tech/missing | 390x844 | 1x | 3f520db297fbc925faddc65dd75fba8d4d6d293658dfcc9395aa8d6f6fa993e7 |
| tech-readonly-long-390x844.png | tech/readonly-long | 390x844 | 1x | 3e1cbb2851666e071fb53e9993bc0ecc0a019e1d4a497b84046d45de573fa5ca |
| tech-empty-390x844.png | tech/empty | 390x844 | 1x | 79dc0c0e79b10f247d3f80096f28798d07aaf3ef5726be7d180eae32ccc7be98 |
| original-inventory-430x932.png | original/inventory | 430x932 | 1x | a823cc48f69b0770dfc323bf2b54013ccac28bd9b2e34dc1e279aaaa7cc49529 |
| original-details-430x932.png | original/details | 430x932 | 1x | 0a1129e2f99c5f5c08108a1cf4717a593170ebc0a6e9fa4fcf871693cc44bff5 |
| original-answer-430x932.png | original/answer | 430x932 | 1x | bdba05d6ea3d45f0d6e64df72586d03681f4b3082d8f0ce9e6ed2f5be1d07a52 |
| original-record-430x932.png | original/record | 430x932 | 1x | 8fb7314ba9b395c8cc19c81c95545bc2838f4705305c11ad1cd19e5c58e09f4d |
| original-today-430x932.png | original/today | 430x932 | 1x | b71b34ea07c3ae169e9f818d2ba83698f7be39c8090083e1c18a2d5a3b12cdf3 |
| original-loading-430x932.png | original/loading | 430x932 | 1x | 35bebf6db7eb29be6f1dba054cd43bbbcdf799841a2d57ab921ee9fe78ed25d3 |
| original-error-430x932.png | original/error | 430x932 | 1x | 4bd96d94291fa4ec300ce979f7b363986f92133159459840d8a24204bb8e62ac |
| original-missing-430x932.png | original/missing | 430x932 | 1x | 08e37b714385e96fd831a1f7f636a8e25f63db4c8c5465e5e4660a603f0e216b |
| original-readonly-long-430x932.png | original/readonly-long | 430x932 | 1x | 4257c6822c0a13b91366d1d94e8e705a63cdea47f02561ad96c1718b6d54cc6f |
| original-empty-430x932.png | original/empty | 430x932 | 1x | 730ff7df144b05f86b9c01988c5d3e971ad28e2efdc4968912caf1ec1dcf29a6 |
| garden-inventory-430x932.png | garden/inventory | 430x932 | 1x | c1bf3c2d39eeaf06d740eeff1dfcfe524ba78af19fd8c1bdaeae54f939fa4dbb |
| garden-details-430x932.png | garden/details | 430x932 | 1x | bf36d5ca6677f4698c11e00399536fc8adce4616f9e81d855230e76c765a7335 |
| garden-answer-430x932.png | garden/answer | 430x932 | 1x | d3f8b67656bea20cb07f607cfed9f61889add140ecbdf6a9f0fe8fdd3abbcc77 |
| garden-record-430x932.png | garden/record | 430x932 | 1x | f0a6b97924d66be9d2cba434f9edc2a2bc552239d7048bff5734100bff0f9c8b |
| garden-today-430x932.png | garden/today | 430x932 | 1x | 53bcc63ece1132326fb84284bc81101665bf39df8c2858d77f81b1146e855980 |
| garden-loading-430x932.png | garden/loading | 430x932 | 1x | b070b7cd4a0ea87c05cc508d65ab0887f40bbef3ace6679fd30729610ccdc218 |
| garden-error-430x932.png | garden/error | 430x932 | 1x | 43cb852a9ba6eb9e9637dfe54f9ffc4931b961b4bb9c70865a685b7634c9b167 |
| garden-missing-430x932.png | garden/missing | 430x932 | 1x | a279d77b875e2ca7b4369c94d07709ed20ac2c1cc5e7154138f1e86e81fd8d01 |
| garden-readonly-long-430x932.png | garden/readonly-long | 430x932 | 1x | 839d3d620b1c17a97c21f07d33fef1617808fca82c91d32330cbea871ba738b9 |
| garden-empty-430x932.png | garden/empty | 430x932 | 1x | 4199a746bfa8065d91bb4b43ddb6a7b6b879e15aabde0e71ad8a6edc5645db2c |
| space-inventory-430x932.png | space/inventory | 430x932 | 1x | 6cec9d1c2c7c4e27d30357f6e44886ecd7550139b3320e14b0f2bb1e18ac9cdd |
| space-details-430x932.png | space/details | 430x932 | 1x | bf1c8291926c1ad6337fd17f1a49583f0939da7e202d4a25f4079ec87a839194 |
| space-answer-430x932.png | space/answer | 430x932 | 1x | 3886b7012b60c49d6d5d87c28b7e49c6454136a8d5c2b88466103e7454c63363 |
| space-record-430x932.png | space/record | 430x932 | 1x | 5aedacf4543fa3d7f7f5a120a03bd064fe8b56032f38f7d3dd387532c556f471 |
| space-today-430x932.png | space/today | 430x932 | 1x | 5951c9a27bcb6729d0c2ee7563304c6b2f9419846ec41c4f9167e754af0820bf |
| space-loading-430x932.png | space/loading | 430x932 | 1x | 5f576b153eca11e6f8650ef4eba84aca7c7ddc4f3dc8dd14608a51349065b216 |
| space-error-430x932.png | space/error | 430x932 | 1x | 74ae32bbda66edb303fc39c66c24f6a91d865386641e99d9a77fafbfdae5e149 |
| space-missing-430x932.png | space/missing | 430x932 | 1x | 95c214983f06838f62bf907dd4efa9cb283c1dc9612af76dcd9121e61804ba76 |
| space-readonly-long-430x932.png | space/readonly-long | 430x932 | 1x | 2325cf465d7a467d0e1d2be0597c0d204c004f3dd8fd693aca5bcc12e7b35168 |
| space-empty-430x932.png | space/empty | 430x932 | 1x | 79553e0dc065ce10013163fda9014d488188c3c2403b5954199ba58fa132b511 |
| midnight-inventory-430x932.png | midnight/inventory | 430x932 | 1x | f77e453b3ef225c68148bcf5e54c32b8a7a0a819a6e49aa3b3fa06439d1674c0 |
| midnight-details-430x932.png | midnight/details | 430x932 | 1x | f32eeeb0854a2a5ed93ac485959a56e09900b7486d496f2bdcf6b460888b8157 |
| midnight-answer-430x932.png | midnight/answer | 430x932 | 1x | 6e65cd3b4768f2a26643de06ccb585809d5e948844846145da52252dd768fa58 |
| midnight-record-430x932.png | midnight/record | 430x932 | 1x | 913508e18cddd53cf85f325378538095dc0a1824874ea493974d4714174495b7 |
| midnight-today-430x932.png | midnight/today | 430x932 | 1x | 0e8bca1c990589205e1085c3ef728003e074f08aed10932329ac9ccd1742dbcd |
| midnight-loading-430x932.png | midnight/loading | 430x932 | 1x | c061257e01202d47de31ae0ed4fb1feefcff259a8578b93902d6e27d9d7c4fa3 |
| midnight-error-430x932.png | midnight/error | 430x932 | 1x | 2aad0ea53c99fbee9d26d233cce0e74ddc25659e537c943cf789091dac88d853 |
| midnight-missing-430x932.png | midnight/missing | 430x932 | 1x | 907af827b26a16978c5705c29570f970468cf6b3a8180d06961861cc2619fcdc |
| midnight-readonly-long-430x932.png | midnight/readonly-long | 430x932 | 1x | 3fb9252f3b6f917bdd93b2af2a5506ee62170d74ffa87ba78556d84669e99458 |
| midnight-empty-430x932.png | midnight/empty | 430x932 | 1x | b8c1f521c21f8081fbfc4f1d89a8398ade748d234a2973d69356ffd8188ad470 |
| ocean-inventory-430x932.png | ocean/inventory | 430x932 | 1x | 98071696ffe02861b7d7de89a49fb6e4b95488ebfcf56837bd82cd54a34091b5 |
| ocean-details-430x932.png | ocean/details | 430x932 | 1x | e35d31b2c5d1498da3c72b2f2ab7ba56a48e37093c5a98b80f57c0bb35cbd5bd |
| ocean-answer-430x932.png | ocean/answer | 430x932 | 1x | 12847a9c66e7e9eb544b5a94b2b9f48a06142810b9ce71ac22fe7e8157d80d82 |
| ocean-record-430x932.png | ocean/record | 430x932 | 1x | a6acd22b94f56592671670d93ed261633930be3ba3d4292f37cb2c476b2181ea |
| ocean-today-430x932.png | ocean/today | 430x932 | 1x | 6f4af484d3d63c217e63c8cc9fdcd6d55417c0a39a73e0f38ad99139161ae9c9 |
| ocean-loading-430x932.png | ocean/loading | 430x932 | 1x | 5917f4779854754c6098120cdc4fe9b9316c40914e6b76c55b1bebe6e60bec6a |
| ocean-error-430x932.png | ocean/error | 430x932 | 1x | 2d37d80dd9dc85f7c45ced451eab7103d159b8482b6a9af4debae46998be2b57 |
| ocean-missing-430x932.png | ocean/missing | 430x932 | 1x | 0c0456372f2de9acd2b2bdbc6f79287b46f83f67eb28e499c6f525daf527cc34 |
| ocean-readonly-long-430x932.png | ocean/readonly-long | 430x932 | 1x | f12178cd74c6b74ba0633d71f932e1b0708cdb79251e6ade485898b0a7bdc802 |
| ocean-empty-430x932.png | ocean/empty | 430x932 | 1x | 78c8b61baef9d68de465048de64fe2dadcab4bc74c2db0c4e4af125edf33c10a |
| tech-inventory-430x932.png | tech/inventory | 430x932 | 1x | 2afdc2e03b90054f05401716998a29109dfb940f8f88e6068f88d6b7b71b82d9 |
| tech-details-430x932.png | tech/details | 430x932 | 1x | 81e87caa79012faf895acf7fb02d74d453735b95cc99798eb916f16c319534c9 |
| tech-answer-430x932.png | tech/answer | 430x932 | 1x | 429e0175f73e79de645557c10733757aafa7a71eae6a641da7d0e5dbb8ee65d6 |
| tech-record-430x932.png | tech/record | 430x932 | 1x | b8b0e92ed2ccd7a4225c4108e8302923fea6b25407ad1e350d25d24f9e5665d8 |
| tech-today-430x932.png | tech/today | 430x932 | 1x | 833a2da8603ca0f1a84969dcb13eb4cb6691126de28e6476e6c5492aa51d150f |
| tech-loading-430x932.png | tech/loading | 430x932 | 1x | c60fa4190ee7d1b478438ec5db942f5a771df17faac45944d7aaef798d6e079e |
| tech-error-430x932.png | tech/error | 430x932 | 1x | 041b149cdaefc3273acd7024a066f70c65e64d5be99eba153425f918831760dd |
| tech-missing-430x932.png | tech/missing | 430x932 | 1x | b0df968eacd1b57009f54e70f318c7c50f788c0035fbfed000bab02bba773d86 |
| tech-readonly-long-430x932.png | tech/readonly-long | 430x932 | 1x | 3660f8732c5c747de805a69b3a9167724d8c74b4f0b921ff31aeb7faf2d02871 |
| tech-empty-430x932.png | tech/empty | 430x932 | 1x | 770b2674740e4964c315dabbbc39ccc487bf993bc37f276489d09cd0ac99a15f |
