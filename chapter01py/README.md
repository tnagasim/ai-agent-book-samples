# Chapter 01 - 青空文庫司書エージェント（Python版）

## 1. 概要

Claude Agent SDK を使って構築した、青空文庫の作品を紹介する対話型 AI エージェントです。

ユーザーが著者名を入力すると、エージェントが `search_books_by_author` ツールを呼び出し、該当著者の作品を最大10冊、タイトル・説明・URL付きで紹介します。

**対応著者（15名）:**
夏目漱石、太宰治、芥川龍之介、宮沢賢治、森鷗外、樋口一葉、梶井基次郎、小林多喜二、谷崎潤一郎、尾崎紅葉、徳冨蘆花、国木田独歩、田山花袋、島崎藤村、江戸川乱歩

---

## 2. 環境構築

**前提条件:**
- Python 3.13 以上
- [uv](https://docs.astral.sh/uv/) がインストール済み
- Claude Code がインストール済み（`claude login` で認証済み）

**手順:**

```bash
# Claude Code でログイン（未ログインの場合）
claude login

# 依存パッケージのインストール
uv sync
```

---

## 3. 実行手順

```bash
# エージェントを起動
uv run start
```

起動後、プロンプトに著者名を入力してください:

```
青空文庫司書エージェントへようこそ
著者名を入力すると、その著者の作品を最大10冊紹介します。
終了するには 'quit' または 'exit' を入力してください。

著者名: 夏目漱石
```

終了するには `quit`、`exit`、または `q` を入力するか、`Ctrl+C` を押してください。

---

## 4. コードの解説

### ファイル構成

```
chapter01py/
├── librarian.py   # エージェントのメインコード
├── books.json     # 青空文庫の作品データ（15著者・約100冊）
└── pyproject.toml # プロジェクト設定
```

### `librarian.py` の主要コンポーネント

#### ツール定義: `search_books_by_author`

```python
@tool(
    name="search_books_by_author",
    description="青空文庫のカタログから指定した著者の作品を検索します。",
    input_schema={"author": Annotated[str, "著者名（例: '夏目漱石'）"]},
)
async def search_books_by_author(args: dict) -> dict:
    ...
```

`@tool` デコレータで Claude が呼び出せる関数を定義します。`books.json` から著者名で完全一致検索し、最大10冊の情報を返します。

#### MCP サーバーの作成

```python
mcp_server = create_sdk_mcp_server(
    name="librarian",
    tools=[search_books_by_author],
)
```

`create_sdk_mcp_server` でツールを MCP（Model Context Protocol）サーバーとしてパッケージ化します。これにより Claude がツールを安全に呼び出せるようになります。

#### エージェントの設定

```python
OPTIONS = ClaudeAgentOptions(
    system_prompt=SYSTEM,
    mcp_servers={"librarian": mcp_server},
    permission_mode="bypassPermissions",
    max_turns=10,
)
```

システムプロンプトでエージェントの役割と対応著者を指定し、MCPサーバーを接続します。`max_turns=10` でエージェントの最大思考ループ数を制限します。

#### クエリの実行: `ask_librarian`

```python
async def ask_librarian(user_query: str) -> str:
    gen = query(prompt=user_query, options=OPTIONS)
    async for message in gen:
        if isinstance(message, ResultMessage):
            result = message.result or ""
            break
    return result
```

`query()` はエージェントとのやり取りを非同期ジェネレータとして返します。`ResultMessage` を受け取った時点で最終回答を取得します。
