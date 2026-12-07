# DREV-20261130-LEARNING-PHOTO-CROP-01 — 候选设计审批清单

- Status: APPROVED
- UI ID: UI-001
- Design Revision: DREV-20261130-LEARNING-PHOTO-CROP-01
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/FEAT-016-LEARNING-PHOTO-CROP.md / LEARNING-PHOTO-CROP-SPEC-01
- Frontend spec path: docs/design/frontend/prototypes/DREV-20261130-LEARNING-PHOTO-CROP-01/FRONTEND-SPEC.md
- Editable design source path(s): docs/design/frontend/prototypes/DREV-20261130-LEARNING-PHOTO-CROP-01/index.html
- Editable source SHA-256: docs/design/frontend/prototypes/DREV-20261130-LEARNING-PHOTO-CROP-01/index.html=6d9bdc0525a5ea15ff883ad9bda12e075676128a521025b5cca78104d99d39ee
- Approved by: 产品负责人
- Approved at: 2026-11-30
- Approval evidence: 用户回复「好的按照这个方案落地」，对应 FEAT-016 Spec01 和本设计修订。

Chromium 1x 导出 120 张，检查控件 44px 下限、间距、等宽和视口范围。
两视口均走查拖拽、逐张状态、键盘调整、取消、复位与失败恢复。微信原生、真机和交付待实施。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
| original-add-390x844.png | original / add | 390x844 | 1x | 3bd261a45c161e44691775e917fc7e7edb3545c832e9c83ca71600aed9f5718c |
| original-resume-390x844.png | original / resume | 390x844 | 1x | c04663169c9f31b93c0237e7fd29533a4d60a613670d85e1961767f53aae2076 |
| original-single-390x844.png | original / single | 390x844 | 1x | 625405eabe524e72dbabf9c295cb9c0378220685003df93d1b8efa862bfa0dcd |
| original-cropped-390x844.png | original / cropped | 390x844 | 1x | 4d5c61c499a5001ae6d92ec7bc9fd981040e66833d463f70aa58e90e8d28315d |
| original-crop-390x844.png | original / crop | 390x844 | 1x | 38628d358728578b5f01f6fcd23ccf1af8c8da0c51449d04aa0a0954914c5698 |
| original-adjust-390x844.png | original / adjust | 390x844 | 1x | ee105e1a26bf80f29b64e0cfa77b3af789ea9e37944ed7600e09d4c072e42ec0 |
| original-loading-390x844.png | original / loading | 390x844 | 1x | 082285c55c86b439125d91bada6658b824e13022acdad5dacba715ac9ed3cbb6 |
| original-exporting-390x844.png | original / exporting | 390x844 | 1x | ebd6fa49a09c45cdee029c47a3b91f7ab5ea782f7949ed4a5f9b8a19b8c3feef |
| original-failure-390x844.png | original / failure | 390x844 | 1x | 396281280d36de9db19fb273195352d77efd73d10c8f5dbc66247b3f9b11965e |
| original-unavailable-390x844.png | original / unavailable | 390x844 | 1x | c7c8edf43cfc81bd9621e433c2301cf90f4c98c2268cc75c63f808a56024848d |
| garden-add-390x844.png | garden / add | 390x844 | 1x | a5eef5bc9d27a1378ca164d51abbbb37fdba8560266bcbbef26502c39301d383 |
| garden-resume-390x844.png | garden / resume | 390x844 | 1x | 73b57f9132cce91bdd92ed995d9044c78cbbf9fc0f9e6a5e917d3681fa571261 |
| garden-single-390x844.png | garden / single | 390x844 | 1x | e6557986f6b72da9ce502b0a079ac2ceb6ceea5d0c12add36bee3dbc2fe75b9d |
| garden-cropped-390x844.png | garden / cropped | 390x844 | 1x | ec9cea537fef09b0db96cdce89f2d22b060d3c2fa5b43a7b4aeda29b803b0f8f |
| garden-crop-390x844.png | garden / crop | 390x844 | 1x | 0c66d8c6f9d8597c1034143a7d0d7aaad1248ccc492e26d0894e3d1b0047ecef |
| garden-adjust-390x844.png | garden / adjust | 390x844 | 1x | 389f93dc0305c3a55e49dcb6098f980232c4b4878a48b89959eacdd3c9807971 |
| garden-loading-390x844.png | garden / loading | 390x844 | 1x | d072bff0db1ad6e2fb708fdc0c6f0ad7864a10ee36e3375819713b18e90036c2 |
| garden-exporting-390x844.png | garden / exporting | 390x844 | 1x | ea4deea0b7bb4c9b75e1db0a10116e2c279be2e587f958b7591e72c365ce4e5a |
| garden-failure-390x844.png | garden / failure | 390x844 | 1x | fa62a381bf2ff6dc4b5c62d8b5aab8623dae2578fd6cd4a3c8ad8ab4b42d15cf |
| garden-unavailable-390x844.png | garden / unavailable | 390x844 | 1x | 95019d38b347ebe2206ca3b912b1331256cf2e2a91d659d541598bbd6fc2b2fc |
| space-add-390x844.png | space / add | 390x844 | 1x | d644bf2a93603db18f35749b3e6dfc32ddd7fb2ebe7b76efc88a6dc9464db379 |
| space-resume-390x844.png | space / resume | 390x844 | 1x | c4a87a98724058e399378a724c87147a891f278b31a5c85609aa9b20fa637241 |
| space-single-390x844.png | space / single | 390x844 | 1x | 5b1de801c6d7717a4d54751a3b235702ec38b36d9a9e4484f243fd8fe5fca15f |
| space-cropped-390x844.png | space / cropped | 390x844 | 1x | 843e99f4cdc69838dd8ecd9e57ba9a1e6a3d05dedebe71d5e6d76a59c866be74 |
| space-crop-390x844.png | space / crop | 390x844 | 1x | bde3ec8ae8d8480f68603b27df36248839ce6a632f8bd8a87a7b84a7f747e0ec |
| space-adjust-390x844.png | space / adjust | 390x844 | 1x | 3aa092ff17432917eb1e0d6cdd3a31bb5285abc44209b509b47944ecf314ffd3 |
| space-loading-390x844.png | space / loading | 390x844 | 1x | 31e82eb10e1e2c1dd532b4cb250c3a87e1af603e2d520ba191d257f4359e61db |
| space-exporting-390x844.png | space / exporting | 390x844 | 1x | ea8b8673075aff3bf2e130da39f4f6e1d4a235961d41f66842cecf3e1829a434 |
| space-failure-390x844.png | space / failure | 390x844 | 1x | b00b0e40fd97156ba8518674e873de307fe13060d1674cfa33212c96052a931f |
| space-unavailable-390x844.png | space / unavailable | 390x844 | 1x | db6486c0b0076f8dbbd42e6bd3f0e093abbfc926422f9adc0b96bc6f935881a6 |
| midnight-add-390x844.png | midnight / add | 390x844 | 1x | fa1b5845aff9c0bbf12093723ec4a4f802f7e763d3af6b04dc9513d9a0c7310a |
| midnight-resume-390x844.png | midnight / resume | 390x844 | 1x | 8b51c145e7d89aa70f18f454223dffb7173c438111beba0323945c851c3950d3 |
| midnight-single-390x844.png | midnight / single | 390x844 | 1x | 251ab09a771694951de2f1a3d830cbe2ba2cbb7db4c8cdf952683c7de8b2e7f5 |
| midnight-cropped-390x844.png | midnight / cropped | 390x844 | 1x | d5ba064c3a758c9d62a80d97e01583599d74cee27052a26b31875b9b6770117e |
| midnight-crop-390x844.png | midnight / crop | 390x844 | 1x | c8e3dbe6d586645962e9b1147deae3859457a094ed415b24f43c8b8200c69fc0 |
| midnight-adjust-390x844.png | midnight / adjust | 390x844 | 1x | e4583309ee97fb5e2119e6dda63a03561241aa8e6e93fb760dff4678416824bb |
| midnight-loading-390x844.png | midnight / loading | 390x844 | 1x | 0079912185fe43b8c1ef5727092e641bd4d98ee7bc591f20c0861eccf0feb3e8 |
| midnight-exporting-390x844.png | midnight / exporting | 390x844 | 1x | 8a2bae394be484638b507898ba1298474f5881c085d9a5ffad75251771fa4492 |
| midnight-failure-390x844.png | midnight / failure | 390x844 | 1x | 9d36894230ddcee37199bc008912e08c1bcc94d8e24eaa1d26d63c0efbb5eff1 |
| midnight-unavailable-390x844.png | midnight / unavailable | 390x844 | 1x | 89aeabfa6571ee39e12e12d5e82197e13f94c7b4227eb6a28a4e3c68a4783629 |
| ocean-add-390x844.png | ocean / add | 390x844 | 1x | 1f13c2bca4dd5ccb8ba69dc90ee96170649ca09a747c2194eb7cfac1d9fa8cf1 |
| ocean-resume-390x844.png | ocean / resume | 390x844 | 1x | 87e6dd41ce53379cc55407bfcefdf0f6f15eee4416db94a6b198cd3fa42e3723 |
| ocean-single-390x844.png | ocean / single | 390x844 | 1x | 9e99209c90424bf081f88f8e1733dde6cac075e32ee67aa8567d42fcf5c14928 |
| ocean-cropped-390x844.png | ocean / cropped | 390x844 | 1x | 752316c3ed2958f91e56bcd55dc310603492fee76aeb0633e5815b9bebe6d133 |
| ocean-crop-390x844.png | ocean / crop | 390x844 | 1x | 75aa7930fb1ec633742effb64e375b9f1db348e4acdcb6bbac86c1043f2e316c |
| ocean-adjust-390x844.png | ocean / adjust | 390x844 | 1x | 7ab6db782d0d5563a4cbfaf1be7ccab96dac6d580dccb778dc03642157aa1e23 |
| ocean-loading-390x844.png | ocean / loading | 390x844 | 1x | 8015b9044295fe731d58cf9f3ae9d0ed15506ee09c1e4887a85d130d74abe0b4 |
| ocean-exporting-390x844.png | ocean / exporting | 390x844 | 1x | c1fb5bbacbfa74ad9196a2c04f9b150d86523a319dbac2ebf8b939eff49b58d5 |
| ocean-failure-390x844.png | ocean / failure | 390x844 | 1x | 16d0d203b9d43f2b00aac5c1acde82d809753312eeb48e03c46d9a9c36ae78ee |
| ocean-unavailable-390x844.png | ocean / unavailable | 390x844 | 1x | a551250deeb5403df65cd461dc8a8ef288f362498b053b78f215edf830cbde25 |
| tech-add-390x844.png | tech / add | 390x844 | 1x | 617d8f0aac1beb2ce50d3170ea7b50e854a540f3589c36d61646122b1656a14a |
| tech-resume-390x844.png | tech / resume | 390x844 | 1x | 1249f45bf301ccbd4b886c160e7bccb00360e203ed0a26f796d86b8d81dccb2c |
| tech-single-390x844.png | tech / single | 390x844 | 1x | e248d1481eb8cca3fa945edfbcc23fff938bcec6f4d7ea1153b1a59622eb9cdb |
| tech-cropped-390x844.png | tech / cropped | 390x844 | 1x | 404b9ea7cbb02f9a6a3bff956834dd5961bea93318b2918b776c688529b2eaed |
| tech-crop-390x844.png | tech / crop | 390x844 | 1x | c5a4e233d59e412a793414f9456f5dd39984d23b6d37086414f9911063c21f76 |
| tech-adjust-390x844.png | tech / adjust | 390x844 | 1x | 14d96166265522db4d8238546ab0c8732d90df2ea785120464095ae7cee810af |
| tech-loading-390x844.png | tech / loading | 390x844 | 1x | 3ee5a118c13e6bba7a4aa5e79606732917ac7bd1e64c960407f291b6c9c6e67d |
| tech-exporting-390x844.png | tech / exporting | 390x844 | 1x | 71d407d2e32e67d9145d2f11136371a5470b4ad017f94b2d5cadcf83044648ce |
| tech-failure-390x844.png | tech / failure | 390x844 | 1x | 6df2c8dfe7255186a5e88e928fe22284d940d0a3f1aa14cb1e6ca36f2d232111 |
| tech-unavailable-390x844.png | tech / unavailable | 390x844 | 1x | 260b8aab90ce921ab2b9e9ee6f33e88c3dabc20bf1c6957e191de85754338c89 |
| original-add-430x932.png | original / add | 430x932 | 1x | bc62208dfd04b91906eeac4fc227dbf02ef0bb843aad78f178e2a686ee16569d |
| original-resume-430x932.png | original / resume | 430x932 | 1x | e8876967cd0d40cb3a506cfb41c95620515d5270cb8291eb092ee7fd4fdc2479 |
| original-single-430x932.png | original / single | 430x932 | 1x | 7f0b9753dd05679cf9245021aee01d961470322d51bc2c3891f50e2d7a093540 |
| original-cropped-430x932.png | original / cropped | 430x932 | 1x | 8aa0528e26832524645eb489507431827e13385a32181433a89cc5c3b202fb42 |
| original-crop-430x932.png | original / crop | 430x932 | 1x | ffb56f3d201980b35b54371709ea24794f947a9478f4656e61fe103fd94a0c78 |
| original-adjust-430x932.png | original / adjust | 430x932 | 1x | e1c0cc529837cc6cf807e585e2719c18d5d8f5a3861d0d051c786f4c19e878e5 |
| original-loading-430x932.png | original / loading | 430x932 | 1x | a4ca63d9e859c7a4f5109995a68baf9b5e15a44c0f41775e5608d7068f28625a |
| original-exporting-430x932.png | original / exporting | 430x932 | 1x | 052c31798e81d760206f7281282916d95b1b5e0407d3fe02650d90723a2f7053 |
| original-failure-430x932.png | original / failure | 430x932 | 1x | 26a8bf7e55c44e19a2e57e817166c17eb36bc300ab03967eafb6b4986fe2f7db |
| original-unavailable-430x932.png | original / unavailable | 430x932 | 1x | 58e73309d0ef68124a8071bc7beb556601ec5ef274bf31d86cada717cf028427 |
| garden-add-430x932.png | garden / add | 430x932 | 1x | cee827a6a728f8c537647df0f4326ca34789569940881f5716c95f244dab33aa |
| garden-resume-430x932.png | garden / resume | 430x932 | 1x | 4ac427ff84934a5e736ce36fdf4dcf665688d5ae222c565d5865842bab21f679 |
| garden-single-430x932.png | garden / single | 430x932 | 1x | 92708a976934b0931efd24de84edd9b803e5ff375f44473f6ba3c857e7da8e18 |
| garden-cropped-430x932.png | garden / cropped | 430x932 | 1x | 34f2b094fae06e50cca371c325a100582209c50c48e40bcbd396550f613a13d4 |
| garden-crop-430x932.png | garden / crop | 430x932 | 1x | 7fb9e61ec6c43864fe3ff5b0b68aa4f41bc28c1c8a353584b8a752287294fcd8 |
| garden-adjust-430x932.png | garden / adjust | 430x932 | 1x | 73cead853a2bc5c7e1f3f566b1191b19bbff8aca0db349892db2d8bb91caa7e1 |
| garden-loading-430x932.png | garden / loading | 430x932 | 1x | 636c4707b904af145fa9db2c560d9e715f745233ea5d5a64913223f4323f5999 |
| garden-exporting-430x932.png | garden / exporting | 430x932 | 1x | 339f7041b28ce4b179f98fa9affebf88ac2eee8029f136d57f9b653efdf9e248 |
| garden-failure-430x932.png | garden / failure | 430x932 | 1x | 7a3e0b265b7a067c0b838a3cfdfe0bd78ea08d4fc3286a504320de08dee3fbd2 |
| garden-unavailable-430x932.png | garden / unavailable | 430x932 | 1x | bd966091375b5a0d85272de3550ca2084dba5b5076311506e1c3cf07dd118417 |
| space-add-430x932.png | space / add | 430x932 | 1x | ddff1e8fa1ec1a24fb66d68cb335e113621ee66ac0c5e355dd93751034a042c6 |
| space-resume-430x932.png | space / resume | 430x932 | 1x | 8dcd1be6ceb7c13fdbaf49840fd6e9cb98c9cb4c0d639f9c03738287262fb73a |
| space-single-430x932.png | space / single | 430x932 | 1x | 3e5ec37209db7dcbec2537f5f29a5c1ecfdcda78c3137037eb7cd68652287df6 |
| space-cropped-430x932.png | space / cropped | 430x932 | 1x | bd7907ffd62a5cb2e9d6e4684dd5a2d4eb27614c334176aa3ea2242a1d8fe5ff |
| space-crop-430x932.png | space / crop | 430x932 | 1x | e183f0367981a562caa72971ba45fc7751e8faaa3e0fdc4a03b8a01e0d26eca7 |
| space-adjust-430x932.png | space / adjust | 430x932 | 1x | bb5faaafa256e06ce80588430c335d4bd676b4176f9a8f6db4a13f8b6aa892ff |
| space-loading-430x932.png | space / loading | 430x932 | 1x | 5dcb62d3ef043ff9a6132752a30cb718b490fa27dae26aad155520c6db735119 |
| space-exporting-430x932.png | space / exporting | 430x932 | 1x | 2edf4839c234a4dc714fd52f95960f16edc06983bcbce5c6133e5ca7f117aa60 |
| space-failure-430x932.png | space / failure | 430x932 | 1x | 288b3562b6a98d420ed06964dd22dfa34bfebc57c63094f437949bd5ff46f8f1 |
| space-unavailable-430x932.png | space / unavailable | 430x932 | 1x | 5cd08cff119104b363cf65ea98573d3352746ba0214622d4ef88b2907c21d3e3 |
| midnight-add-430x932.png | midnight / add | 430x932 | 1x | 8c902af5e210f4d497ef01d88b6c85a665494ece55f6da89202ebb2bc8ddcabd |
| midnight-resume-430x932.png | midnight / resume | 430x932 | 1x | 622d6cc358ea0c234c82cb8263daa13df8767cbd2c7e26ca0c05bdb86ec23d66 |
| midnight-single-430x932.png | midnight / single | 430x932 | 1x | b315a7c4d9b7b61ea9785390e43a767040549eb205aaa691493c16d1d5e24273 |
| midnight-cropped-430x932.png | midnight / cropped | 430x932 | 1x | 54fb6154d0a7970885748e74eaf82b1e946693558f204aa9e3430687c3936585 |
| midnight-crop-430x932.png | midnight / crop | 430x932 | 1x | 5cc4e252b3c7d9ec7a9009d2575a66bc1bc06b11536ffee05e0cfa87a62ddff5 |
| midnight-adjust-430x932.png | midnight / adjust | 430x932 | 1x | 172b83347b04e5b8c9afd873dd55930129f60c134d599d6401619b270b3928bf |
| midnight-loading-430x932.png | midnight / loading | 430x932 | 1x | d668ef8e6cabe6bb42fb7cfebc9315469c869e03bfa93abd00cad0f48a7ccae4 |
| midnight-exporting-430x932.png | midnight / exporting | 430x932 | 1x | 2f90985c59b2143605e1e187fa5ecc9ca92887e5846b9332b4ae5b6555293e89 |
| midnight-failure-430x932.png | midnight / failure | 430x932 | 1x | 7f42c312e5a799c71cbb4ed961b6a7d0b981ca9a5c97dfe3bfc461f449ad767d |
| midnight-unavailable-430x932.png | midnight / unavailable | 430x932 | 1x | 07c82a10e527341b6a2d54c7f9efcc3ce7ea852a9a180e4583d5422bc59b8e7f |
| ocean-add-430x932.png | ocean / add | 430x932 | 1x | 4e2b1d5fa0b5c64e45f75b8603b67b348b8146d440218b366e09f2c9b12e6945 |
| ocean-resume-430x932.png | ocean / resume | 430x932 | 1x | 4606e0e24b2ae3b63656ce7af8d2e5872e4e4338bff8b5af57e3efa2ddbd1ba4 |
| ocean-single-430x932.png | ocean / single | 430x932 | 1x | 4b1c7c0727decc5f7420662968be0dbd413311b8e88021c982e57d12e9143c8e |
| ocean-cropped-430x932.png | ocean / cropped | 430x932 | 1x | a33848e1d89513c16f8257d32ed423e9704b223cbc510a486cf8060f527c75db |
| ocean-crop-430x932.png | ocean / crop | 430x932 | 1x | cd86897a817bbab0cf805f78c13dff813040e405f973f667d5da8234ca3529e7 |
| ocean-adjust-430x932.png | ocean / adjust | 430x932 | 1x | c704a27731a1cba0473cb875b29f7227fb16a0b16ae29962f0bf314ff3a3d596 |
| ocean-loading-430x932.png | ocean / loading | 430x932 | 1x | c258cefdcb5a9778c451121b52d2f0567a9b2d3cef1d11c94d2e2288538905a0 |
| ocean-exporting-430x932.png | ocean / exporting | 430x932 | 1x | e15786a4e416ccbf7f3874db5f6bca03a875ad73dc149be874827826e96f8a61 |
| ocean-failure-430x932.png | ocean / failure | 430x932 | 1x | fba933fea586bcb8f70356f2a7de9f4af66bd2fd3a0c959e68777e4bafa0d040 |
| ocean-unavailable-430x932.png | ocean / unavailable | 430x932 | 1x | 715c144e0b2113009813734bd082eb01ef7567bbfd3849470d9c49b8193c4476 |
| tech-add-430x932.png | tech / add | 430x932 | 1x | df2efbb673cda74ac225143e05e92bb051bc6c46a3ce470847e4f003e9efddb8 |
| tech-resume-430x932.png | tech / resume | 430x932 | 1x | 98516c9f36922216c9e50a10c4491eab428629870e4cd4aaf35906e657d629cd |
| tech-single-430x932.png | tech / single | 430x932 | 1x | f43c7910c993c040b6d6eb10dd096f7b9a4a47b4811321accbeba8fc776ddb02 |
| tech-cropped-430x932.png | tech / cropped | 430x932 | 1x | d11aad7991d69bbad95af9fa60c3c393b202ea5de873c537ef80321044277356 |
| tech-crop-430x932.png | tech / crop | 430x932 | 1x | f82dfe06c60b4f036f858a0e037608f933a3394d0abcf19fb3b4272476bbeec4 |
| tech-adjust-430x932.png | tech / adjust | 430x932 | 1x | bcb34df3dd3819be78cdcf1c12a9c64a715f31880adb2fe82c860d4eb66b8f03 |
| tech-loading-430x932.png | tech / loading | 430x932 | 1x | fee982208ae38d80de4da3824df23f412a786a072b08024321bf5b625f0f46ef |
| tech-exporting-430x932.png | tech / exporting | 430x932 | 1x | 30986217deaa348fe84793fa0d76066b5c2de17cff09b59e6214c1d8364459dc |
| tech-failure-430x932.png | tech / failure | 430x932 | 1x | 18092a86b4523a199b110038a6271c814ad4e2f43c7d4b4c9c4ad64d123da017 |
| tech-unavailable-430x932.png | tech / unavailable | 430x932 | 1x | c93845ad275f1007660891e877c39f6501a69c40dfce3e1b1a53dc13717df5fb |
