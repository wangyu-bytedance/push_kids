# DREV-20261212-KEEP-EDITED-DRAFT-01 — 保留学习草稿

- Status: AWAITING_APPROVAL
- UI ID: UI-001
- Design Revision: DREV-20261212-KEEP-EDITED-DRAFT-01
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-001-KEEP-EDITED-DRAFT.md / KEEP-EDITED-DRAFT-SPEC-01
- Frontend spec path: docs/design/frontend/prototypes/DREV-20261212-KEEP-EDITED-DRAFT-01/FRONTEND-SPEC.md
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261212-KEEP-EDITED-DRAFT-01/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261212-KEEP-EDITED-DRAFT-01/index.html=ab8d2481a54b61cdd82c674864795f4994859b4d566e361a8ca4012646c7afa5
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

保留入口覆盖确认页、历史详情及待处理编辑表单。以服务端回执为准，失败留页重试，重进恢复输入而不恢复授权。版本冲突时可对照，放弃或继续编辑，旧数据不被静默覆盖。可拦截的离开动作提示保护输入。
10 个场景 × 6 个主题 × 2 个视口，共 120 张设计导出。
原生及真机 NOT_RUN。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
| original-receipt-390x844.png | 保留学习草稿 / original / 确认页 · 已编辑 | 390x844 | 1x | 32f5249ccd013698da573f21d9d75e69c2766f866cea0475f0e7a770e97cc560 |
| original-saving-390x844.png | 保留学习草稿 / original / 保留中 | 390x844 | 1x | 01423ed21975659d07a096bbd50979ecee8d7b094521766b5a31f3faa34d8c9b |
| original-done-390x844.png | 保留学习草稿 / original / 成功回执 | 390x844 | 1x | de76104a99ba64d06ac1d6592e92e468c1d858e8a85f29578a6421e0435a491c |
| original-reopen-390x844.png | 保留学习草稿 / original / 历史详情 · 继续编辑 | 390x844 | 1x | 189a551c9c6c44b46466578257b05566853e89489408c2107cb47ee157061aef |
| original-supplement-390x844.png | 保留学习草稿 / original / 新待处理项 · 编辑补充 | 390x844 | 1x | a15f2d4a03c873af4815247510ababd8a619bbc99421905056764819426deeee |
| original-failure-390x844.png | 保留学习草稿 / original / 失败重试 | 390x844 | 1x | 746430d91654eca0e3154e0c7856f6fc1f70dbe891571871c21e0c5d25a9d3f5 |
| original-conflict-390x844.png | 保留学习草稿 / original / 并发修改 | 390x844 | 1x | c2b3a66057f398d441cf7eec492a91de0c6e3f48650d05cc56c9d007820c81d2 |
| original-compare-390x844.png | 保留学习草稿 / original / 对照最新版 | 390x844 | 1x | b9f8957bea0c7f36e6e45b0cfc7f40c13b7f3e6d02697b888fba45fe916b643e |
| original-leave-390x844.png | 保留学习草稿 / original / 离开前保护 | 390x844 | 1x | 3ee9d70dc6956e4840eac84e01a5c045a80b3faad9f15e435c21200ceb292d41 |
| original-readonly-390x844.png | 保留学习草稿 / original / 只读查看 | 390x844 | 1x | 63b3de69fe2585026c82e14c2d562b7cbe2e88e95c478e10e85b481d93af2903 |
| garden-receipt-390x844.png | 保留学习草稿 / garden / 确认页 · 已编辑 | 390x844 | 1x | fb635674d15306cc5621ebc3b8da19e1d48a462a0821374c7a61965714ea93aa |
| garden-saving-390x844.png | 保留学习草稿 / garden / 保留中 | 390x844 | 1x | e97a89dff5e0362b6960cba14daae95e6743261ced212d2623ab4b656330dae2 |
| garden-done-390x844.png | 保留学习草稿 / garden / 成功回执 | 390x844 | 1x | 3b457db8bcf527f7400b436bd63de825676aa392d91f0d9e965665fb7006c90f |
| garden-reopen-390x844.png | 保留学习草稿 / garden / 历史详情 · 继续编辑 | 390x844 | 1x | 06549016300e04b47c6f69e9862771bd2b0bb9ef8e61046160d307b0e8c3ba03 |
| garden-supplement-390x844.png | 保留学习草稿 / garden / 新待处理项 · 编辑补充 | 390x844 | 1x | 1ca16c1215c0292162c72f0b0070bb49706604183408e78a9090b59489dad67d |
| garden-failure-390x844.png | 保留学习草稿 / garden / 失败重试 | 390x844 | 1x | dc83652408f6e5bf34a1e0f08fab3ee031de41ce33c23af066b879c0cc549c18 |
| garden-conflict-390x844.png | 保留学习草稿 / garden / 并发修改 | 390x844 | 1x | 96109461874ec7ece47bb9391ec181da29f4e7e74a51dc649de39f77ad07e07e |
| garden-compare-390x844.png | 保留学习草稿 / garden / 对照最新版 | 390x844 | 1x | 5015e4683bb613c7777834b9ae4e98b186e660c6050bde6d954c8621ddec975a |
| garden-leave-390x844.png | 保留学习草稿 / garden / 离开前保护 | 390x844 | 1x | 88319d77075272285094826e55247bcb4246f34b71d88edcca379b721afcd35b |
| garden-readonly-390x844.png | 保留学习草稿 / garden / 只读查看 | 390x844 | 1x | 6735d924ea81a9921ae57663544c7233ce5907948ed5bcd0936952cf413d061c |
| space-receipt-390x844.png | 保留学习草稿 / space / 确认页 · 已编辑 | 390x844 | 1x | 0bb1a541de52e2b6c112ebc65931458800209c51794e806064f73575b372afb9 |
| space-saving-390x844.png | 保留学习草稿 / space / 保留中 | 390x844 | 1x | ff95ba9f7f3c9c615530a95d6ef3fc881ffc3c7bbe78444c11f46943132a4018 |
| space-done-390x844.png | 保留学习草稿 / space / 成功回执 | 390x844 | 1x | ed7c057dfa51f9ec212a2a15a00de6e811706e0f0d9b6207e78a73fdd2b7dc81 |
| space-reopen-390x844.png | 保留学习草稿 / space / 历史详情 · 继续编辑 | 390x844 | 1x | befe4c1d3c021bad1a5dfd8cda825993c965b71712fee13113c8aa89c0970f94 |
| space-supplement-390x844.png | 保留学习草稿 / space / 新待处理项 · 编辑补充 | 390x844 | 1x | f41b8dc8fee3e24434df5be8a73f7cc1b7d6992f9c18cc47c4dec5be405bd3e5 |
| space-failure-390x844.png | 保留学习草稿 / space / 失败重试 | 390x844 | 1x | 727600faa757388241139793af4fac2ae5db7e46b35286b37d12815554afdec2 |
| space-conflict-390x844.png | 保留学习草稿 / space / 并发修改 | 390x844 | 1x | 1439bc961bfa49e0dddceaaca36483a616658afecbd706b9ffa64c2feef9f7e4 |
| space-compare-390x844.png | 保留学习草稿 / space / 对照最新版 | 390x844 | 1x | 235ea4d33aacba84df7cc754853f19b3beecf068a665da86d3ba7d16a2f502dd |
| space-leave-390x844.png | 保留学习草稿 / space / 离开前保护 | 390x844 | 1x | 1473bb034366310b4220540d383393e464788b186e2302b15d7e95f3a97f2285 |
| space-readonly-390x844.png | 保留学习草稿 / space / 只读查看 | 390x844 | 1x | 45d066ef20c2adf644b47916be9b1751067eb07654cb4b1d89e7eadc18626ec0 |
| midnight-receipt-390x844.png | 保留学习草稿 / midnight / 确认页 · 已编辑 | 390x844 | 1x | c9fd6915d47d5aad5fcf3110b1fe021cea287ef0d2e8a6d7fcf8c92ae66b2787 |
| midnight-saving-390x844.png | 保留学习草稿 / midnight / 保留中 | 390x844 | 1x | 7c0189d533d9531b8aa9d63115457b73b2d6574dc2be7b94bdddb8b09ae7301e |
| midnight-done-390x844.png | 保留学习草稿 / midnight / 成功回执 | 390x844 | 1x | b228ee50e80314a1ff77e87b752b2f6402f771727a11958ca68f2b47ac1a2764 |
| midnight-reopen-390x844.png | 保留学习草稿 / midnight / 历史详情 · 继续编辑 | 390x844 | 1x | 32157bb60a88e5156d2cb1b5c2f894c827ff0a7d29af5f065ada2be67b7feb14 |
| midnight-supplement-390x844.png | 保留学习草稿 / midnight / 新待处理项 · 编辑补充 | 390x844 | 1x | 640cdf023b7a67a1e1f051cc836b65ef6f7eae6446e7518b4f99d7df24c585f5 |
| midnight-failure-390x844.png | 保留学习草稿 / midnight / 失败重试 | 390x844 | 1x | 1ce5643108caa9bf72fcbf75b16c360ef22d5c9af73ca301bf84c051891aef1a |
| midnight-conflict-390x844.png | 保留学习草稿 / midnight / 并发修改 | 390x844 | 1x | 0321f8fb4900a940f0ce9aedb2aedd42a8c79f53a2bea63e5316006a602d012e |
| midnight-compare-390x844.png | 保留学习草稿 / midnight / 对照最新版 | 390x844 | 1x | 91c079efac47c8258446b7fdd9c1da17d3eab99f31a2ec29452745d7146d269b |
| midnight-leave-390x844.png | 保留学习草稿 / midnight / 离开前保护 | 390x844 | 1x | 31552a3a72427c448f9651c012e250ee3e03e052371ecda2631628112000841f |
| midnight-readonly-390x844.png | 保留学习草稿 / midnight / 只读查看 | 390x844 | 1x | dfc50ea0259dba120b2a75e28daebec11d308ade5b09248cc672eac911ae0dd8 |
| ocean-receipt-390x844.png | 保留学习草稿 / ocean / 确认页 · 已编辑 | 390x844 | 1x | 164ed74a603969c66e60f22d15ab833a8d8673325ed4fc9a8edb3a532817b5d5 |
| ocean-saving-390x844.png | 保留学习草稿 / ocean / 保留中 | 390x844 | 1x | 5691adda2bbb7fb02d7daaa0cd3846b4af72b9a9a25039e4b5bd07d7b9ed0f2b |
| ocean-done-390x844.png | 保留学习草稿 / ocean / 成功回执 | 390x844 | 1x | 2ab97f9c37d5e3060db01ec7a6e11e78d5b4327adc11d0f42fc2718915771add |
| ocean-reopen-390x844.png | 保留学习草稿 / ocean / 历史详情 · 继续编辑 | 390x844 | 1x | 0782e8b1bf908ddd2eea5ad306c4d08b9e5bf5a44e61d9e8d6bcb99242415428 |
| ocean-supplement-390x844.png | 保留学习草稿 / ocean / 新待处理项 · 编辑补充 | 390x844 | 1x | 5dbff06051f2fb2f40f41028fa90eab908ca718cfdb7981de3938440e6a8fb68 |
| ocean-failure-390x844.png | 保留学习草稿 / ocean / 失败重试 | 390x844 | 1x | 3ee126154253c7d9c02c3a4d8c91be63d4aba8320f1b2994c73e81e920181397 |
| ocean-conflict-390x844.png | 保留学习草稿 / ocean / 并发修改 | 390x844 | 1x | 75cd34d3e6f06403fe2617960664cd07c01cd61365e7520ad6a6756f2cf839ae |
| ocean-compare-390x844.png | 保留学习草稿 / ocean / 对照最新版 | 390x844 | 1x | b399d68ab1c408c705c316d6295dea994c3c2eb18aa95f70d8eb7ba675792014 |
| ocean-leave-390x844.png | 保留学习草稿 / ocean / 离开前保护 | 390x844 | 1x | e8918bbc4a2e1bde0c8a435ea41be86e064453cf00855abba5809937dd49d21b |
| ocean-readonly-390x844.png | 保留学习草稿 / ocean / 只读查看 | 390x844 | 1x | f3a0150d1a1ed397f1d57770697368762c10358c776305e749228580b59b77f6 |
| tech-receipt-390x844.png | 保留学习草稿 / tech / 确认页 · 已编辑 | 390x844 | 1x | 2f600bea56ba4626f89152057c32ad44cee4d64d00ea15f44cd8c95024c71069 |
| tech-saving-390x844.png | 保留学习草稿 / tech / 保留中 | 390x844 | 1x | 25143c6e47a07d62a4e365fe0cab1b9f9d2262422cbc35c68b1c38a34616d52a |
| tech-done-390x844.png | 保留学习草稿 / tech / 成功回执 | 390x844 | 1x | 26a590376f0b8cd3df33bb72474c7c875cee2f22be18cd907f42d3b4425ab1db |
| tech-reopen-390x844.png | 保留学习草稿 / tech / 历史详情 · 继续编辑 | 390x844 | 1x | 1bbbb85344f08dab02b863524a2900264dff66b179370d74d7af605f8522c896 |
| tech-supplement-390x844.png | 保留学习草稿 / tech / 新待处理项 · 编辑补充 | 390x844 | 1x | 17d6b01c7498ca9f2b12a1babb84d11ff7b0d6a8b7a53f255ab911744e39d06b |
| tech-failure-390x844.png | 保留学习草稿 / tech / 失败重试 | 390x844 | 1x | a2eb0faddd09fe06b7d7e996db25455e6ebfd75315eae10f667820dfa2230470 |
| tech-conflict-390x844.png | 保留学习草稿 / tech / 并发修改 | 390x844 | 1x | 1862a4883a9bbbb308b07afdb3ae33fe2e462b89c28fe528d5b2f17ab8b6c336 |
| tech-compare-390x844.png | 保留学习草稿 / tech / 对照最新版 | 390x844 | 1x | 4e3e35d115b0ab8b3b0d7e055d1994f82bba0b2655ea44738efe81473215323f |
| tech-leave-390x844.png | 保留学习草稿 / tech / 离开前保护 | 390x844 | 1x | cb685001d4da56b9224213919c559dd7eb297286f134f9c2f738941de66369f1 |
| tech-readonly-390x844.png | 保留学习草稿 / tech / 只读查看 | 390x844 | 1x | 283fd8383bc8ceaf90e4475a4350b771ed25f10126afb5461599bc6e162776f5 |
| original-receipt-430x932.png | 保留学习草稿 / original / 确认页 · 已编辑 | 430x932 | 1x | 3d3e2cff1ddb4cd62024390d925798b0576f8130201e01e4b6af0075b836e1e8 |
| original-saving-430x932.png | 保留学习草稿 / original / 保留中 | 430x932 | 1x | ddcf59acc5790c2ee738533435b469fc4d35647cbba359405e396624b944f500 |
| original-done-430x932.png | 保留学习草稿 / original / 成功回执 | 430x932 | 1x | 7f4c2843412d5c6f4a59815a6e4d9a54ab566ada328df8a1ba1cdeb95ef3728f |
| original-reopen-430x932.png | 保留学习草稿 / original / 历史详情 · 继续编辑 | 430x932 | 1x | 523e063c98ed076ee8f8d217258beb29bfd51504a61e1dee856549f45ce4996b |
| original-supplement-430x932.png | 保留学习草稿 / original / 新待处理项 · 编辑补充 | 430x932 | 1x | 1660abbb756c619200545c99558a7aaf514fe1292cc9fd5500d02f5125c1c5bc |
| original-failure-430x932.png | 保留学习草稿 / original / 失败重试 | 430x932 | 1x | 1846af9b3661991722ffe6001ac2d6e1b325477e6298472a160e2c8fab62e665 |
| original-conflict-430x932.png | 保留学习草稿 / original / 并发修改 | 430x932 | 1x | 7c0e0c7c90a42b5069ac3b34504217d333922e29f77091d36639af58118cc8ae |
| original-compare-430x932.png | 保留学习草稿 / original / 对照最新版 | 430x932 | 1x | 24b952d8e57abaa0563ddd94dd988833b4b85ed0ac0bf37b46b6208f263b3958 |
| original-leave-430x932.png | 保留学习草稿 / original / 离开前保护 | 430x932 | 1x | bbc74ec32516f6902b76026a7962c1fd0f427fe93e0e8988efad69be65951738 |
| original-readonly-430x932.png | 保留学习草稿 / original / 只读查看 | 430x932 | 1x | a55c047f56ce4a0ffb49b6b4d94f8794644cda7a1ae41fbfa949c0d78b87e131 |
| garden-receipt-430x932.png | 保留学习草稿 / garden / 确认页 · 已编辑 | 430x932 | 1x | 711bd764c27ed90450cd3a75b1181ad90b23f8002f16edb5c1913c634ea2da70 |
| garden-saving-430x932.png | 保留学习草稿 / garden / 保留中 | 430x932 | 1x | f79471438d9cf8681493949e0c7e56f95c09f1c7fc7401cbae9fe808907bc40c |
| garden-done-430x932.png | 保留学习草稿 / garden / 成功回执 | 430x932 | 1x | 41afd4134ffaea60d73694445d88c749253295de2a44a2dfcc485ba39cc7b6f1 |
| garden-reopen-430x932.png | 保留学习草稿 / garden / 历史详情 · 继续编辑 | 430x932 | 1x | 011bdf08f8391ae2c26e8522554a94919fffdb85e1d709aacaf62c6e7b837729 |
| garden-supplement-430x932.png | 保留学习草稿 / garden / 新待处理项 · 编辑补充 | 430x932 | 1x | 84d76a19818c74c8442e59339940a09dfd9a337da95cb57de103f1f08bd16e4b |
| garden-failure-430x932.png | 保留学习草稿 / garden / 失败重试 | 430x932 | 1x | 477257d598dc7bc46a87263d252da91a0362b873e717c627578d41af565746e2 |
| garden-conflict-430x932.png | 保留学习草稿 / garden / 并发修改 | 430x932 | 1x | 17d6fddcc4bebc7615e518500649b5a2b3f0c886fdddeb8ac1f661526f9ee00e |
| garden-compare-430x932.png | 保留学习草稿 / garden / 对照最新版 | 430x932 | 1x | df3e89a875654faa54ff3856755e7fa1fd82ccaf9c71792f0eb499efbe47f4f1 |
| garden-leave-430x932.png | 保留学习草稿 / garden / 离开前保护 | 430x932 | 1x | fe4fcd9caf5ee31ad3175fd79f48fb9d47b45d557bb6fe4f7c80e3be48d54e36 |
| garden-readonly-430x932.png | 保留学习草稿 / garden / 只读查看 | 430x932 | 1x | 2c2fc845643b544cb41ab2ae02b0f2694f0c0d1520fc94e76f576cd6f81abdac |
| space-receipt-430x932.png | 保留学习草稿 / space / 确认页 · 已编辑 | 430x932 | 1x | c3d6f1df493bb357f9d2667504c6f76e0f7f88b68edca6838e0f726b4011c0d9 |
| space-saving-430x932.png | 保留学习草稿 / space / 保留中 | 430x932 | 1x | 81b9a6da8e8f12d2677070c1220753a56b8077b6a21255d9d59431673c8db5b5 |
| space-done-430x932.png | 保留学习草稿 / space / 成功回执 | 430x932 | 1x | c39c03569a2a507ea64de3844e8cd3ac9bbbc39013c4bd6b095f284e78b5d70b |
| space-reopen-430x932.png | 保留学习草稿 / space / 历史详情 · 继续编辑 | 430x932 | 1x | e254439213b3189d3db66d317f3eb325f49913b11685139ec18ffd155135652c |
| space-supplement-430x932.png | 保留学习草稿 / space / 新待处理项 · 编辑补充 | 430x932 | 1x | 91f75f410638f051cccdfd358687f58688628297d3b34d8ede98290af755a562 |
| space-failure-430x932.png | 保留学习草稿 / space / 失败重试 | 430x932 | 1x | ff11d0ecb11e727a8b55204fa4a932fdcee12df4e0cf074414bcf886af923bd6 |
| space-conflict-430x932.png | 保留学习草稿 / space / 并发修改 | 430x932 | 1x | c147cb4949d5a22e51424cf9b91cfccb6c1a04e8b4f176beee124a7353dd1e7e |
| space-compare-430x932.png | 保留学习草稿 / space / 对照最新版 | 430x932 | 1x | b2f8f59fea3245727d8d9624e1c45a74eed1306e41ff5813a98b1f72eb57e127 |
| space-leave-430x932.png | 保留学习草稿 / space / 离开前保护 | 430x932 | 1x | 5462c3137f1c14715a3a3241cdd1b9f3eac7e9c1f036f1a4eac85691c158ab44 |
| space-readonly-430x932.png | 保留学习草稿 / space / 只读查看 | 430x932 | 1x | 989014b5abd8e1437af2654cda323b3f6448b300efcdf382676ab6149d7bf1f8 |
| midnight-receipt-430x932.png | 保留学习草稿 / midnight / 确认页 · 已编辑 | 430x932 | 1x | d8ea8d3147aa6df7bd63c535b423f2df077ad2b673712704493345cd99848432 |
| midnight-saving-430x932.png | 保留学习草稿 / midnight / 保留中 | 430x932 | 1x | 7630ea42b6c29617fe4239faa6a631b5d54cb091e56d4ed208ed9fa953d5b046 |
| midnight-done-430x932.png | 保留学习草稿 / midnight / 成功回执 | 430x932 | 1x | bc7014b68af4e976b8968dec636d080c0c2e6e5d8990d4cea258f1053cc11caa |
| midnight-reopen-430x932.png | 保留学习草稿 / midnight / 历史详情 · 继续编辑 | 430x932 | 1x | 9aa20dc9edeaf0d2d28c330f6959e1d2f4b23eb4f70737d313990c6f7706cc37 |
| midnight-supplement-430x932.png | 保留学习草稿 / midnight / 新待处理项 · 编辑补充 | 430x932 | 1x | 871646851969d2af6ee9b28f16ba932f8873fe890ea8581ab4f50d282b612c77 |
| midnight-failure-430x932.png | 保留学习草稿 / midnight / 失败重试 | 430x932 | 1x | 14a4921a2828a7aba2da96d25b1d8a413ea0ebcefc05010050bf4f83c618ffb3 |
| midnight-conflict-430x932.png | 保留学习草稿 / midnight / 并发修改 | 430x932 | 1x | ad0f4759b16c3cd66d5e92f28181b17a9219bd0e542187ef966c747a0af269b1 |
| midnight-compare-430x932.png | 保留学习草稿 / midnight / 对照最新版 | 430x932 | 1x | 9bfec149b5f4f2d3aa5e2494c09eeccc304f25d82fe9c4b0cf96d40647503b40 |
| midnight-leave-430x932.png | 保留学习草稿 / midnight / 离开前保护 | 430x932 | 1x | 153292d7ad66371ebb5c9686ab1401b92081a04437e08092700a764264ab4637 |
| midnight-readonly-430x932.png | 保留学习草稿 / midnight / 只读查看 | 430x932 | 1x | 114c123847d0343e3457a3d433f33e1caf6315acf857772b41f32206df80b900 |
| ocean-receipt-430x932.png | 保留学习草稿 / ocean / 确认页 · 已编辑 | 430x932 | 1x | d8ab15490991e0e2db635fab091d34f959738400d43b4e8887abaf60bfb698ec |
| ocean-saving-430x932.png | 保留学习草稿 / ocean / 保留中 | 430x932 | 1x | 186512fb38982d058b0342240be9bb256881c65cfc52f84e0ba2568a7512c5cc |
| ocean-done-430x932.png | 保留学习草稿 / ocean / 成功回执 | 430x932 | 1x | 95829e4553b57798dfb69106ef888cc24101e28bc514e740a89ecf8514a99f38 |
| ocean-reopen-430x932.png | 保留学习草稿 / ocean / 历史详情 · 继续编辑 | 430x932 | 1x | 4cd734c75bb362aea8fe0452e49bb609d7e44c410ecc53080829e43a155f12fb |
| ocean-supplement-430x932.png | 保留学习草稿 / ocean / 新待处理项 · 编辑补充 | 430x932 | 1x | f282aff7a038b638e187a28d8b5fa560e047b9031b81db70651031e72536c72e |
| ocean-failure-430x932.png | 保留学习草稿 / ocean / 失败重试 | 430x932 | 1x | a0b10c09b522d1fb729b23efcb8d844df31edb382fda7b51c90d989e731741c2 |
| ocean-conflict-430x932.png | 保留学习草稿 / ocean / 并发修改 | 430x932 | 1x | 5d10b13e8e2bbcc01eff179ff080e714c604403aff78ad5497c0685fe2666961 |
| ocean-compare-430x932.png | 保留学习草稿 / ocean / 对照最新版 | 430x932 | 1x | 8b99e528da86a8d3b9f2746495bad72a2bb805bd9de5ecf231c5c272cdb12628 |
| ocean-leave-430x932.png | 保留学习草稿 / ocean / 离开前保护 | 430x932 | 1x | 266353e26042901db2cad980eacba1e1a60021a0b8b7fc3e017fdcb9a9bbcad2 |
| ocean-readonly-430x932.png | 保留学习草稿 / ocean / 只读查看 | 430x932 | 1x | 481c17136788bd5a4f9cd79d7265b8eeea7ca5efc6e63c8efdf0250088611997 |
| tech-receipt-430x932.png | 保留学习草稿 / tech / 确认页 · 已编辑 | 430x932 | 1x | d178c0f72800d982739ea59913bcb34443106f8d52cf6d2d5bd825f6c5d3b8e0 |
| tech-saving-430x932.png | 保留学习草稿 / tech / 保留中 | 430x932 | 1x | 04e089cddd44d30aad4619fa8bfa8b04c1f24efe50d194e3f14a4d26ef7b4aa1 |
| tech-done-430x932.png | 保留学习草稿 / tech / 成功回执 | 430x932 | 1x | 6e5fa7b507e8d13427c260ad9a466a9bda902cd0e8a8af89689138547c07b0d0 |
| tech-reopen-430x932.png | 保留学习草稿 / tech / 历史详情 · 继续编辑 | 430x932 | 1x | 5c32037470d86115a883e0d177bed1f4935a4210edea16f462d4d4d371b7aa4d |
| tech-supplement-430x932.png | 保留学习草稿 / tech / 新待处理项 · 编辑补充 | 430x932 | 1x | def50d503392b0e1d1e270755eb7c365f4a3bde2360ad6b85c8b1a913b02b2ea |
| tech-failure-430x932.png | 保留学习草稿 / tech / 失败重试 | 430x932 | 1x | 381da79888a362ea49ba5a2122e4759e1748d4a76f10755467c01ecb3b7882cc |
| tech-conflict-430x932.png | 保留学习草稿 / tech / 并发修改 | 430x932 | 1x | 42d88e5837cb0205c313827b9b6b71aad51fcf15484348963b550bb5eee9420b |
| tech-compare-430x932.png | 保留学习草稿 / tech / 对照最新版 | 430x932 | 1x | 4ef21c29736f43dfe9536c5f2231b994d6e94cb0044d72ea43919919023eeee8 |
| tech-leave-430x932.png | 保留学习草稿 / tech / 离开前保护 | 430x932 | 1x | ce266a3a605696b49a0c6ec309d74593d59678c3599fe4c83e53b90495a51cf4 |
| tech-readonly-430x932.png | 保留学习草稿 / tech / 只读查看 | 430x932 | 1x | 9bdf96e057813c6a2931a620276bad3adce1d72ee8dc369eff02696d70198e9b |
