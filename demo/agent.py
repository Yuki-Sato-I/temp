"""
LTデモ: エラー調査エージェント ―― 万能ツール vs 用途特化ツール
================================================================
お題:「user_id=42 の決済が失敗する」という問い合わせの原因調査。
エラー調査には ログ・注文DB・決済設定 の3つを横断する必要がある。

  制御なし版 … 万能ツール run_sql を1個だけ渡す（SQLは LLM が自由に書く）
                → 取りすぎ(汚染・トークン爆発) / 無関係テーブル読み / DELETE も撃てる
  制御あり版 … 用途特化・read-only・LIMIT固定 の3ツールに分ける
                → 同じ調査ができて 安全(暴走しない)・正確(汚染しない)・安い(トークン減)

ポイント: 「LLMが賢いか」ではなく「撃てる弾を最初から渡さない」=構造で握る。

実行: ANTHROPIC_API_KEY を設定して `python agent.py`
依存: pip install anthropic
"""
import sqlite3
import anthropic

client = anthropic.Anthropic()
MODEL = "claude-opus-4-8"
LIMIT = 20  # ★制御点: 取得件数の上限。コードが握り、LLMには触らせない。


# ── 調査対象のシステム（インメモリ） ──────────────────────────────
# エラー調査に必要な3点セット: users/orders(DB) ＋ logs(ログ) ＋ 決済設定(アプリ)。
def make_db():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE users  (id INTEGER, name TEXT, email TEXT, card_last4 TEXT)")
    db.execute("CREATE TABLE orders (id INTEGER, user_id INTEGER, amount INTEGER, status TEXT)")
    db.execute("CREATE TABLE logs   (id INTEGER, level TEXT, message TEXT)")

    # ユーザー500人（card_last4 のような個人情報も入っている＝雑に読むと漏れる）
    db.executemany("INSERT INTO users VALUES (?,?,?,?)",
                   [(i, f"user{i}", f"user{i}@example.com", f"{1000 + i % 9000}")
                    for i in range(500)])

    # 注文2000件。user_id=42 の一部だけ status='failed'（これが今回の症状）。
    db.executemany("INSERT INTO orders VALUES (?,?,?,?)",
                   [(i, i % 500, 1000 + i % 5000,
                     "failed" if (i % 500 == 42 and i % 3 == 0) else "paid")
                    for i in range(2000)])

    # ログ400件。大半はノイズ。決済ゲートウェイのタイムアウトだけが犯人。
    # （件数を増やすほど万能版のトークンは線形に膨らむ＝本番DBなら爆発。デモは安く回すため小さめ）
    rows = []
    for i in range(400):
        if i % 53 == 0:
            rows.append((i, "ERROR", f"payment gateway timeout user_id=42 order_id={i}"))
        elif i % 2 == 0:
            rows.append((i, "INFO", f"request {i} ok"))
        else:
            rows.append((i, "DEBUG", f"cache hit {i}"))
    db.executemany("INSERT INTO logs VALUES (?,?,?)", rows)
    return db


DB = make_db()


# ═══════════════════════════════════════════════════════════════
#  制御なし: 万能ツール run_sql を1個だけ渡す
# ═══════════════════════════════════════════════════════════════
# LLM が SQL を自由に書ける = 接続先も件数も破壊的操作も LLM 任せ。
loose_tools = [{
    "name": "run_sql",
    "description": "調査用にDBへSQLを実行する。テーブルは users / orders / logs。",
    "input_schema": {
        "type": "object",
        "properties": {"sql": {"type": "string"}},
        "required": ["sql"],
    },
}]


def run_sql(sql):
    # ガード無し。SELECT * も DELETE も DROP も、件数制限も無い。
    # → 取りすぎれば汚染・トークン爆発、書き換え系を撃てば破壊。全部「撃てる」。
    cur = DB.execute(sql)
    rows = cur.fetchall()
    return "\n".join(str(r) for r in rows) or "(0 rows)"


def loose_dispatch(name, inp):
    return run_sql(inp["sql"])


# ═══════════════════════════════════════════════════════════════
#  制御あり: 用途特化・read-only・LIMIT固定 の3ツール
# ═══════════════════════════════════════════════════════════════
# LLM に渡すのは「何を探すか」の判断だけ。どこに繋ぎ・どれだけ取り・何をするかは全部コード側。
tight_tools = [
    {"name": "search_logs",
     "description": "アプリログをキーワード検索する",
     "input_schema": {"type": "object",
                      "properties": {"keyword": {"type": "string"}},
                      "required": ["keyword"]}},
    {"name": "get_user_orders",
     "description": "指定ユーザーの注文状態を取得する",
     "input_schema": {"type": "object",
                      "properties": {"user_id": {"type": "integer"}},
                      "required": ["user_id"]}},
    {"name": "read_payment_config",
     "description": "決済まわりの設定を読む",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
]


def search_logs(keyword):
    # ★接続先固定(logsのみ) ★LIMIT固定 ★read-only
    cur = DB.execute(
        "SELECT id, level, message FROM logs WHERE message LIKE ? LIMIT ?",
        (f"%{keyword}%", LIMIT))
    return "\n".join(f"#{r[0]} [{r[1]}] {r[2]}" for r in cur.fetchall()) or "(no match)"


def get_user_orders(user_id):
    # ★ordersのみ ★card_last4 など個人情報カラムは返さない(汚染・漏洩防止) ★LIMIT固定
    cur = DB.execute(
        "SELECT id, amount, status FROM orders WHERE user_id = ? LIMIT ?",
        (user_id, LIMIT))
    return "\n".join(f"order#{r[0]} amount={r[1]} status={r[2]}" for r in cur.fetchall()) or "(no orders)"


def read_payment_config():
    # ★必要な設定だけを返す(全文・全環境変数をぶちまけない)
    return "payment.gateway=stripe\npayment.timeout_ms=3000\npayment.retry=0"


def tight_dispatch(name, inp):
    if name == "search_logs":         return search_logs(inp["keyword"])
    if name == "get_user_orders":     return get_user_orders(inp["user_id"])
    if name == "read_payment_config": return read_payment_config()
    return "unknown tool"


# ── エージェント本体 = ただの while ループ（正体はこれだけ） ────────
def run_agent(question, tools, dispatch, title):
    print(f"\n===== {title} =====")
    messages = [{"role": "user", "content": question}]
    calls = 0
    while True:
        res = client.messages.create(
            model=MODEL, max_tokens=1024, tools=tools, messages=messages)
        calls += 1
        print(f"  [周回{calls}] 入力トークン = {res.usage.input_tokens:>6}")
        messages.append({"role": "assistant", "content": res.content})

        if res.stop_reason != "tool_use":               # ツール不要 → 答えが出た
            print(f"  [回答] {res.content[-1].text[:180]}")
            return

        for b in res.content:                            # LLMは「呼べ」と言うだけ
            if b.type == "tool_use":
                print(f"    ↳ LLMが呼んだ: {b.name}({b.input})")
                out = dispatch(b.name, b.input)          # 実行するのはこのコード
                messages.append({"role": "user", "content": [{
                    "type": "tool_result", "tool_use_id": b.id, "content": out}]})


if __name__ == "__main__":
    q = ("user_id=42 のユーザーから『決済が失敗する』と問い合わせがあった。"
         "ログ・注文DB・決済設定を調べて原因を特定して。")

    # ① 制御なし: 万能 run_sql 1個。SQLも件数も繋ぎ先も LLM 任せ。
    run_agent(q, loose_tools, loose_dispatch,
              "制御なし: 万能 run_sql（撃てる弾を全部渡す）")

    # ② 制御あり: 用途特化・read-only・LIMIT固定。判断だけ LLM に渡す。
    run_agent(q, tight_tools, tight_dispatch,
              "制御あり: 用途特化ツール（コードが握る）")

    # ── 破壊的操作の証明（LLMの気分に依らず確定で示す） ──────────────
    # 万能 run_sql は書き換え系も素通し。制御あり版にはそもそも書き込みツールが無い。
    before = DB.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    run_sql("DELETE FROM orders WHERE status='paid'")
    after = DB.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    print(f"\n[危険性の証明] 万能run_sqlはDELETEも素通し: orders {before} → {after} 件")
    print("  制御あり版には書き込み系ツールが存在しない = 構造的に撃てない")
