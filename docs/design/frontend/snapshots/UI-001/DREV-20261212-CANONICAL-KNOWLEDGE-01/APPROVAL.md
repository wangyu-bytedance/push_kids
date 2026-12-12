# DREV-20261212-CANONICAL-KNOWLEDGE-01 — 把材料归到真实的知识点

- Status: APPROVED
- UI ID: UI-001
- Design Revision: DREV-20261212-CANONICAL-KNOWLEDGE-01
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md / CANONICAL-KNOWLEDGE-SPEC-01
- Frontend spec path: docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/FRONTEND-SPEC.md
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/index.html=4c83866eb8a640f0415a790c761311ba505199f52fb00d62d4477b59df289056
- Approved by: 项目用户
- Approved at: 2026-12-12
- Approval evidence: 本会话用户明确批准 DREV-20261212-CANONICAL-KNOWLEDGE-01、DREV-20261212-AUTO-INTAKE-01、DREV-20261212-FOCUSED-REVIEW-01：“批准这三份设计，按稿实施”。仅记录批准，源文件及导出 SHA-256 保持不变。

11 个场景 × 六主题 × 两视口。全部为离线设计导出，原生及真机 NOT_RUN。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
| original-preferences-390x844.png | 原始风格 / 数学教材配置 | 390x844 | 1x | b270ff45afe8dc0be703cff540af453c9c1baa9d651d4a1b62eaaeaa81dd7a8e |
| original-preferences-empty-390x844.png | 原始风格 / 教材未配置 | 390x844 | 1x | 0413d0637642baa6ecec33f21b38ab15813889fc29d72652ba75c1db7220a2fa |
| original-version-change-390x844.png | 原始风格 / 更换教材版本 | 390x844 | 1x | 4bd853157cbe67e934ba0600ff8d1c7b3cf8569bdcafc3581ca5eb716c802771 |
| original-match-unique-390x844.png | 原始风格 / 唯一匹配，补充已有知识 | 390x844 | 1x | cd3fa19e18e4a415c99ab5bbee1d62f01d4021b2732698e5b9945ce6a37addef |
| original-no-match-390x844.png | 原始风格 / 查无对应项 | 390x844 | 1x | d64ca59e9c524bf41158f8fd63f5a3dfabfa2a8279986aaa6b1c2746d968bdc3 |
| original-multiple-390x844.png | 原始风格 / 多个候选，等待家长选择 | 390x844 | 1x | 2863455592b03b4c28e0fecaf3a87c170afe6626af65ecb8ecf57a7fc47d0e09 |
| original-source-failed-390x844.png | 原始风格 / 教材来源暂不可用 | 390x844 | 1x | 9e861cbbf63515487b63f22a23c5b81ecd6b749fb42fe283e7178ed8fce1a153 |
| original-manual-390x844.png | 原始风格 / 明确补充家庭私有知识 | 390x844 | 1x | c2acd5710dd5b5d94d721db3b1487789e49a90d9e02e5c807567ac460999d019 |
| original-readonly-390x844.png | 原始风格 / 只读教材配置 | 390x844 | 1x | 7537c30c46d2de8113509e19df6b350e93d705dbb0a846fbf995bb92eb83486f |
| original-long-390x844.png | 原始风格 / 长知识名称 | 390x844 | 1x | 22d052e6deacc57c35cc0faf9df3b72260b1355e942a9d43faf1bc109ef157ad |
| original-preferences-conflict-390x844.png | 原始风格 / 教材配置保存冲突 | 390x844 | 1x | 36056bd0e85b5d5392b043702cecf639c798e8e118c6c32a617667900c28ff16 |
| garden-preferences-390x844.png | 成长花园 / 数学教材配置 | 390x844 | 1x | 898d700e0d20e15e918f574eda520f7b09f57c729fa6542d1fa1880fff830bd9 |
| garden-preferences-empty-390x844.png | 成长花园 / 教材未配置 | 390x844 | 1x | 713c8da21272384b5c98e6a780838cf4919f430bc7908d89723e3c03581c0706 |
| garden-version-change-390x844.png | 成长花园 / 更换教材版本 | 390x844 | 1x | 0350460553e6f3940e07009decfb55f24558e6efe5034ecce27f1f4f0e4d6b62 |
| garden-match-unique-390x844.png | 成长花园 / 唯一匹配，补充已有知识 | 390x844 | 1x | c38734289fa328bcf4e043fa695a6d8b98ffbca49658d1bb4c73b5c2b5558e97 |
| garden-no-match-390x844.png | 成长花园 / 查无对应项 | 390x844 | 1x | c429f1c633392c9f126170f771189c0021fef568776442df21cb2b47800444c2 |
| garden-multiple-390x844.png | 成长花园 / 多个候选，等待家长选择 | 390x844 | 1x | 50227dab85f6f3cec714f145c99063cc03c9ba797d4cf44d5f5fc3e7d799b798 |
| garden-source-failed-390x844.png | 成长花园 / 教材来源暂不可用 | 390x844 | 1x | 3247a3c64b07691e69c611df767b356a23789760a97c69eff5dc163455aaa0b4 |
| garden-manual-390x844.png | 成长花园 / 明确补充家庭私有知识 | 390x844 | 1x | 13fbf4caa9a222b6d4ce372f45201c55165340c121c4bb4c9f1e3086027e96cb |
| garden-readonly-390x844.png | 成长花园 / 只读教材配置 | 390x844 | 1x | 05bc4bac66a1ef9cf79adb33004d560d6ec5e855f1c08c0f35e2501ca163447e |
| garden-long-390x844.png | 成长花园 / 长知识名称 | 390x844 | 1x | 123560b02c0fe1085eeb7f9cc54b414ee19b86b6970e4e80b4f37ab0213f0342 |
| garden-preferences-conflict-390x844.png | 成长花园 / 教材配置保存冲突 | 390x844 | 1x | ee680d22fa70959178d24d84cdb570d81308803ab0c92f87c48cb094dd8f8f52 |
| space-preferences-390x844.png | 星际探索 / 数学教材配置 | 390x844 | 1x | 93302a55146d93f97b2e02be8941178bfe8afaa1f181ac49ade49cc79d7c580f |
| space-preferences-empty-390x844.png | 星际探索 / 教材未配置 | 390x844 | 1x | c45a0989be3c72bf2a9355e7e9d862e582a72de726591583f6f780f343d34dc2 |
| space-version-change-390x844.png | 星际探索 / 更换教材版本 | 390x844 | 1x | 5c17fe0d8f23409d8f2ae2df0e78806b0426eefc04e66f9fc22e08644551043f |
| space-match-unique-390x844.png | 星际探索 / 唯一匹配，补充已有知识 | 390x844 | 1x | f9290407fe0a1e7ee79f9610470939695f1c04493dd3fee18abf7bcd3f9208bc |
| space-no-match-390x844.png | 星际探索 / 查无对应项 | 390x844 | 1x | c8f0badd95383b30cad94f5e7c51eb93421acf3529988ac1b01271d4361abec4 |
| space-multiple-390x844.png | 星际探索 / 多个候选，等待家长选择 | 390x844 | 1x | 4967883ca01939d2799df02d65e205e01c0e88ae383908e4851e0db059a080eb |
| space-source-failed-390x844.png | 星际探索 / 教材来源暂不可用 | 390x844 | 1x | 6c723a75acc7bbd3ba973adf9cb95bc144ea4467e7d65c48b3adb25de173eb36 |
| space-manual-390x844.png | 星际探索 / 明确补充家庭私有知识 | 390x844 | 1x | 3cc51d1106d003b4e4edef635b211b4547cf3d3d7da583577b821303337f7406 |
| space-readonly-390x844.png | 星际探索 / 只读教材配置 | 390x844 | 1x | a279c6e44367391f19c05b49ca18e4982eda904c69d6ef5577045a4bab06a368 |
| space-long-390x844.png | 星际探索 / 长知识名称 | 390x844 | 1x | 5a97f3fad093242e5f5a9f5595f7480d595ee5a2d233f0a66f3bedddc00dc4f8 |
| space-preferences-conflict-390x844.png | 星际探索 / 教材配置保存冲突 | 390x844 | 1x | d505292d7a2f71657574fa574b59f54c56b261285d76e513dcd8e9736f41457f |
| midnight-preferences-390x844.png | 深海夜色 / 数学教材配置 | 390x844 | 1x | 82e5c30df17d81bd85eb67ff55c8469a492b6a08271fc5e6248bee617dca744d |
| midnight-preferences-empty-390x844.png | 深海夜色 / 教材未配置 | 390x844 | 1x | 418342c33411b6993a50df2d094fa61611521e7ba8fee3ebe3287ca1ab2f308c |
| midnight-version-change-390x844.png | 深海夜色 / 更换教材版本 | 390x844 | 1x | 4ca0f4f0b4af048d7382bc7e467467d087bd23067cf46668c04b90b0e3e4412f |
| midnight-match-unique-390x844.png | 深海夜色 / 唯一匹配，补充已有知识 | 390x844 | 1x | c94fc5b5b84799ca9f362da05d1c53ba9469ec51f01f56d1922f831b029e1c12 |
| midnight-no-match-390x844.png | 深海夜色 / 查无对应项 | 390x844 | 1x | 102df49e617b3717795b5f8396876aaa3526c98b51cddfb4891b6ee8c25e7e8d |
| midnight-multiple-390x844.png | 深海夜色 / 多个候选，等待家长选择 | 390x844 | 1x | c36bb63430e69bbd5db917e0714d7a2f3644d1321669011b59f47ab1687ebfe4 |
| midnight-source-failed-390x844.png | 深海夜色 / 教材来源暂不可用 | 390x844 | 1x | 11c39aaf580f91ae02ec0d6647a99ffee570fa7ce03930a4c1d565b7d17d563c |
| midnight-manual-390x844.png | 深海夜色 / 明确补充家庭私有知识 | 390x844 | 1x | ee9977148299ce9784c79acc48d925693fe1e3cf69108c118655e9fc506ce620 |
| midnight-readonly-390x844.png | 深海夜色 / 只读教材配置 | 390x844 | 1x | 04cfd24d39dfc859a434002090a23fcd1239b230be13e6975bc2124aab43ff17 |
| midnight-long-390x844.png | 深海夜色 / 长知识名称 | 390x844 | 1x | 2c6857cd1a7ac4515210e6d6faaee68e9f38a7da4c323321e454c4663c090001 |
| midnight-preferences-conflict-390x844.png | 深海夜色 / 教材配置保存冲突 | 390x844 | 1x | 3e9c6a76d52bcef1539f30ce5074337a9a144b21330109090939d484a84e8c3a |
| ocean-preferences-390x844.png | 海洋风格 / 数学教材配置 | 390x844 | 1x | 6242889f979fb7ab8dba388e0189ed5007ea26b2fcc665450d15cd4c41951669 |
| ocean-preferences-empty-390x844.png | 海洋风格 / 教材未配置 | 390x844 | 1x | dbff5f80d7b6e4108eb2ef7e8c84f112c5d1bae6178bed1c3551b8065d64bb62 |
| ocean-version-change-390x844.png | 海洋风格 / 更换教材版本 | 390x844 | 1x | 1a0841977b6caa2dc5188c64495a782de3fdc87271e50710c6793dbd97e32801 |
| ocean-match-unique-390x844.png | 海洋风格 / 唯一匹配，补充已有知识 | 390x844 | 1x | c98f4433f0fb5f61894c0f78cbf29644ca2a5c1891e48952034e6595c6d4c150 |
| ocean-no-match-390x844.png | 海洋风格 / 查无对应项 | 390x844 | 1x | e57c0e540b4a63d980696ee71708f1043e94fcfe49b9f64718fcb34fa938c577 |
| ocean-multiple-390x844.png | 海洋风格 / 多个候选，等待家长选择 | 390x844 | 1x | 65a17790e07a28844f22ca4f7bc697f5655c8e2f676628a870b0116a609b6af4 |
| ocean-source-failed-390x844.png | 海洋风格 / 教材来源暂不可用 | 390x844 | 1x | 61a5a540a1f73e01152ab7449405c75e66479cb2e916d4fac96b2b17818a7147 |
| ocean-manual-390x844.png | 海洋风格 / 明确补充家庭私有知识 | 390x844 | 1x | c526bbc3a70f1e31140f20352b4b62b21fe7f696bbeec88c9bb2a183e3e97ca3 |
| ocean-readonly-390x844.png | 海洋风格 / 只读教材配置 | 390x844 | 1x | d3bb48783da3aa6e3bf864f9e8c2c66f780675d6ead876120412a3a5cb691786 |
| ocean-long-390x844.png | 海洋风格 / 长知识名称 | 390x844 | 1x | 1bc2a34e9ae5d62a3b2a8d0f2263605f4dff5f8256bf9846e876ec7cb5fa8e69 |
| ocean-preferences-conflict-390x844.png | 海洋风格 / 教材配置保存冲突 | 390x844 | 1x | ada2502b5eac8e83306f72d985d573e069ef35702e878161a97e22f7bc07df3a |
| tech-preferences-390x844.png | 科技风格 / 数学教材配置 | 390x844 | 1x | 50d3f8e1caeced6473ae2d23b6a1263df26ab6d1ea4917277710c34e7aa5911e |
| tech-preferences-empty-390x844.png | 科技风格 / 教材未配置 | 390x844 | 1x | b43fe9e4e2f9bd30ad81fe85caa411f0916b4a34d4557d3c86d3d28f6a3ddda4 |
| tech-version-change-390x844.png | 科技风格 / 更换教材版本 | 390x844 | 1x | 0f6e7c8075f5208c0fc714c7b7a665d226c082f379fe7f3883284aa73c2c0af3 |
| tech-match-unique-390x844.png | 科技风格 / 唯一匹配，补充已有知识 | 390x844 | 1x | 30780a9af881954ca0534b5c5456f4f4a5fc499dff5129a1103a81fbc64e72bd |
| tech-no-match-390x844.png | 科技风格 / 查无对应项 | 390x844 | 1x | e1f48646c8c477e22da6a8fc26a15e4e821528d3e75f89154e982d3c45ae5934 |
| tech-multiple-390x844.png | 科技风格 / 多个候选，等待家长选择 | 390x844 | 1x | 8dae4276c57e7c93a85b62977f3db8459a780c0c9755554e0b47655b58bb67f1 |
| tech-source-failed-390x844.png | 科技风格 / 教材来源暂不可用 | 390x844 | 1x | 9f2d065dd1c2ab7c17f2133d571b92d6bfaa013be6f8b56498a9b31ff9550094 |
| tech-manual-390x844.png | 科技风格 / 明确补充家庭私有知识 | 390x844 | 1x | 9caca9518c5544152035eb1a3ca3f39aedab277a5e8d32c19ad8f37630c55a0b |
| tech-readonly-390x844.png | 科技风格 / 只读教材配置 | 390x844 | 1x | a6eda1a3be1b3a0a526f383f99c566e35e30a891c2e7dc3f55b239f2d4a2bed2 |
| tech-long-390x844.png | 科技风格 / 长知识名称 | 390x844 | 1x | 413eb65eca8e729eafd18ed55562cffda428d5025a9ffdea23db2700bbb4237b |
| tech-preferences-conflict-390x844.png | 科技风格 / 教材配置保存冲突 | 390x844 | 1x | 9f71937552611bca336df438ffbfa01b59ca943efa99b8c2c3a589a3dc6ab678 |
| original-preferences-430x932.png | 原始风格 / 数学教材配置 | 430x932 | 1x | 5665b7e38d695452c08333d39e75004a6906f4c967063d7aaa79d90933466338 |
| original-preferences-empty-430x932.png | 原始风格 / 教材未配置 | 430x932 | 1x | 923921915de7f0d646ef3e8e0a31967627f0c8cc0a9572286bdff5192fc74e1c |
| original-version-change-430x932.png | 原始风格 / 更换教材版本 | 430x932 | 1x | 5bd0bebfd38c284fe8b4978b82d038b2bc24a5b20d7173bab0458b92e43dba8c |
| original-match-unique-430x932.png | 原始风格 / 唯一匹配，补充已有知识 | 430x932 | 1x | 1751a5d64258980b93d50372acacadcfb853a1a82aff6dac2838f6e1a965c32e |
| original-no-match-430x932.png | 原始风格 / 查无对应项 | 430x932 | 1x | 5ac37e69007b062f2c2e578327935f9c10f9b5fa0f418075b29e89c551794d53 |
| original-multiple-430x932.png | 原始风格 / 多个候选，等待家长选择 | 430x932 | 1x | a0074e10c69f9233c05e61f9337e072bd2e7bd2240796cf5a620bde65f92a716 |
| original-source-failed-430x932.png | 原始风格 / 教材来源暂不可用 | 430x932 | 1x | 8e0badba84a133c465a37c3982f91c2e109b45d2774ef4738085741e0c957511 |
| original-manual-430x932.png | 原始风格 / 明确补充家庭私有知识 | 430x932 | 1x | 8ddbaaef1648e16d1ff62c92391239b0cc48a522f8b28172972556dc8ec2dbe7 |
| original-readonly-430x932.png | 原始风格 / 只读教材配置 | 430x932 | 1x | dcaa4bff0c5eab8d8e74799bb5f859439aad4a8f0adf7784587f0ed2e31f246c |
| original-long-430x932.png | 原始风格 / 长知识名称 | 430x932 | 1x | 719b10538f8f3aa6fb5358fb75c404132de562d5f6d1239e34f27c3956b7256f |
| original-preferences-conflict-430x932.png | 原始风格 / 教材配置保存冲突 | 430x932 | 1x | 56e67e7b486d0b388d397d660b3262601f36a146da0b452e464576b302e47f08 |
| garden-preferences-430x932.png | 成长花园 / 数学教材配置 | 430x932 | 1x | 81fd7cd1c63462fbf1bc55f69e854b296aa562ec86ce4a766cdf42eff7529579 |
| garden-preferences-empty-430x932.png | 成长花园 / 教材未配置 | 430x932 | 1x | 21ed5a248bad99eaeb939fba390523991579675cc415da3964ce94dd09347227 |
| garden-version-change-430x932.png | 成长花园 / 更换教材版本 | 430x932 | 1x | a3560c9bb125dc6b7ee8651fe489c3ce5f020e45a1a55c6362a580ab88ad05c8 |
| garden-match-unique-430x932.png | 成长花园 / 唯一匹配，补充已有知识 | 430x932 | 1x | 2f8160965406fae93480b04e3c22b50fd4d28c2debc583d7d01f226c0158ecca |
| garden-no-match-430x932.png | 成长花园 / 查无对应项 | 430x932 | 1x | 326eafa71c6a8bebf76b1aded86eccbf07a84722df30e9949f4d54cd7bd17093 |
| garden-multiple-430x932.png | 成长花园 / 多个候选，等待家长选择 | 430x932 | 1x | bb121e898405e40554743caef97033f4a4316507058f389e8f29f05a01a9d4e3 |
| garden-source-failed-430x932.png | 成长花园 / 教材来源暂不可用 | 430x932 | 1x | 0e0ebd74b5f9ec09f4ada608b686112190e8193df0fda5b09960601aa847517d |
| garden-manual-430x932.png | 成长花园 / 明确补充家庭私有知识 | 430x932 | 1x | fe4c043c1f68536b54fd241f4c0d11b053a6de6a7c1389e72373182da29cf687 |
| garden-readonly-430x932.png | 成长花园 / 只读教材配置 | 430x932 | 1x | cf87e630ec2319b9eb3bad836eeb4ac10eeaa4478b074a32cf855a1adf21efd2 |
| garden-long-430x932.png | 成长花园 / 长知识名称 | 430x932 | 1x | c2b07597787c7afc92bb6c0f293f7b2b73cef3a886eec244cbfd7eeb94c3fa37 |
| garden-preferences-conflict-430x932.png | 成长花园 / 教材配置保存冲突 | 430x932 | 1x | 5bb146abe63b074b45798aa03048ca22902e0a7eab468611d463e9767d66da02 |
| space-preferences-430x932.png | 星际探索 / 数学教材配置 | 430x932 | 1x | 840440d6a6d3ee7891857ca748821b945fe53f0ce8c3437f6385a89313da2c4f |
| space-preferences-empty-430x932.png | 星际探索 / 教材未配置 | 430x932 | 1x | 86a9383d104123155bf3ff5bfa7387edf5893edb283a6a4c541684595cb20478 |
| space-version-change-430x932.png | 星际探索 / 更换教材版本 | 430x932 | 1x | 317dc3fb5a2777f0bb432996f6b38deb5f59f1b326b38c591ab738012b634322 |
| space-match-unique-430x932.png | 星际探索 / 唯一匹配，补充已有知识 | 430x932 | 1x | b7c1fdf980691b0c5eb08c89c253bcca3f0f2acdccde98cb9efbc4e0f1ace22f |
| space-no-match-430x932.png | 星际探索 / 查无对应项 | 430x932 | 1x | d0e7181160d583d8ef4bc9891663ac80cbd842cfe7d602db01734bda7c1d6b53 |
| space-multiple-430x932.png | 星际探索 / 多个候选，等待家长选择 | 430x932 | 1x | 1de2569b869d89810882026580b3fee79f8603a38a126667be7a93fa84c2205b |
| space-source-failed-430x932.png | 星际探索 / 教材来源暂不可用 | 430x932 | 1x | e06fee14c669f5cb34c37ffdbf28ca6714e0b9311608ecad3747f834c640b2b9 |
| space-manual-430x932.png | 星际探索 / 明确补充家庭私有知识 | 430x932 | 1x | 12fecb161e5ecc4b340911db5202341274429cc27e0f129920a0aae4c7c867da |
| space-readonly-430x932.png | 星际探索 / 只读教材配置 | 430x932 | 1x | 47a8b6dd5afaf0728fea18ead8ae490610ca5028b821f12f8471ba1b5ce87eb5 |
| space-long-430x932.png | 星际探索 / 长知识名称 | 430x932 | 1x | 296a469693c9673dc0fdbfd057ac657b8d317a77a168464fc7b29e61ad74b649 |
| space-preferences-conflict-430x932.png | 星际探索 / 教材配置保存冲突 | 430x932 | 1x | 404ea93f9dc7b96ac5d7fa03b422121203dd233673fd932adee4039c151cbd1f |
| midnight-preferences-430x932.png | 深海夜色 / 数学教材配置 | 430x932 | 1x | ee3929c38dd117dc0090213ea615119d82b39ac3510245515e7acee19930faee |
| midnight-preferences-empty-430x932.png | 深海夜色 / 教材未配置 | 430x932 | 1x | 80a01e0fe2de1104e1b627cb0f38b715185e4b8b5cffaac837c5ab6abd71c899 |
| midnight-version-change-430x932.png | 深海夜色 / 更换教材版本 | 430x932 | 1x | 74dae597c2256459b09b9fa28b4b3aee44a1f2b3d2693012cec8dad26a0f527c |
| midnight-match-unique-430x932.png | 深海夜色 / 唯一匹配，补充已有知识 | 430x932 | 1x | afba1bbdf92f404e0fd723d34b3844b0d658a5f6a72cc0f7080dea7b62d266a3 |
| midnight-no-match-430x932.png | 深海夜色 / 查无对应项 | 430x932 | 1x | d9a53611c8ef58dd41a18eb3f8d9b5008f7719d5b5d3c8d2e62c4148b6f90a2a |
| midnight-multiple-430x932.png | 深海夜色 / 多个候选，等待家长选择 | 430x932 | 1x | 562858e8d8aed8c9b85b1215a6081968542d1678f53bc332e4a883fe07884c8d |
| midnight-source-failed-430x932.png | 深海夜色 / 教材来源暂不可用 | 430x932 | 1x | 06208a012540683cfa75658c26dacd254f4eb5eb25d07edcd11f4a70621e4f81 |
| midnight-manual-430x932.png | 深海夜色 / 明确补充家庭私有知识 | 430x932 | 1x | 9aa06f4efe88f1db4763d8776d17f3dd768c0b452784d4937b58e9839bc18bd2 |
| midnight-readonly-430x932.png | 深海夜色 / 只读教材配置 | 430x932 | 1x | 8ab39fac480be44f9f94cf981f1fa7db01b63a8612d6a236474dda4edc062c52 |
| midnight-long-430x932.png | 深海夜色 / 长知识名称 | 430x932 | 1x | 8cf2cbcf01eca4265cc043179d6c511564d5a0b940e215845f56c355c08ed391 |
| midnight-preferences-conflict-430x932.png | 深海夜色 / 教材配置保存冲突 | 430x932 | 1x | b3f769e68dc4964b117fd25d3b2de14e0846b53dd7231d01346018983fa78bc9 |
| ocean-preferences-430x932.png | 海洋风格 / 数学教材配置 | 430x932 | 1x | 347dac8ad17aaf26019131ceae9479ccc71c920f5f4c3217f8c174625981ef6b |
| ocean-preferences-empty-430x932.png | 海洋风格 / 教材未配置 | 430x932 | 1x | 2d28ffc2fadfb0178555806f5e2f2d04717093ad11681e08e67f282f5c58d51e |
| ocean-version-change-430x932.png | 海洋风格 / 更换教材版本 | 430x932 | 1x | ed3817fd74e7605a784fafec1a5b883a009e5bcaed45165660b857a9c2d1a106 |
| ocean-match-unique-430x932.png | 海洋风格 / 唯一匹配，补充已有知识 | 430x932 | 1x | 747035986d628c313740806d08dd4bef91025195c57160f5963ad8d835da8da7 |
| ocean-no-match-430x932.png | 海洋风格 / 查无对应项 | 430x932 | 1x | 4bf68b89371f71193fd2bfbec44f3a2233fdf8b7bd50238af9dfcad4ca6b43f3 |
| ocean-multiple-430x932.png | 海洋风格 / 多个候选，等待家长选择 | 430x932 | 1x | 44f03858dd6021f57d4ae0d86c32311438700417951b4e9e96156c7ed82345af |
| ocean-source-failed-430x932.png | 海洋风格 / 教材来源暂不可用 | 430x932 | 1x | d1f60e05cc83756fc7061b64a95dbe3607f49225de405dbb3e529fe820cd9e98 |
| ocean-manual-430x932.png | 海洋风格 / 明确补充家庭私有知识 | 430x932 | 1x | 6f37f556120e221212df221f21e1cf5eabc4c7e9cfac909eeb40ea3375cbff33 |
| ocean-readonly-430x932.png | 海洋风格 / 只读教材配置 | 430x932 | 1x | 0da44deef34140414f9418b4a2f0a437156846a92bb5b86b5ab9422f892110d2 |
| ocean-long-430x932.png | 海洋风格 / 长知识名称 | 430x932 | 1x | 6174f047d5508f82cd16d1455e9c5d7e49b9cf9e5ac3a3bb41d5a7e8c2e50fdb |
| ocean-preferences-conflict-430x932.png | 海洋风格 / 教材配置保存冲突 | 430x932 | 1x | c686c2486197b3f8a5d4f61487df383bc3ae7c3a160faa9b72b2662d42ad5fab |
| tech-preferences-430x932.png | 科技风格 / 数学教材配置 | 430x932 | 1x | 99ec30731c27459dbb3442bfef13c386222a0be6c9ab6be00d2cffc7a1410413 |
| tech-preferences-empty-430x932.png | 科技风格 / 教材未配置 | 430x932 | 1x | ac67f9c2b5bec7833b90ee24681e6314192858e5369603651cabf12747ab015f |
| tech-version-change-430x932.png | 科技风格 / 更换教材版本 | 430x932 | 1x | c7fb8e7883324346b96da91e2fbebeee7ff3fbc98991bf48dd72cac8492db579 |
| tech-match-unique-430x932.png | 科技风格 / 唯一匹配，补充已有知识 | 430x932 | 1x | c743b96448030baf320ba732e089da1dcd0c3b2c894db3003c53d05e8e741fd9 |
| tech-no-match-430x932.png | 科技风格 / 查无对应项 | 430x932 | 1x | dd8ceedcad20a0f72a760a60540b6f391f9de041c33f984ed7460d66fbd7cfdb |
| tech-multiple-430x932.png | 科技风格 / 多个候选，等待家长选择 | 430x932 | 1x | 4e40f1a0a08d44af618714557dc3758cc6b1f7595fe07c3a5e3ce1ff6790e5e0 |
| tech-source-failed-430x932.png | 科技风格 / 教材来源暂不可用 | 430x932 | 1x | c4ca987c419519f100c0b520996683c4b4ff9df027115f85184307647fb9f47d |
| tech-manual-430x932.png | 科技风格 / 明确补充家庭私有知识 | 430x932 | 1x | 02b0c8157ca4e2dc7339b7c407f0b8ae7c20586a42d03bc00039b21d2023c2c6 |
| tech-readonly-430x932.png | 科技风格 / 只读教材配置 | 430x932 | 1x | 4dbb2db62c49b2082c703fdfcaf81b88287f5d19a2dad1ab5e6e17312a6026d4 |
| tech-long-430x932.png | 科技风格 / 长知识名称 | 430x932 | 1x | 2a66a8aed70e6426f8000760955eb926e1e60abc4b0adad96cba43e3a5ae8784 |
| tech-preferences-conflict-430x932.png | 科技风格 / 教材配置保存冲突 | 430x932 | 1x | f3df5aae4110be13cd88786543afcddd7ce199ef08b33f296468dcfd81eaf6d4 |
