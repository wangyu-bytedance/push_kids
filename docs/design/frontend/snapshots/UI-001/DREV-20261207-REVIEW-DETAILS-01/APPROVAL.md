# DREV-20261207-REVIEW-DETAILS-01 — 候选设计审批清单

- Status: APPROVED
- Superseded by: DREV-20261207-REVIEW-DETAILS-02；用户2026-12-07批准复用方案，接管尚未实施的UI；本冻结源/截图SHA保持。
- UI ID: UI-001
- Design Revision: DREV-20261207-REVIEW-DETAILS-01
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md / CATALOG-DETAILS-SPEC-01
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/index.html=6cdcd7ec0f25a4d9ce6a9475c92671534e803e0761152f6969a0a1baeca0cae4
- Approved by: 产品负责人（用户）
- Approved at: 2026-12-07
- Approval evidence: 本聊天对唯一待批准的Spec01 + Architecture01 + DREV01回复“好的 把内容补充到数据库”；优先交付数据库补充切片。批准源与导出SHA保持原字节。

HTML候选导出96份，六主题×两视口×八状态。导出为固定视口下的完整滚动内容截图，允许高度超过视口，不隐藏溢出。横向溢出与44px热区检查PASS。原生节点、截图、系统大字、读屏与真机NOT_RUN；不将HTML设计导出作原生验收。

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
| original-inventory-390x844.png | original/inventory | 390x844 | 1x full-page | c353056b2e60fd844a044623f458e35b8f19abced781afe7e555b31e34965045 |
| original-inventory-answer-390x844.png | original/inventory-answer | 390x844 | 1x full-page | c4d2c1fdc64f7f642058a63204c055198881b21cdb2fd72f861dcab6c11a17e2 |
| original-record-390x844.png | original/record | 390x844 | 1x full-page | 491a4dadb139e33d9f9b26c12752551d02ff18df1b91edf47bea584a4abecaf5 |
| original-today-390x844.png | original/today | 390x844 | 1x full-page | 95294f19748ecd09f5065e886905513703281dd38391becaa0df96647f47fd9b |
| original-loading-390x844.png | original/loading | 390x844 | 1x full-page | 74d05256edcc4fb8f42394e585a7c8632bbbd154b6c1ef26b4c5458198dcdb4f |
| original-error-390x844.png | original/error | 390x844 | 1x full-page | 6aab5a463d58a4040a48010942a599b8834f92da9b120f07707a0f9398cce376 |
| original-missing-390x844.png | original/missing | 390x844 | 1x full-page | 602375d72e317ff16675585be7dde22c7ddec12c4cf91fa56ac1e20b5d481883 |
| original-readonly-long-390x844.png | original/readonly-long | 390x844 | 1x full-page | 37f1c41ce569a9515e931f0211fc50c5d5f103b8cb4987ae60a4a82576f34a71 |
| garden-inventory-390x844.png | garden/inventory | 390x844 | 1x full-page | 009c17ff4a879064b97c91116e924661a0473e5fb27de4133b0f8bc5308eed38 |
| garden-inventory-answer-390x844.png | garden/inventory-answer | 390x844 | 1x full-page | fe678c527145eb6772489613a511fda6524798f6a80705c5a4690a468a2c4184 |
| garden-record-390x844.png | garden/record | 390x844 | 1x full-page | eaba1dcf1a97846f9e3a8dbfae5d4995ae582bd1a40402c3345622bbb2e214ed |
| garden-today-390x844.png | garden/today | 390x844 | 1x full-page | d439756f2ad890a9eb38ac36fba9fe44453fe0e9e710ce3dd426a595d9f2ddd0 |
| garden-loading-390x844.png | garden/loading | 390x844 | 1x full-page | 758b194cd910c49871ef3e3615a74fe1ab3ae48c36847b646cd4891b36f72a0b |
| garden-error-390x844.png | garden/error | 390x844 | 1x full-page | ba8a9ca176f187a1de2e65f5c5931d244e4ac8c9d57847bc9b5dfbacbdf303f1 |
| garden-missing-390x844.png | garden/missing | 390x844 | 1x full-page | 098610f08675b666b96858486abaef770b30aedfdd0127b5e7e7116aee011b69 |
| garden-readonly-long-390x844.png | garden/readonly-long | 390x844 | 1x full-page | 1ce35f0be21818ddf7e83da8624a8b2457f67d23ebdd1c6befefa13c26313171 |
| space-inventory-390x844.png | space/inventory | 390x844 | 1x full-page | e059646e8e14d6c1280727e92cd69d999ee32826a04d39cdbc63c5d7a6cabcac |
| space-inventory-answer-390x844.png | space/inventory-answer | 390x844 | 1x full-page | 412f53de5a03df548b97c8e264118c1b2537d094ace4ce8d9e8f70a248138368 |
| space-record-390x844.png | space/record | 390x844 | 1x full-page | 9d11d60990987e95866c607ea1fbb576a1d96bed715546e0f0b24de8482937cf |
| space-today-390x844.png | space/today | 390x844 | 1x full-page | 6cb61256e52f4eeb410c8338b9dc390973d7d8a2af4136e97513b39924e32b6e |
| space-loading-390x844.png | space/loading | 390x844 | 1x full-page | a995c5f42f60cbb03c0a6e7264030c689088a7ac97864b523586ce1d42dc1517 |
| space-error-390x844.png | space/error | 390x844 | 1x full-page | 07b028cfc0202c4dad8be8752cd6114fbc5801be6522ed33ab1951499a2d3f8a |
| space-missing-390x844.png | space/missing | 390x844 | 1x full-page | 358573b1c4215b64a59c8de70190d157dd0c9ba7f2845b019eeb2b7c5c7fd105 |
| space-readonly-long-390x844.png | space/readonly-long | 390x844 | 1x full-page | 6593f8cd4c4c81d346c2760fdb262c8d8cf4ee56fec8a4e6de05cee6260d9217 |
| midnight-inventory-390x844.png | midnight/inventory | 390x844 | 1x full-page | ce70de7a5770affaf9af23b9fd7830f80cc4a6ff30025fe693896e68b515b705 |
| midnight-inventory-answer-390x844.png | midnight/inventory-answer | 390x844 | 1x full-page | cf8d2c05efe708586dd9c191cea3b495b48786193f5a704f5f5d64c93c016a07 |
| midnight-record-390x844.png | midnight/record | 390x844 | 1x full-page | f0af6ba8e7b986b273856bdaee7c59b3e01576fc95f04288732aede6422baf31 |
| midnight-today-390x844.png | midnight/today | 390x844 | 1x full-page | caa7f777cc60fcfd3b733fb630ee616b458ca848229e99091d5a1b59b2667a90 |
| midnight-loading-390x844.png | midnight/loading | 390x844 | 1x full-page | 448e5aaa145e2897bab4fe078bfa0741500817960d0818ea913bf49a0bc72371 |
| midnight-error-390x844.png | midnight/error | 390x844 | 1x full-page | 16922395e3e71d35f56d65360beb8e7dc3571e8c84df7787e02445b57dc64127 |
| midnight-missing-390x844.png | midnight/missing | 390x844 | 1x full-page | 16538dd544fc100d6708960d0d22a5980c4fa52994a9e485616f929485526d40 |
| midnight-readonly-long-390x844.png | midnight/readonly-long | 390x844 | 1x full-page | 24b2a4a7db085ea891eac7ac725f15b58aae53cb2a49f16fb70e61bae0c2800a |
| ocean-inventory-390x844.png | ocean/inventory | 390x844 | 1x full-page | 77c79d573e5ab2c49bc2f04c5aad73fc2cada46fb13f78890f91cd81879b64b8 |
| ocean-inventory-answer-390x844.png | ocean/inventory-answer | 390x844 | 1x full-page | 1b3525e120a80314d872b7ee602cf3c0dd0a1960584556ac7fa4b55cae0ba8e8 |
| ocean-record-390x844.png | ocean/record | 390x844 | 1x full-page | 26eb66c98e6f4592f5b4805eba4563efc48a7d77b4497c08db64b00a504b23cb |
| ocean-today-390x844.png | ocean/today | 390x844 | 1x full-page | 314299b5a8619f0e2c12741de613ad96dc32bc59f55ae2e875b85248919fd8bf |
| ocean-loading-390x844.png | ocean/loading | 390x844 | 1x full-page | b7e1617a702ca9d44c73664c3fba7d6df3d9192a04534e446c6100a0509fd6c9 |
| ocean-error-390x844.png | ocean/error | 390x844 | 1x full-page | b234f92897b20ac8f63f7deb5a843f2a021481b97abaa6a59354474b47a48a4a |
| ocean-missing-390x844.png | ocean/missing | 390x844 | 1x full-page | df251f727880da84329129817a9d0cd02eea6d307881c7a84814a74be0d9438a |
| ocean-readonly-long-390x844.png | ocean/readonly-long | 390x844 | 1x full-page | 6498ab413bab1f9c1b62aa4d473668df569b0430100aaba69af7b591534e7b68 |
| tech-inventory-390x844.png | tech/inventory | 390x844 | 1x full-page | e1f1c98f7f1a55ef642eec89c7b731df07420c4b8dc56316b65556314bccc696 |
| tech-inventory-answer-390x844.png | tech/inventory-answer | 390x844 | 1x full-page | d7d0a02e904809937713da61da2b4941ab846f8e285d223ba19ee706c61449a9 |
| tech-record-390x844.png | tech/record | 390x844 | 1x full-page | 0073ac3fed9437bcd3b4309d87ecaf59f0e7c670ff3c786c084496eea52cd7f0 |
| tech-today-390x844.png | tech/today | 390x844 | 1x full-page | d6da00b960aad23b2b9dc1802499bd569abc4033d2804c99c2a69754836e3d8d |
| tech-loading-390x844.png | tech/loading | 390x844 | 1x full-page | 852ba742666a90ddee1919076dc01ea8cccebaf3871e9bc6c2d21bbdff50df98 |
| tech-error-390x844.png | tech/error | 390x844 | 1x full-page | a7c5ba836e689a847378d044060bdbfd6afbb700beea7a049226909d6e9e6d00 |
| tech-missing-390x844.png | tech/missing | 390x844 | 1x full-page | b90634a9509a36545c9d880f10a705e97671202915e28d14d63414c2cbe26cd3 |
| tech-readonly-long-390x844.png | tech/readonly-long | 390x844 | 1x full-page | 507935a38089002c6c8fbf91640ce4cc745949871657c6ac72d0e48dfcb6aa72 |
| original-inventory-430x932.png | original/inventory | 430x932 | 1x full-page | 97f1c6b82991a6f1b53f54bb2a8a36c76aa2b4f9cbbf30fff1b283417b9ef766 |
| original-inventory-answer-430x932.png | original/inventory-answer | 430x932 | 1x full-page | db0d2205b539b7cce2398d8ea78f1792d71c8b7e8888610a1e5cf8cd83f93fff |
| original-record-430x932.png | original/record | 430x932 | 1x full-page | 7bce9d66f5f753c937c2a5045c289a30cc7f137703858cdad4a5cc3cddcc9146 |
| original-today-430x932.png | original/today | 430x932 | 1x full-page | c669793dd5be4a9e51416e63f973a7aa03113c5c4a36b69d3c41bcefeaa439e1 |
| original-loading-430x932.png | original/loading | 430x932 | 1x full-page | 9df2edb4bceb0f69b3aff45617ea20869ece69d2765ff6cef1c1e4cf65472da0 |
| original-error-430x932.png | original/error | 430x932 | 1x full-page | 34f45403112daf66182850a6a4b16b543173dc3dc2b4408845cae52df178b545 |
| original-missing-430x932.png | original/missing | 430x932 | 1x full-page | 1863906063a74a7e047434ab7a8013e37c37cab0a6637b95932bb6af669b9f16 |
| original-readonly-long-430x932.png | original/readonly-long | 430x932 | 1x full-page | ecb857d2f1b1ecb5c5dcc1933e6fb43fa8561896eeb41b3d2f3e6e0a189dde1d |
| garden-inventory-430x932.png | garden/inventory | 430x932 | 1x full-page | 94190d785d9304d63193beb86d2315f0c2538f528271c46bf8fa5e1c2e27bfc8 |
| garden-inventory-answer-430x932.png | garden/inventory-answer | 430x932 | 1x full-page | 5d0d0f437593f82dd697f9bfe5766dc050ce42fefa1dbe27009c0650b828c269 |
| garden-record-430x932.png | garden/record | 430x932 | 1x full-page | 83fe54a1bdb36d7a3e1882d4341f7a18cb3ec212955f5496292137784419ee40 |
| garden-today-430x932.png | garden/today | 430x932 | 1x full-page | d9b131588b8056eac7223e0ac79f5a7d4c86468d9099ad2f535fc2cf6dde7652 |
| garden-loading-430x932.png | garden/loading | 430x932 | 1x full-page | 0f7ec7af952a0a2cf436970cc2530789edfd6d33760d5e95648e247c830b5ede |
| garden-error-430x932.png | garden/error | 430x932 | 1x full-page | a3333f4395c9061f2e38fde19aeb89a1c1edcc3c142552e7409285c1ba1c1cce |
| garden-missing-430x932.png | garden/missing | 430x932 | 1x full-page | 954a4dcb0381297cda450debf18a33326f2b49c56527f078da21bd5797ba50db |
| garden-readonly-long-430x932.png | garden/readonly-long | 430x932 | 1x full-page | 9e87498e198855ca00030b8aaabcbd148bbcf3c86876b28ebf5b45ac84b55e16 |
| space-inventory-430x932.png | space/inventory | 430x932 | 1x full-page | c2e9b2b07edc5d081c562c66683f832522076796c2d0aa0a243f2c8b756ce6f3 |
| space-inventory-answer-430x932.png | space/inventory-answer | 430x932 | 1x full-page | b9f8dbacace2842fe03b6334f5822ef2fa165f8ec4f39bb669245da6aae39df0 |
| space-record-430x932.png | space/record | 430x932 | 1x full-page | c94aabf863d2ea4b4be337de65746e5170f56bdd375c51105f6cfe98272be8c1 |
| space-today-430x932.png | space/today | 430x932 | 1x full-page | 9ed418284db575d56bc880e68fff08c624b5553ab3e33267a4a1a7f6519c6586 |
| space-loading-430x932.png | space/loading | 430x932 | 1x full-page | 1eea54f418a00678bb9c27b81ebca75d9409016665566cadcc2a2e2ca06f768f |
| space-error-430x932.png | space/error | 430x932 | 1x full-page | b45e3a58232588f8384a61e1eaba84a6de4bca5f2d5b7013d1da0763725d0957 |
| space-missing-430x932.png | space/missing | 430x932 | 1x full-page | 8cdd5317300f5653f86ca358cabc9335e6ad0d100bf00a054fd81f3731f8e453 |
| space-readonly-long-430x932.png | space/readonly-long | 430x932 | 1x full-page | d80aafac6b18aa2464c33a7fcd6103bac9b6136c3d0b9fda27f70069875f215e |
| midnight-inventory-430x932.png | midnight/inventory | 430x932 | 1x full-page | 5aadf9cf8cbe5c005f3019e7b13495ea4b1c9299b2f7465b69f3620c1b7165c4 |
| midnight-inventory-answer-430x932.png | midnight/inventory-answer | 430x932 | 1x full-page | f3abccc7d1f3222a8cb09adb08d17dcded507e39fd8215f5797e5f026938f764 |
| midnight-record-430x932.png | midnight/record | 430x932 | 1x full-page | 9fb55ac32a043481e96634573556e28476f7a98781eae7aae63173349954e34e |
| midnight-today-430x932.png | midnight/today | 430x932 | 1x full-page | 1c18ce5422c476ea9e0c5a2fa91f31815d2cbd1dd8da373d8ceaba44c7462daf |
| midnight-loading-430x932.png | midnight/loading | 430x932 | 1x full-page | f950fa48a833da6dc496b3704fc6b2828a4819e0194b08e975385317a1507d89 |
| midnight-error-430x932.png | midnight/error | 430x932 | 1x full-page | 602c60f826df0331d210a39b5657e35e0b0f73be963f6384cfc949cec43fdc05 |
| midnight-missing-430x932.png | midnight/missing | 430x932 | 1x full-page | f13738cebcae0b5a80ac9a0981b1f266eba20a6456da5886c4a882bfb19b9e0c |
| midnight-readonly-long-430x932.png | midnight/readonly-long | 430x932 | 1x full-page | 8abba81794d301a87ec1c887f72364e6a4e02bd22a3a8e63d3b075537ceb380b |
| ocean-inventory-430x932.png | ocean/inventory | 430x932 | 1x full-page | a1c8ea1ab856a441980e58728107728c0ba588b714be003ca248d3b5ea5448a0 |
| ocean-inventory-answer-430x932.png | ocean/inventory-answer | 430x932 | 1x full-page | f19d8c9e307cfee50f3dabb57d32b121132076a44d2cd2ae5e2a121e3aebe431 |
| ocean-record-430x932.png | ocean/record | 430x932 | 1x full-page | 5f45b96ba1b9dc6b42b5dc12c0a8f0d567db4e7caf1e35768d5d06dfbf6076fe |
| ocean-today-430x932.png | ocean/today | 430x932 | 1x full-page | 56ddddd579d96a8f3d8962e9119dd472159b8e7d35963b9b5dd0ece2c7a77764 |
| ocean-loading-430x932.png | ocean/loading | 430x932 | 1x full-page | 8834e3bbbb8e11be8e60e85ae38c6875fe310e05f7d10a62c58e5cb6e157d1f8 |
| ocean-error-430x932.png | ocean/error | 430x932 | 1x full-page | 12d33ae8b185097a841c12d82648f0d7ffba3ef85a2c9a60f91a8162d1beda9b |
| ocean-missing-430x932.png | ocean/missing | 430x932 | 1x full-page | 9617003512eff2dbe19e82d7a569c26312203ba1c0186c5f072cf79c935b9036 |
| ocean-readonly-long-430x932.png | ocean/readonly-long | 430x932 | 1x full-page | bcaf0fb23ecad27aacea9a8f514ee9546e18c1eafdb6a1460602b7aca6287579 |
| tech-inventory-430x932.png | tech/inventory | 430x932 | 1x full-page | 8a2b374c66dcc6e8e921980f0f0d8c829f7965e3fee06cfe8e306e0b8a52d5c6 |
| tech-inventory-answer-430x932.png | tech/inventory-answer | 430x932 | 1x full-page | 19d950c819bcb210f7cafd08fbfcd1f5185f4a51dd2c85373182050e43a36daa |
| tech-record-430x932.png | tech/record | 430x932 | 1x full-page | 3c6897fe066ba3b3f348e2a9a6638917de9b9d4e16a1eda6887edd7e786e87f5 |
| tech-today-430x932.png | tech/today | 430x932 | 1x full-page | f2bc88ec68c6c548a75f3e62bbdbcc8b372be2c099cae05ce2e776c4f4969717 |
| tech-loading-430x932.png | tech/loading | 430x932 | 1x full-page | 08cabb8bd12a5c270f1108fb576ebddd0b56bf0a5566542870fa97bc290ee03c |
| tech-error-430x932.png | tech/error | 430x932 | 1x full-page | f87a6c4db671cf2618a1363a77ac6ca7b29c1e35cc052b7119d752ac299c32ac |
| tech-missing-430x932.png | tech/missing | 430x932 | 1x full-page | e2d713f67d307109a37952af16370834de833b231601285737d991ff9bf0c890 |
| tech-readonly-long-430x932.png | tech/readonly-long | 430x932 | 1x full-page | 7883a7b5682b413401a4a25bb1b62072c05eae2a12f90d2b1d2e88e76d80053c |
