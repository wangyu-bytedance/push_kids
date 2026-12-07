# DREV-20261114-TEXTBOOK-KNOWLEDGE-01 — 候选设计审批清单

- Status: APPROVED
- UI ID: UI-001
- Design Revision: DREV-20261114-TEXTBOOK-KNOWLEDGE-01
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md / SPEC-20261114-TEXTBOOK-KNOWLEDGE-01
- Frontend spec path: docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/FRONTEND-SPEC.md
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/index.html=cfd7e7d6c23dff9b19898eca29815003aa7353b4de28fe3724c0e362374b434d
- Approved by: 产品负责人（用户）
- Approved at: 2026-11-14
- Approval evidence: 本会话紧接教材校准 Spec 与原型的用户回复「按照spec 完成代码编写」。

Chromium 已导出六主题、两档视口及十种交互状态的 120 张候选设计。横向边界、44×44px 触区、核心正文和表单最小 14px 通过，启用文案最低抽样对比度 4.93∶1。六主题离线演示通过键盘展开、编辑、主题切换保留、移除和撤销、来源复制与模拟失败重试检查。

小程序原生节点、真机、读屏和实际确认请求的验证为 `NOT_RUN`。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
|---|---|---|---|---|
| garden-collapsed-390x844.png | garden / collapsed | 390x844 | 1x | bd07a87d673f40fe87367cc7c00699d6ab5431d6fb2afece55c3806ff675b65f |
| garden-collapsed-430x932.png | garden / collapsed | 430x932 | 1x | 63bb27af0bc0e805a0c7c120954e1f5aac6f7f16a39f4c685d6c0ba842feac4a |
| garden-editing-390x844.png | garden / editing | 390x844 | 1x | 375865aeee6cdc6880e1dc2d89ff2f28fda7072f32e7e5f03e633ca8a6296a25 |
| garden-editing-430x932.png | garden / editing | 430x932 | 1x | dcb944cfba3ddd1924daebd348610bfd32cc475af2552d23ad397e6ea6c069d8 |
| garden-general-reference-390x844.png | garden / general-reference | 390x844 | 1x | 681342c1b94c6207d5154b73f252f7c0a5476fb7c4cf8749d9a08b971d561952 |
| garden-general-reference-430x932.png | garden / general-reference | 430x932 | 1x | 199402d114ce1aad4acb2e352fb8f538916a1b8dbf269765bbcb43ed3ef5494c |
| garden-grade-reference-390x844.png | garden / grade-reference | 390x844 | 1x | c849f0ef21f4ddb0fc641e459fa2b970e7b4dae9bfc4dfa5fc7d4c770b9ec2ac |
| garden-grade-reference-430x932.png | garden / grade-reference | 430x932 | 1x | 014ab98352b830301933cfc1919c68eb2c72584ff7f91014cb7b105a4a6a12c6 |
| garden-history-390x844.png | garden / history | 390x844 | 1x | ec59d74be1304fd3b6951a1ae81cea7506f9091f38370802e022c29a35c5e465 |
| garden-history-430x932.png | garden / history | 430x932 | 1x | e47ede3262c80598ca769d72bd91a875bb220b105b8033b205336720bfe9d4ea |
| garden-removed-390x844.png | garden / removed | 390x844 | 1x | 6c770021fc9e4fca41869859234b6ae1aef0b7524b40e6b1603aa821ac51d027 |
| garden-removed-430x932.png | garden / removed | 430x932 | 1x | e32d97eba1e49220526e23e4f1da2149fd97453c776f49dd305b0d425a97876a |
| garden-retry-390x844.png | garden / retry | 390x844 | 1x | 7b6e428d3450518f24d99fd05dea69027ad802f17de1e588d4fbba54f99cd521 |
| garden-retry-430x932.png | garden / retry | 430x932 | 1x | 683ae0469511e621fe5efb45d3a8cd1988a497dbd23f486ba94e28eaba29da82 |
| garden-saving-390x844.png | garden / saving | 390x844 | 1x | 104ce3705b50a7628b6424fdb518aec7fd80c5caf613f63bf11ad3ce557d0977 |
| garden-saving-430x932.png | garden / saving | 430x932 | 1x | 10ae371d89da87a4e8aa2d6b5db3f290582574d7b0e397bb82477d9029796c0f |
| garden-textbook-390x844.png | garden / textbook | 390x844 | 1x | 84f6c29429e16ac78b33a644cbc6938fc7c6ae52195dcfe7bd9c9225ffa014e9 |
| garden-textbook-430x932.png | garden / textbook | 430x932 | 1x | 60bc5fc47af5e3c325863d8c57e6585be64ac6ce1ce170f5c0d04f9edb711687 |
| garden-unverified-390x844.png | garden / unverified | 390x844 | 1x | c2636b24037fc4ea8d4c5101307347dc92daeb9c96dadaf5cc79bcc51f781fff |
| garden-unverified-430x932.png | garden / unverified | 430x932 | 1x | e42abbce05961b660f1d483af5c613471ac03da8cdb86fe10a52b1d50560a851 |
| midnight-collapsed-390x844.png | midnight / collapsed | 390x844 | 1x | 42707984ffd70030ac4a0afcbe918e6b81cb26d779ac82bb649797fa811700cb |
| midnight-collapsed-430x932.png | midnight / collapsed | 430x932 | 1x | fc05403fdf6f1646b35a1e519b01969b8b53e0ee3b29c7197e10a2f02290fbf7 |
| midnight-editing-390x844.png | midnight / editing | 390x844 | 1x | c4fd90a297a9443f9d4f8d1ae41804b4f3e08c59d2e7cff39f3bfaa0891b76b3 |
| midnight-editing-430x932.png | midnight / editing | 430x932 | 1x | 09ac8df21b3ab02af0d4a1b4a3d8d8294162acd1fa3f1ead80fd2511cf51e9ec |
| midnight-general-reference-390x844.png | midnight / general-reference | 390x844 | 1x | acd5d51238126f624f6af8b2803692fc74b49092f426656aec94e8631baa6d12 |
| midnight-general-reference-430x932.png | midnight / general-reference | 430x932 | 1x | bc0b41d8cf4d13d4825c9a0ebd10e1f3d128b469efeae8643c389c2fb20985ce |
| midnight-grade-reference-390x844.png | midnight / grade-reference | 390x844 | 1x | 3c8bd29fde0afe9f1342fb067d430299008c6873cae4863bf522f356fae4df60 |
| midnight-grade-reference-430x932.png | midnight / grade-reference | 430x932 | 1x | 65b56b6c439c4f38f85efe92735f6be9d9c15bca482f6c075ad405c564d0d62b |
| midnight-history-390x844.png | midnight / history | 390x844 | 1x | 6b6558fda395f0045f60e2311b81435626f06620a3b154d3d43518fa588f3e6d |
| midnight-history-430x932.png | midnight / history | 430x932 | 1x | 0348e9b5943f50673572bcf80d83185b781a8775f22a7965b3cc5c378652def2 |
| midnight-removed-390x844.png | midnight / removed | 390x844 | 1x | 2e6d40d18af09ef3e49eeec1a48f28074bd0cd1814a6a9ca3883e0dbd729a2ec |
| midnight-removed-430x932.png | midnight / removed | 430x932 | 1x | bda948854b11812602247cd2b1488562a17542c002fba69e7a9370a79c5d7c72 |
| midnight-retry-390x844.png | midnight / retry | 390x844 | 1x | a99ce704eafcfef5b8b84da5f647fc4d459939a57689a6faf10a131296c1ce2b |
| midnight-retry-430x932.png | midnight / retry | 430x932 | 1x | 9fcf5c983ff44272dc59da15932381ac0dc6b8f03a7ee9f67220660ddfa6a9a0 |
| midnight-saving-390x844.png | midnight / saving | 390x844 | 1x | 3e82d64d666153737beb170e4bc752b236b892d04b8d7ea76b78c3628dc6ecce |
| midnight-saving-430x932.png | midnight / saving | 430x932 | 1x | b8954d6d8d5851a962cc6537ffc70da8abc1d7c92799bb05129266127a04bae7 |
| midnight-textbook-390x844.png | midnight / textbook | 390x844 | 1x | 9713aae61503770e9c2196f7b3aeab7f366a57b2d05f1aafa22e2ce8ada7eae2 |
| midnight-textbook-430x932.png | midnight / textbook | 430x932 | 1x | 37858da26911faf74515a7cf809ae47eaf24f82799146d86d2d2434c7fa71bea |
| midnight-unverified-390x844.png | midnight / unverified | 390x844 | 1x | de57017e40807dcfb315b01203e71eeec5c108a3ba3462c602297d9afa469d7a |
| midnight-unverified-430x932.png | midnight / unverified | 430x932 | 1x | dd5ccac3cc30b3b21981bd523ec355ef8ab13eb7cfd7d23ec5e20165c4a0eeab |
| ocean-collapsed-390x844.png | ocean / collapsed | 390x844 | 1x | 693f137fc87b603afe725b4b14adf5bcb4819b7daa7ad23a138ce301afd2998e |
| ocean-collapsed-430x932.png | ocean / collapsed | 430x932 | 1x | 8107790a4bfb9361d4c23e89647eca8222e0e9bc4b1627ef38237f3c8fce9cf3 |
| ocean-editing-390x844.png | ocean / editing | 390x844 | 1x | 7a7c152131beb75b878c584702e60b5b81e97ae4ce684e4482fa3268a49444ce |
| ocean-editing-430x932.png | ocean / editing | 430x932 | 1x | d9d8b1c7611dcfa02c8261cb3b3d5eaf8e4b744073c92e590885e8cd38dcd3c4 |
| ocean-general-reference-390x844.png | ocean / general-reference | 390x844 | 1x | ab1b567612d8d587d685590fcb7589291ed6b03e70cdbe474f60f3b9b5f0e369 |
| ocean-general-reference-430x932.png | ocean / general-reference | 430x932 | 1x | 72fed9c4fbdd8ccf2140da080816f68c0bc7e9cbefd84faf83a8f287ac47c84b |
| ocean-grade-reference-390x844.png | ocean / grade-reference | 390x844 | 1x | d3a18865e1d4df5fa45ea0d4f2f0e6c4634863c54161f24cff2ee4fdae89702c |
| ocean-grade-reference-430x932.png | ocean / grade-reference | 430x932 | 1x | 9ced7f9ef8e897b53ce0b156c3a61f35bb05cd2953df57b25e62a2859648cb9f |
| ocean-history-390x844.png | ocean / history | 390x844 | 1x | 6dad49f8ffdf3bc533414768879e278543cc976c5afa60d32f8fab6cac2746d4 |
| ocean-history-430x932.png | ocean / history | 430x932 | 1x | e061b5301fe0a38ffbeaeca14b6b49ddf45cf30fcbb9a3d233a2c3179ef6ae72 |
| ocean-removed-390x844.png | ocean / removed | 390x844 | 1x | 35696f20049862bc9ea31f06319ca2273fd16db47e6ab4a992b774f3ddedc7cb |
| ocean-removed-430x932.png | ocean / removed | 430x932 | 1x | 3a415033bdf0c8baa1ef1b72eb75c14ee3319d16a0287c0a63322918ef2db190 |
| ocean-retry-390x844.png | ocean / retry | 390x844 | 1x | ed8f854625fd0113d78ced5765b33101cbf9c2aed0b9c9373828c98b7af4a122 |
| ocean-retry-430x932.png | ocean / retry | 430x932 | 1x | 85dfd0be32314a7d544973e43afdca5d20ff40bc5797fa564587080cfb980f96 |
| ocean-saving-390x844.png | ocean / saving | 390x844 | 1x | 04a70e488a1ec9ce3161f807d77a3878e0c0d8071c2efd2363d94c11ea7946df |
| ocean-saving-430x932.png | ocean / saving | 430x932 | 1x | 9dadbf4cf3d9617df0f43ec34fff60e8d76ee51834a4ac692dc17e916363feee |
| ocean-textbook-390x844.png | ocean / textbook | 390x844 | 1x | 14b4e4071be6c2eb94b2b2d41a459cd4eef39923a550520e4e7221ca2027173a |
| ocean-textbook-430x932.png | ocean / textbook | 430x932 | 1x | fe43366901912a1d229a2986430683c5132c5a62b7faec1c4e1a13b7ca31bef8 |
| ocean-unverified-390x844.png | ocean / unverified | 390x844 | 1x | 85d5d8cb9203c285d640c348d92de6d5292603bb6f8baf04c5f0261c00078e3c |
| ocean-unverified-430x932.png | ocean / unverified | 430x932 | 1x | dfe2330d7ec3566d6b11ac80215d7b3fab246e2d5104bd3b19a07503697e4d8c |
| original-collapsed-390x844.png | original / collapsed | 390x844 | 1x | 18415a11c3c624151d27a2e90019118907d76a8a0bd713fe06f163923f2d3c6b |
| original-collapsed-430x932.png | original / collapsed | 430x932 | 1x | b02d8142516b5317e8339c0c8ed801dcdcd34835a67390e34deb81f99cb65d24 |
| original-editing-390x844.png | original / editing | 390x844 | 1x | caf9ca90af58b2499aea1c069d8dc45ed170c20fc41ba3528308a6e3455c6188 |
| original-editing-430x932.png | original / editing | 430x932 | 1x | 910063eb6472302dbf4ca8b06e014801c3b72d9a767945b5e5380798a1833180 |
| original-general-reference-390x844.png | original / general-reference | 390x844 | 1x | 1023d11495f616945514a18ed38d8f2ac5b09f70fcf2f2d4232110689333bf37 |
| original-general-reference-430x932.png | original / general-reference | 430x932 | 1x | 629dafd01010ece9dc34ecfaf405c73f2121cea37f7db419c2ab30dc148d79b6 |
| original-grade-reference-390x844.png | original / grade-reference | 390x844 | 1x | 19b66152d6418e8b9b34b2025b8cd5668afad798e7ebda2f43ec7cbe0390ba47 |
| original-grade-reference-430x932.png | original / grade-reference | 430x932 | 1x | 03e5572f1cadf3886adcbce913a9ea2ae7ced00c0e25ee29cea8d6302975a4b2 |
| original-history-390x844.png | original / history | 390x844 | 1x | 895c293dac8a674290db3d4c6ee88013be2bd66619cfcf5f74df165dd90559ae |
| original-history-430x932.png | original / history | 430x932 | 1x | 8e9c890d4aec003985eb420ab799206226094523028db2bd5d16d29fe8c1fbfe |
| original-removed-390x844.png | original / removed | 390x844 | 1x | d2168ec653c7b5bf45f160a178e70fdafe1708ac2e45f3fa4b9438588a47d779 |
| original-removed-430x932.png | original / removed | 430x932 | 1x | 35455ea14b41e051ea1cbad8264cb93a1323d9a1e13962ee82f2b8a2d7d50e01 |
| original-retry-390x844.png | original / retry | 390x844 | 1x | 5e807a3323d35e69cc8a5767638494633f81996aa40899cd8bb9b970526927c9 |
| original-retry-430x932.png | original / retry | 430x932 | 1x | 9134be8ba742fc62935374d5bc6129960ae5c659abe557d85bdc6d1a71a841cf |
| original-saving-390x844.png | original / saving | 390x844 | 1x | 7a454940b50871d7bf2ac49067f3a12ad6ed8c0661f72a9202affaa09f6dcc8a |
| original-saving-430x932.png | original / saving | 430x932 | 1x | 883b0453c4beb1070b44d5031c8dc12f6dd7809793dc6363e465c09bde3090c4 |
| original-textbook-390x844.png | original / textbook | 390x844 | 1x | 16fcb46468b0ccd82a6aa58c3812e2d82e40d8f25687ec389a7c198f9c5b0eb3 |
| original-textbook-430x932.png | original / textbook | 430x932 | 1x | 0024987aba3f3364a365afa8c5a1c9a5eea9d7fc8f10609b9978c3bf06c45fd7 |
| original-unverified-390x844.png | original / unverified | 390x844 | 1x | b890de504909b10b9d45cfb63682a170355d91fd2100dd0f63679604d65b6166 |
| original-unverified-430x932.png | original / unverified | 430x932 | 1x | 81bfae66bb90a9e497dff0617b6d5aec06bd6de18435cd0c2a8ffd06a273646a |
| space-collapsed-390x844.png | space / collapsed | 390x844 | 1x | e309a437debcac36f29d6019086f822c8e018e55d42ef2285d6e691ac1fd382f |
| space-collapsed-430x932.png | space / collapsed | 430x932 | 1x | b6c9aa7f435b45e233e86ac527663580db45541326ebb9b7b22f121f8661f9e8 |
| space-editing-390x844.png | space / editing | 390x844 | 1x | 46301cbadc1388ba77151ff9f4508489877de5c4aaf9e7f347b206c801688fbb |
| space-editing-430x932.png | space / editing | 430x932 | 1x | e72cf47a4a298dfa4fbb6aa09789660f0ceca262b84cbc936b316469c18b1493 |
| space-general-reference-390x844.png | space / general-reference | 390x844 | 1x | 306c21280e92c5fec84d7d01d4be7539f2fba88598cf3599454cc7acc631b196 |
| space-general-reference-430x932.png | space / general-reference | 430x932 | 1x | 4c18b77bee4dfeee02fe3989d4574219b5c37ba69c1cf25e9db85669016f9136 |
| space-grade-reference-390x844.png | space / grade-reference | 390x844 | 1x | c08f70d4006ce7540f8aeaee667da1b8e6b48c71f909e924e918fba8ac64131a |
| space-grade-reference-430x932.png | space / grade-reference | 430x932 | 1x | 7a709c5d5d670ae9b4a56cdc6262ea6dad5e2f725f3e8184010aa275c500d608 |
| space-history-390x844.png | space / history | 390x844 | 1x | f46e924f6201bf27ef04e6f723352fb36063403c604c1284ca44b754c7784217 |
| space-history-430x932.png | space / history | 430x932 | 1x | 4baf9d7a189865b1f18fe9e474e8de6ae094f87470ac6c425294575a3e611f2a |
| space-removed-390x844.png | space / removed | 390x844 | 1x | 274d93d8827255a49fa373e121f92c8a5d6c8a5ff06d5726eb9e347cd6aac1f9 |
| space-removed-430x932.png | space / removed | 430x932 | 1x | e8a6a32766a101b49d5ad5f8721a7c1cb7ecf8278632898ffc025fa32b096a3e |
| space-retry-390x844.png | space / retry | 390x844 | 1x | 84e8cd08ed67fc0dcd1e8b5145beaa4acc2740ca73d293d4e4801b9d43c30832 |
| space-retry-430x932.png | space / retry | 430x932 | 1x | d48b98a913d9065deec439eeda5002766e099898534a7c311c4e14ec644f5543 |
| space-saving-390x844.png | space / saving | 390x844 | 1x | 7f8b591e40dcbb497c7890d67be81db31ac6527d033bdeef12f36d9b1b5ecbf8 |
| space-saving-430x932.png | space / saving | 430x932 | 1x | db234b8680c982b802af0d3d13cedc7588f809cf398e78b157dd845f52aa6422 |
| space-textbook-390x844.png | space / textbook | 390x844 | 1x | b4dc0405d1f9681b9520bfd5de24a7fbcf702b72e99a0ec145e7726eb9c6b15c |
| space-textbook-430x932.png | space / textbook | 430x932 | 1x | 1b3aa2e2b668b8e875db1b99e24fe498040b75283bcc72af33ad19f788461918 |
| space-unverified-390x844.png | space / unverified | 390x844 | 1x | b5140b4cb9581cd5e0cbf8d101790a65e706d0c8a7af8219701f199cff9db7a9 |
| space-unverified-430x932.png | space / unverified | 430x932 | 1x | a0b9ae264e316483eb1e3168fbd844f56a84d0fe56d33aeaa082b7dc46973ca5 |
| tech-collapsed-390x844.png | tech / collapsed | 390x844 | 1x | 301f721774a4556e3286fed24f8c6614867d87d1ad05606e91040248da0fa6d8 |
| tech-collapsed-430x932.png | tech / collapsed | 430x932 | 1x | ae55669e8764c7ee1b02e7dcbda9d0c268e1ca963d290098878ed5049136ae9f |
| tech-editing-390x844.png | tech / editing | 390x844 | 1x | 8a986a8729b48b254b772ac549c026b3da3bccac00ce88cefad9d312963f75bc |
| tech-editing-430x932.png | tech / editing | 430x932 | 1x | a3f18ba82494141ea23d2f045a11733c43905c1286001fe0bed4454c99cd6361 |
| tech-general-reference-390x844.png | tech / general-reference | 390x844 | 1x | 8f54e3de4a7cda6347b7410f91dbc3cb514efdb843655de6cbb04677784bff12 |
| tech-general-reference-430x932.png | tech / general-reference | 430x932 | 1x | 86274ae16b4a3214cddb5536e92067368f1e48a7b3b8e6591b1f9ca9ab2c7455 |
| tech-grade-reference-390x844.png | tech / grade-reference | 390x844 | 1x | 99bb440775c73285608440615633bf590ad6dad0bebfeae03770335215959815 |
| tech-grade-reference-430x932.png | tech / grade-reference | 430x932 | 1x | bdea8c61a7da741709f338a0ad04a53d8742f120f9baecd663ecbe8ca14f3c1e |
| tech-history-390x844.png | tech / history | 390x844 | 1x | bc23173f784504e8342b0544ead4cb141e0be8b0ceb2d5f4981c81efb88205cb |
| tech-history-430x932.png | tech / history | 430x932 | 1x | ab372d2aff245296d8574eea885d050fc7661ee0bb336623723a1babe8e21d9c |
| tech-removed-390x844.png | tech / removed | 390x844 | 1x | 87cfd2ea4c55d8a0f43c4da04397d5b735165a241afc4f894992b8298c1ad7d8 |
| tech-removed-430x932.png | tech / removed | 430x932 | 1x | a25d63a31603293da89213efe038d11a6e75c2278c12b6dd907102d4dbbeaefe |
| tech-retry-390x844.png | tech / retry | 390x844 | 1x | 33b52d27bf014789e42a147132a5b695b56dbad05db42a463e65d5b44a1d76cc |
| tech-retry-430x932.png | tech / retry | 430x932 | 1x | 03c4c48cf04f142ade396d94865cecc87aba0787483b59f6d1a5d1682c9926a2 |
| tech-saving-390x844.png | tech / saving | 390x844 | 1x | f9560b506f0de8683445a285195d4deb03012dac703bdafe433b49bcb186fd9e |
| tech-saving-430x932.png | tech / saving | 430x932 | 1x | 01a27d2b7990a3862fedc17d5bcdbe230bc0bc62b4d088ea45d089f36478d769 |
| tech-textbook-390x844.png | tech / textbook | 390x844 | 1x | db45ad900aa983116795b5953f80de73c2216b4b24e979e03f6c8563144bd361 |
| tech-textbook-430x932.png | tech / textbook | 430x932 | 1x | dbd42a61d61c49c8e5cb8b20f66ee9b4244ab264a72869312d5518a547f9c6ab |
| tech-unverified-390x844.png | tech / unverified | 390x844 | 1x | 51ef4446a7242f3ecc11628bdbc4576172d162173e95757cd3e0c63c11b9cf54 |
| tech-unverified-430x932.png | tech / unverified | 430x932 | 1x | eab97acc4304f9728aabaad289803ecfdbb361614b16a1abdca90c1e078027b0 |
