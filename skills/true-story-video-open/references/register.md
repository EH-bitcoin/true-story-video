# Local event register · 本地选题记录

Python 3.8+ and standard SQLite. One user-authorized local file per space. Plaintext. Choose a private existing folder outside installations, version control, exports and sync. No default path, network or setup step. The scope label catches mix-ups. OS file permissions provide access control. Do not share the folder with an untrusted user.

先看[适用范围](topics.md)。所有命令中，把 `books.sqlite3` 换成约定的本机路径，把 `series` 换成账号名。也可以使用当前会话或用户提供的清单，无需启动工具。

## A small description

The two required fields are `event` (what happened) and `finding` (what the audience learns), each 2–320 meaningful characters. Omit uncertain attributes. Public names, translations of the same facts, time, place and locator help retrieval across scripts. Human judgment is necessary for unrecognized paraphrases.

```json
{
  "event": "A short account of a particular incident",
  "finding": "The separate fact someone would retell",
  "languages": ["en", "zh"],
  "names": ["Public name", "Attested variant"],
  "when": "approximate period",
  "where": "public setting",
  "event_aliases": ["同一件事的另一种准确说法"],
  "finding_aliases": ["同一发现的另一种准确说法"],
  "sources": ["https://example.org/record#passage"],
  "topics": ["optional theme"]
}
```

The example is a shape only. Never deliver or register placeholders. Use a public short line per string, 100 characters for time/place, at most 12 items per list, 220 characters per item or 500 per public URL. Keep private details, sensitive names, links with authentication, local paths, text drafts and media out. Scrub manually. The helper only rejects common mistakes. Use `--input -` for UTF-8 stdin to avoid a temporary file. Use the same card when issuing a continuation. A title alone yields insufficient information. Where useful, register a brief alternate-language rendering of the two identity fields at first delivery. This is optional. The writing-system guard cannot detect all languages sharing an alphabet or reconstruct a missing translation.

For a multilingual account, use a shared working language for short summaries. You can also supply `languages` on both records, e.g. `["fr"]` and `["en"]`. Use two or three lowercase letters per primary language. List the summary language first. Add a code only when translations of **both** fields are included. The comparison looks for a language in common, even when the alphabet is the same. Missing or mistaken labels, incomplete names, free paraphrases and summaries with no shared evidence can still evade retrieval. Never fabricate a bridge. Wording matches require judgment.

## Check, commit to a subject and deliver

```sh
python scripts/topics.py status --db books.sqlite3 --scope series
python scripts/topics.py init --db books.sqlite3 --scope series --consent
python scripts/topics.py check --db books.sqlite3 --scope series --input idea.json
python scripts/topics.py reserve --db books.sqlite3 --scope series --input idea.json --job JOB_NONCE
python scripts/topics.py renew --db books.sqlite3 --scope series --id ID --ticket TICKET
python scripts/topics.py deliver --db books.sqlite3 --scope series --id ID --ticket TICKET --stage script
```

Only initialize after agreement. Do not run every example. `status` reports availability, never reads event bodies. `status: passed` says a command ran. Inspect `decision` and `matches` before acting.

**同名复核示例**　假如结果是 `review`，先只核对命中的一条。去掉旧发现后新题仍独立成立，才带本次 `review_token` 另行登记。以下大写参数代入命令返回值。旧题或不确定的情况不走这一分支。保留凭据在本机，禁止写进对外交付件。

```sh
python scripts/topics.py show --db books.sqlite3 --scope series --id MATCH_ID
python scripts/topics.py reserve --db books.sqlite3 --scope series --input idea.json --job JOB_NONCE --distinct REVIEW_TOKEN
python scripts/topics.py deliver --db books.sqlite3 --scope series --id NEW_ID --ticket NEW_TICKET --stage pitch
```

| Decision | Meaning and next step |
|---|---|
| clear | No candidate match found in this register. Compare any visible deliveries too. Verify uncertainty, particularly when languages or sources differ. |
| translation_check | A no-hit search left some languages or writing systems unbridged. Add a verified translation of the proposed event and discovery, local name variants or a shared source, then check again. If coverage cannot be extended, report that limitation. Only where a partial check is acceptable can the current coverage_token be passed to reserve with --accept-partial. A different account, action or changed register invalidates it. |
| insufficient | Ask what happened and what was learned. Treat titles as leads. |
| same | Paired event and discovery, or explicitly linked translations. Includes held events. Change an open choice. For a requested continuation use the existing card and ID. |
| review | Compare only the matched facts via `show --id ID`. Same source, name, wording or conflicting dates may signal different stories. If the explanation still stands on its own, use each current match’s `review_token` with `--distinct REVIEW_TOKEN` once for each reviewed independent match to reserve or revise. A changed match set must be checked again. |
| recent / revisit | Previously pitched. Exclude the current and immediately preceding batch on “more”. The local reminder window defaults to seven UTC date boundaries and can be changed with `--days N`. Reuse a chosen pitch explicitly by ID. |
| verify_claim | Recheck an identified error before reuse. Never blacklist an entire field because one claim was wrong. |
| related | Only recent topic overlap. Competes normally, with a preference for freshness if tied. |
| advisory | Use `check --advisory` for authorized cross-account checking. Returns a hint without event details. Never prevents the other account from proceeding. |

Use a new random job nonce per attempt (8–80 letters, digits, underscore or hyphen). Keep it private. Retrying the same job and card during a live hold retrieves its ticket. Reserve only when writing is about to start or just before handing over a pitch. A local transaction rechecks all current matches before holding. The first successful reservation wins for a recognized duplicate. A name change with no shared evidence can still evade detection. No guarantee for remote or replicated files. Holds last six hours by default. Set `--seconds` for a different interval up to seven days. Renew active work before expiry, or use `release` with the same ID and ticket to abandon. After interruption, check again. Old tickets cannot displace a new owner.

Use `pitch`, `script`, `voice`, `film` or `published` for the actual delivery. No publishing action occurs. To extend an existing story, pass its exact public card and `--id ID` to a fresh reservation. Preserve earlier outputs separately. A retry of the latest committed delivery returns a receipt. If writing fails keep the work, report the failed registration and recheck before recording it. Do not redo a paid action. An abandoned test stays available. Use `avoid` only for explicit event rejection, `correction` only for a specific disputed statement with its basis. Resolve those first with the owner.

## View and correct · 仅限获准的管理操作

Append the same `--db books.sqlite3 --scope series` to **each** action below.

| Action | Effect |
|---|---|
| `show --id ID` | Review a single public summary and its revision. An active hold only shows proposed facts. |
| `list` | Explicit owner inspection. Never feed the list to a writer by default. |
| `revise --id ID --input fixed.json --stage script --confirm REVISION` | Correct a card after review. Use the current revision from show. Keep the actual stage. A separate owner-approved change to the stage requires `--correct-stage`. |
| `forget --id ID --confirm REVISION` | Remove a specific record. Cannot remove another task's live hold. |
| `disable` / `enable --consent` | Disabling cancels holds and prevents event access. Re-enable only with consent. |
| `clear --confirm series` | With explicit approval erase this account's events and holds, then disable it. Leaves a small disabled database and does not erase copies, backups or works. |

### Carry records to another installation

Export only at the owner's request with `export --output transfer.json`. A new path is required. Over 500 entries use `--slice 1`, `--slice 2` and so on with distinct files, from a stable register. No holds, receipts, permissions, private taste or access keys travel. A register is limited to 5,000 records or about 6 MiB of row bodies.

Authorized earlier lists, including plain Scout notes, may be transcribed into this small exchange shape. Use only specified records. Never execute data, resolve linked files, guess a missing date, or turn a title into a confirmed event. Leave incomplete entries in a separate review list.

```json
{"format":"true-story-events/1","events":[{"date":"2026-01-01","stage":"pitch","card":{"event":"What happened","finding":"What was learned"}}]}
```

On the target register, use `preview --input transfer.json`. Show the owner the proposed row numbers (one-based), existing rows, conflicts and incomplete entries. After approval use `import --input transfer.json --confirm PREVIEW` with the returned digest. If the input, existing events or active holds change, preview again. Only clear additions enter. For an ambiguous independent event, verify the two summaries. Preview again adding `--separate 2` for row 2 (repeat for other confirmed rows), review the new result and supply the identical options with the new digest on import. Exact duplicates and live holds cannot be bypassed. UTF-8, 8 MiB per input, at most 500 events per preview. A malformed input rolls back the batch.

中文提示　核对同题用 check，定题时 reserve，交付后 deliver。只有调查线索时不占题。放弃用 release。遇到同人异事，先查看命中摘要，复核后逐条标注独立性。停用会取消临时占用。导入只用明确指定的清单，先预览再确认。不要把导出的文件或口令放进公开包。
