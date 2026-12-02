# 李大霄skill

`li-daxiao-thinking` · v0.1 · 第4次修订（revision 4）

以用户指定的《李大霄投资战略》第三版底本为主，以本人公开访谈为辅，模拟其投资判断思路、选择偏好与表达。支持连续追问，并要求按问题核对书本依据。

这是基于资料的思想模拟，与李大霄本人及出版社无隶属关系。模拟答案不冒充本人原话或本人最新意见。

## 使用

将本仓库整个目录放到目标项目的 `.agents/skills/li-daxiao-thinking`，保留内部目录结构。检索脚本需要 Python 3，仅使用标准库，无需另装依赖。

在项目对话中输入：

> 使用 li-daxiao-thinking skill 回答：为什么长期投资要重视上市公司分红？

后续可直接追问。底层模型负责执行规则、读取资料和组织回答；这个仓库本身不包含训练后的模型权重，也不内置实时行情。

## 内容

| 文件 | 用途 |
| --- | --- |
| `SKILL.md` | 调用范围、原文核读、人物判断、追问与表达规则 |
| `references/persona.md` | 12张人物特点卡，属于助手归纳并附书本定位 |
| `references/book-pages.jsonl` | 标准底本90页正文文字，PDF页码7—96 |
| `references/book-index.json` | 106个章节索引与分析摘要 |
| `references/interviews.jsonl` | 59条本人访谈语义摘要，保留来源与日期；非逐字实录 |
| `references/self-sources.json` | 新增7份去重作品、5条文章／报道观点、7条网页短句、6条分析者标注的问答关系 |
| `references/market-context.md` | 市场时点、指数和估值、追问条件更新 |
| `references/examples.md` | 已用于开发的人工评分参照；非独立盲测答案 |
| `references/provenance.json` | 底本与资料来源说明 |
| `scripts/evidence.py` | 按章节、页码或关键词读取证据 |
| `agents/openai.yaml` | skill显示名称与默认调用提示 |

## 检索示例

在仓库目录运行：

```powershell
python.exe -X utf8 scripts/evidence.py audit
python.exe -X utf8 scripts/evidence.py search --query "股东 分红" --kind book --limit 4
python.exe -X utf8 scripts/evidence.py page 40
python.exe -X utf8 scripts/evidence.py search --query "成长" --kind supplement
python.exe -X utf8 scripts/evidence.py source N20261202_04
python.exe -X utf8 scripts/evidence.py qa QA_N20261202_01_02
```

其他系统使用相应的 Python 3 命令。

## 本版验证范围

第3次修订曾累计执行23组、68轮对话，包含早期失败及修订回归。当时最终6组18轮新题通过主助手的原文语义初审；16项功能检查和skill格式检查通过。

执行者为Sol代理，审核由主助手完成；没有独立语义复审，没有证明相对无skill的因果增益，也不保证其他模型、所有问题或真实投资表现。书本OCR、图表和全部历史事实未重新逐项核验。

第4次修订新增7份本人相关文字作品、20组真实问答的语义摘要及来源检索入口。原有39组摘要和书本文字保留。文章设问不计作真实访谈，短句按网页文字核对且未核原音。此次进行检索、来源边界及定向追问复核，未重新进行独立人物盲测，也没有训练模型；本次验证范围见`release.json`。

## 资料与发布范围

本公开版包含书本正文资料、章节分析、本人访谈语义摘要和检索工具，按仓库维护者确认的公开分发范围发布。展示名称为“李大霄skill”；技术调用名仍为 `li-daxiao-thinking`。书本、访谈与助手分析分别保留来源归属。

本仓库仅保留当前skill修订，不包含旧修订程序包、本机数据库、私人路径、模型权重或训练检查点。
