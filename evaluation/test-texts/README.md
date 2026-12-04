# 测试文本（示例，非正式案例）

三份带"埋点"的短文本，用于演示与回归测试。任何人可用自己的稿件替换；`*.key.md` 列出埋设的错误与**不该改**的地方。

| 文件 | 语言/任务 | 用途 |
|---|---|---|
| `en-abstract-with-errors.example.txt` | 英文润色 | 语法、搭配、格式、口语词、术语漂移 + 须保留的限定词/引用/数值/公式 |
| `zh-abstract-for-translation.example.txt` | 中译英 | 可能→may、相关→associated、表1→Table 1、图2→Fig. 2 的等价映射 |
| `zh-grant-for-translation.example.txt` | 中译英（基金申请书语域） | "拟/预期/有望"不得译成已完成；"很大的提升"不得补成 significant；"已证明优于"（原文即强断言）须保留强度；表 2/图 4/第 3 节指向 |

回归测试：`python3 scripts/selftest.py`（A–F 用例覆盖前两份文本的关键埋点）；第三份用于人工核验语域规则（`references/register-guide.md`）。
