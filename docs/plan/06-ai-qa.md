# AI 问答、检索与术语表

[返回实现计划导航](../../实现计划.md)

## 11. AI 问答设计



### 11.1 P0 问答范围



P0 支持三类上下文：



```text

paper      默认整篇论文问答

selection  划段落 / 划句作为提示约束

page       当前页补充上下文

```



已确认首版默认：



- 用户不划选内容时，AI 默认按整篇论文回答。

- 用户划段落或划句时，选区作为额外提示约束，要求模型优先解释或围绕该选区回答。

- 默认整篇论文问答不能每次把完整 PDF 文本硬塞给模型；必须先抽取论文文本，建立论文级 chunk / 章节索引，再按问题检索和组装上下文。

- P0 已确认使用 SQLite FTS5 + 页码 / 章节 chunk；不引入 embedding、sqlite-vec 或 LanceDB。

- 如果上下文不足，回答必须说明不足，不允许编造。



### 11.2 ContextBuilder



`ContextBuilder` 负责把前端传来的阅读状态变成模型输入。



输入：



```text

paper_id

pdf_variant: source | mono | dual

page

selection_text

selection_rects

question

scope

```



输出：



```text

system_prompt

user_prompt

context_blocks

citations

```



P0 prompt 规则：



- 只回答和上下文有关的问题。

- 如果上下文不足，明确说明不足。

- 回答必须标注页码。

- 不要把推测说成论文结论。

- 如果用户问翻译问题，优先解释原文含义，再给中文表达。

- 当用户提供划句 / 划段落时，必须明确区分“选区原文意思”和“整篇论文背景”。



P0 检索流程：



1. 确认当前 `paper_id` 已有 `paper_chunks` 和 `paper_chunks_fts` 索引；没有则异步抽取文本并建立索引。

2. 根据用户问题生成 FTS5 查询词，先检索整篇论文 chunk。

3. 合并当前页、相邻页、章节标题命中的 chunk，提高阅读上下文连续性。

4. 如果用户提供选区，选区作为最高优先级 context block，同时保留整篇检索结果。

5. 按 token 预算截断和去重，保留 page、section_title、quote 作为 citation。

6. 没有足够命中时，回答应说明上下文不足，并提示用户选择段落或换一种问法。



### 11.3 引用与定位



P0 引用粒度：



```text

page + quote

```



点击引用时跳转到对应页。



如果选区有 rects，则保存：



```text

page + quote + rects

```



P0 不要求自动高亮 FTS chunk 坐标；自动高亮定位放 P1。



P1 增强：



```text

page + paragraph_id + rects

```



P2 增强：



```text

section_id + figure_id + table_id + reference_id

```



### 11.4 模型 Provider



接口：



```python

class LLMProvider:

    def chat(self, messages: list[Message], options: ChatOptions) -> ChatResult: ...

    def validate(self) -> ProviderStatus: ...

```



P0 支持：



- 内置 DeepSeek 预设。

- OpenAI-compatible endpoint，允许用户填写 `base_url`、`model`、`api_key`。



P1 支持：



- Ollama。

- LM Studio。



P0 设置必须区分翻译 API 和问答 API。配置示例：



```json

{

  "translation_api": {

    "provider": "deepseek",

    "base_url": "https://api.deepseek.com",

    "model": "deepseek-v4-flash",

    "api_key": ""

  },

  "qa_api": {

    "provider": "deepseek",

    "base_url": "https://api.deepseek.com",

    "model": "deepseek-v4-flash",

    "api_key": ""

  }

}

```



