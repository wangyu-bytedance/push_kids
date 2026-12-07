# 多图识别与证据归并示例

以下是合成的五张学习照片转写。国家平台目录用于核对命名和章节边界，转写中的题干提供本次学习证据。

## 输入片段

| 片段 ID | 转写或可见情况 |
| --- | --- |
| `photo-01#01` | 分别认读两组。第一组 a、o、e。第二组 b、p、m、f。 |
| `photo-01#02` | 给 gui 标第一声，并说调号标在哪个字母上。 |
| `photo-02#01` | 认读 ai、ei、ui。 |
| `photo-02#02` | 认读 d、t、n、l。 |
| `photo-03#01` | 写出 box、apple、baby 的复数。 |
| `photo-04#01` | 写出 dress 的复数。 |
| `photo-04#02` | 看图用 I can 说自己会游泳或跑步。 |
| `photo-05#01` | 每组 4 个，摆 3 组。把 4 + 4 + 4 改写成乘法算式，解释两个因数分别表示什么。 |
| `photo-05#02` | 照片底部有一道题，题干被裁掉。 |

## 从片段到知识点

1. 照片 1 同时给出韵母、声母和一个标调问题。五·四学制统编语文一上第二单元分开编排 a、o、e 与 b、p、m、f。第一个片段里两组各有认读内容，因此两项可用同一片段 ID，各引用自己的那一组。标调问题有独立要求，单列「拼音声调」。 [统编语文一上公开目录](https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/national_lesson/trees/52df02ab-09f6-4fb3-9b39-34f38b2419ab.json)
2. 照片 2 提供另外一组韵母和声母，与照片 1 的同名目标合并。复韵母所在小节不同，材料的认读目标仍可共用「拼音韵母」。标调仍只引用明确标调的片段。
3. 照片 3、4 都练名词复数，合为「语法：名词复数」并保留双图证据。照片 4 还练表达能力的固定句框，另生成「句式：I can」。国家平台公开目录中的同类课时可以用来核对句式。 [牛津上海版英语二上公开目录](https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/national_lesson/trees/de294f3a-a259-4f10-830b-3c065bc60761.json)
4. 照片 5 独立说明几组、每组几个，与公开目录的乘法引入小节对应，归「乘法的意义」。照片下半题只保留待确认项。 [沪教数学二上公开目录](https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/national_lesson/trees/659d8c41-dd16-492d-9686-57e8edb39b95.json)

## 输出示例

```json
{
  "items": [
    {
      "subject": "语文",
      "topic": "拼音韵母",
      "intent": "辨认并读出两组韵母。",
      "observed_rules": [
        "认读单韵母 a、o、e。",
        "认读复韵母 ai、ei、ui。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-01#01",
          "snippet": "第一组 a、o、e。"
        },
        {
          "fragment_id": "photo-02#01",
          "snippet": "认读 ai、ei、ui。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    },
    {
      "subject": "语文",
      "topic": "拼音声母",
      "intent": "辨认并读出两组声母。",
      "observed_rules": [
        "认读 b、p、m、f。",
        "认读 d、t、n、l。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-01#01",
          "snippet": "第二组 b、p、m、f。"
        },
        {
          "fragment_id": "photo-02#02",
          "snippet": "认读 d、t、n、l。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    },
    {
      "subject": "语文",
      "topic": "拼音声调",
      "intent": "给含 ui 的音节标第一声，并指出调号的位置。",
      "observed_rules": [
        "ui 的调号标在 i 上，gui 的第一声写作 guī。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-01#02",
          "snippet": "给 gui 标第一声，并说调号标在哪个字母上。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    },
    {
      "subject": "英语",
      "topic": "语法：名词复数",
      "intent": "根据名词词尾写出常见规则复数。",
      "observed_rules": [
        "常见规则直接加 -s，如 apple → apples。",
        "以 x 或 ss 结尾的这组名词加 -es，如 box → boxes、dress → dresses。",
        "以辅音字母加 y 结尾的这组名词，改 y 为 i 再加 -es，如 baby → babies。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-03#01",
          "snippet": "写出 box、apple、baby 的复数。"
        },
        {
          "fragment_id": "photo-04#01",
          "snippet": "写出 dress 的复数。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    },
    {
      "subject": "英语",
      "topic": "句式：I can",
      "intent": "根据图中动作，用 I can 表达会做什么。",
      "observed_rules": [
        "用 I can + 动词原形表达能力，本次用 swim、run。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-04#02",
          "snippet": "看图用 I can 说自己会游泳或跑步。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    },
    {
      "subject": "数学",
      "topic": "乘法的意义",
      "intent": "用乘法表示等组累加，并解释因数含义。",
      "observed_rules": [
        "数量相同的几组可以用乘法表示，两个因数对应组数和每组的个数。"
      ],
      "evidence": [
        {
          "fragment_id": "photo-05#01",
          "snippet": "每组 4 个，摆 3 组。把 4 + 4 + 4 改写成乘法算式，解释两个因数分别表示什么。"
        }
      ],
      "confidence": "high",
      "uncertainty": null
    }
  ],
  "uncertainties": [
    "photo-05#02 的题干被裁掉，需要补拍该题才能判断考查目标。"
  ]
}
```
