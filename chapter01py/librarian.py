import asyncio
import json
from pathlib import Path
from typing import Annotated

from claude_agent_sdk import (
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
    tool,
)

BOOKS: list[dict] = json.loads(
    (Path(__file__).parent / "books.json").read_text(encoding="utf-8")
)

SYSTEM = (
    "あなたは青空文庫の司書エージェントです。"
    "ユーザーが著者名を入力したら、search_books_by_author ツールを使って"
    "その著者の作品を検索し、最大10冊を丁寧に紹介してください。"
    "著者が見つからない場合は、登録されている著者名の一覧を案内してください。\n\n"
    "登録著者: 夏目漱石、太宰治、芥川龍之介、宮沢賢治、森鷗外、"
    "樋口一葉、梶井基次郎、小林多喜二、谷崎潤一郎、尾崎紅葉、"
    "徳冨蘆花、国木田独歩、田山花袋、島崎藤村、江戸川乱歩"
)


@tool(
    name="search_books_by_author",
    description=(
        "青空文庫のカタログから指定した著者の作品を検索します。"
        "著者名に完全一致する作品を最大10冊返します。"
    ),
    input_schema={"author": Annotated[str, "著者名（例: '夏目漱石'）"]},
)
async def search_books_by_author(args: dict) -> dict:
    author = args["author"]
    matches = [b for b in BOOKS if b["author"] == author][:10]
    if not matches:
        text = f"「{author}」の著作は見つかりませんでした。"
    else:
        lines = [f"{author}の作品（{len(matches)}冊）:"]
        for b in matches:
            lines.append(f"・{b['title']} — {b['description']}")
            lines.append(f"  {b['url']}")
        text = "\n".join(lines)
    return {"content": [{"type": "text", "text": text}]}


mcp_server = create_sdk_mcp_server(
    name="librarian",
    tools=[search_books_by_author],
)

OPTIONS = ClaudeAgentOptions(
    system_prompt=SYSTEM,
    mcp_servers={"librarian": mcp_server},
    permission_mode="bypassPermissions",
    max_turns=10,
)


async def ask_librarian(user_query: str) -> str:
    result = ""
    gen = query(prompt=user_query, options=OPTIONS)
    try:
        async for message in gen:
            if isinstance(message, ResultMessage):
                result = message.result or ""
                break
    finally:
        await gen.aclose()
    return result


async def main() -> None:
    print("青空文庫司書エージェントへようこそ")
    print("著者名を入力すると、その著者の作品を最大10冊紹介します。")
    print("終了するには 'quit' または 'exit' を入力してください。\n")

    while True:
        try:
            author = input("著者名: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nご利用ありがとうございました。")
            break

        if not author:
            continue

        if author.lower() in ("quit", "exit", "q"):
            print("ご利用ありがとうございました。")
            break

        print()
        result = await ask_librarian(f"{author}の本を最大10冊教えてください。")
        print(result)
        print()


def run() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    run()
