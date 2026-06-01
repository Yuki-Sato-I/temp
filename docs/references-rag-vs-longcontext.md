# 一次資料: RAG / RAG vs ロングコンテキスト 論争

LTで「ソースは?」と聞かれたとき用の出典メモ。
**一次資料（査読論文・arXiv）** と **二次資料（論争の証拠となるブログ等）** を分けて記載する。
最終確認日: 2026-05-31

---

## 1. RAG の元論文（そもそもRAGとは）

- **Lewis et al., 2020, "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"** (NeurIPS 2020)
  - "RAG" という語の出典。検索した文書を生成に組み込む枠組みを提案。
  - ※ 本セッションでは未検証。LT前に arXiv 2005.11401 を確認すること。

---

## 2. 「ロングコンテキストは中間を見失う」現象（論争の火種）

- **Liu et al., 2023, "Lost in the Middle: How Language Models Use Long Contexts"**
  - 長コンテキストに情報を詰めても、**先頭・末尾は強いが中間に置かれた情報を見落とす**ことを実験で示した。
  - 一次資料: arXiv 2307.03172 — https://arxiv.org/abs/2307.03172
  - 査読版（TACL 2024）: https://aclanthology.org/2024.tacl-1.9/
  - コード/データ: https://github.com/nelson-liu/lost-in-the-middle
  - **影響度の根拠**: Semantic Scholar 約2,576引用 / highly influential 161件
    https://www.semanticscholar.org/paper/Lost-in-the-Middle:-How-Language-Models-Use-Long-Liu-Lin/1733eb7792f7a43dd21f51f4d1017a1bffd217b5

---

## 3. 「RAG vs ロングコンテキスト」を正面比較した論文（一次資料）

- **Li et al., 2024 (Google DeepMind), "Retrieval Augmented Generation or Long-Context LLMs? A Comprehensive Study and Hybrid Approach"**
  - 結論: 潤沢なリソースがあればロングコンテキスト(LC)の方が平均性能は上。ただし**RAGはコストが圧倒的に安い**。
  - クエリごとにRAG/LCを振り分ける折衷案 **Self-Route** を提案。
  - arXiv 2407.16833 — https://arxiv.org/abs/2407.16833

- **"Long Context vs. RAG for LLMs: An Evaluation and Revisits", 2024年12月**
  - タスク種別で勝敗が分かれる（Wikipedia系QAはLC有利、対話系・一般質問はRAG有利、chunk-based検索は劣後）。
  - arXiv 2501.01880 — https://arxiv.org/abs/2501.01880

---

## 4. 「ホット（バズっている）」ことの根拠 = 二次資料（論争の証拠）

火種は **Gemini 1.5 の100万トークンコンテキスト**。「全部入るならRAGは不要では?」という議論が噴出。

- 「RAG is DEAD」系の記事（賛成派）:
  - https://medium.com/@reliabledataengineering/rag-is-dead-and-why-thats-the-best-news-you-ll-hear-all-year-0f3de8c44604
  - "Is RAG Obsolete?" (Dataiku) — https://www.dataiku.com/stories/blog/is-rag-obsolete
- ベンダーによる実測での反論（RAG擁護派）:
  - Databricks "Long Context RAG Performance of LLMs" — https://www.databricks.com/blog/long-context-rag-performance-llms
  - Databricks "Long Context RAG Capabilities of OpenAI o1 and Google Gemini" — https://www.databricks.com/blog/long-context-rag-capabilities-openai-o1-and-google-gemini
    - Google自身の論文でも100万トークン時の recall は約60%（=40%以上の事実が「失われる」）と指摘。
- 実務目線の数値（要二次確認）:
  - 1Mトークンリクエストは RAG比で **レイテンシ30〜60倍 / クエリ単価 約1,250倍** という主張あり。
    出典: TianPan.co / SitePoint 等のブログ。**数値はブログ発なので、LTで使うなら一次裏取り推奨。**

---

## LTでの安全な言い回し（テンプレ）

> 「ロングコンテキストの登場でRAGは要らなくなるのか?という議論が2024年に論文レベルで戦わされた。
> 結論は『性能はロングコンテキストがやや有利、でもコスト・速度でRAGが残る』。
> だから両者を使い分ける Self-Route のような折衷案も出ている。」

## 注意（資料の信頼度ランク）

- **強い（一次・査読/arXiv）**: 2, 3 の論文群、引用数（Semantic Scholar）
- **弱い（二次・ブログ、要裏取り）**: 4 の「30〜60倍 / 1,250倍」などの具体数値
- LT本番でこの数値を断定で出すのは避け、「ブログでの試算では」と前置きするのが安全。
