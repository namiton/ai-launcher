# DESIGN.md — AI Launcher

The design source of truth for the launcher UI. A desktop-app style manager: two rounded panels (navigation and content) on a darker backdrop, a toolbar with search, and a table of tools with labeled actions at the end of each row. Reference idiom: VRChat Creator Companion style project managers (ALCOM) and Windows 11 apps. Borrow the structure, not anyone's branding.

## 1. Theme

- A table you scan and act on. Every row reads left to right: state, name, facts, actions.
- Follows the OS light/dark preference. Dark is the reference look.
- Color carries meaning only: process state (green / amber / red), the one "open" action (blue). Everything else is neutral.

## 2. Color

| Token | Light | Dark | Role |
|---|---|---|---|
| `--backdrop` | `#e9ebee` | `#0c0d0f` | Window background behind the panels |
| `--panel` | `#ffffff` | `#1c1e22` | Sidebar and content panels, dialogs |
| `--panel-2` | `#f2f3f5` | `#25282d` | Table header, row hover, inputs, log viewer |
| `--border` | `#dde1e6` | `#30343a` | Panel outline, selected nav outline, input outline |
| `--text` | `#1b1f24` | `#e7e9ec` | Primary text |
| `--text-2` | `#5b636d` | `#8f98a3` | Secondary text, column headers, meta |
| `--accent` | `#2f6fde` | `#4b8df8` | 開く button, focus ring, links |
| `--accent-text` | `#ffffff` | `#ffffff` | Text on accent |
| `--neutral-btn` | `#e3e6ea` | `#dfe2e6` | Main row button (起動 / ターミナル) fill |
| `--neutral-btn-text` | `#1b1f24` | `#15171a` | Text on the main row button |
| `--ok` | `#1f9d55` | `#3ccf7b` | Running |
| `--warn` | `#c27c0e` | `#e8a93a` | Starting, VRAM near full |
| `--danger` | `#cf3a3a` | `#f06a6a` | Error text, 停止 text |

Do not invent other colors. Translucent variants use `color-mix()` of these tokens.

## 3. Typography

- Stack: `"Segoe UI Variable", "Segoe UI", "Yu Gothic UI", "Hiragino Sans", system-ui, sans-serif`. Mono: `"Cascadia Mono", Consolas, ui-monospace, monospace`.
- Scale: 11 / 12 / 13 / 14 / 15 px. Body 13px, line-height 1.45.
- Tool name 14px/400 `--text`; the line under it 12px `--text-2`. Column headers 12px `--text-2`. Toolbar title 15px/600. Buttons 12px/600.
- Addresses and the VRAM figure use mono 12px. Nothing else is mono.

## 4. Components

- **Panel**: `--panel`, radius 10px, 1px `--border`. Sidebar panel and content panel sit 8px apart with 8px margin to the window edge.
- **Nav item**: height 32px, radius 6px, padding 0 10px, icon 16px + label 13px, count right-aligned 12px `--text-2`. Hover `--panel-2`. Selected: 1px `--border` outline + `--panel-2` fill (no accent marker).
- **Toolbar** (top of the content panel, height 52px, padding 0 12px): title (current view name), refresh icon button, search field filling the rest, then the 追加 text button (outlined `.btn`, not accent). Search field: height 32px, radius 6px, `--panel-2` fill, 1px `--border`, search icon 14px `--text-2` inside on the left.
- **Table header**: height 32px, `--panel-2` fill, 12px `--text-2`, bottom 1px `--border`.
- **Row**: min-height 52px, padding 6px 12px, no divider lines; hover `--panel-2`. Columns: status dot (24px) | name + sub line (1fr) | カテゴリ (88px, only in すべて / 実行中) | 種類 (72px) | アドレス (160px, mono) | GPU (64px, right-aligned) | actions (auto).
- **Sub line**: the description; if none, the folder path.
- **Row buttons** (labeled, height 28px, radius 6px, padding 0 12px, 12px/600):
  - 起動 / ターミナル: `--neutral-btn` fill, `--neutral-btn-text`.
  - 開く (running server with a URL): `--accent` fill, `--accent-text`.
  - 停止: transparent, 1px `--border`, `--danger` text.
  - "…" (more): 28×28 icon button → menu with ログ (server only) and フォルダー, a divider, then 編集 and 一覧から削除.
  - Start options switch (only when the tool has presets or a model folder, and is not running): a 28×28 button in the secondary slot, same fill as 起動, with a 14px chevron-down, tooltip 起動の設定. It opens a menu with up to two groups, each under a 12px `--text-2` heading: プリセット (標準 or the entry's `default_name`, then each preset) and モデル (指定しない, then each GGUF as `name（14.6 GB）`, or a muted GGUF ファイルなし). A 16px `--accent` check marks the current choice in each group. Choosing an item only changes the choice; 起動 starts with it (tooltip `起動（128K · model）`). The sub line starts with the choice (`128K · model · …`); while running it shows what the running process was started with.
  - Fixed slots so buttons line up across rows: [main 72px] [secondary 56px] [more 28px].
- **Menu**: `--panel`, 1px `--border`, radius 8px, padding 4px, shadow `0 8px 24px rgb(0 0 0 / .3)`; items 30px high, 13px, hover `--panel-2`.
- **Menu divider**: 1px `--border`, margin 4px 6px.
- **GPU column**: while a tool runs, its measured GPU memory (its whole process tree, from Windows' GPU Process Memory counters) in `--text`, tooltip 使用量; otherwise the registered estimate `vram_gb` in `--text-2`, tooltip 目安. Mono 12px, right-aligned, one decimal for measured values.
- **Settings: 起動 group**: one switch row サインイン時に起動 (Windows only), between 表示 and アップデート.
- **Tool form dialog** (追加 / 編集): standard dialog, title ツールを追加 / ツールを編集. A two-column grid (label 120px in `--text-2`, control 1fr), 8px row gap, 12px column gap. Rows: 名前, カテゴリ, 種類, コマンド, 作業フォルダー, URL and ポート (Web only, hidden otherwise), 説明, GPU メモリ（GB）. The コマンド row holds the default command and the presets in one block, 8px apart: first the default row [name 120px, an input holding 標準 unless renamed (`default_name`; 標準 or blank saves nothing); it cannot be removed][command 1fr, mono][編集…][参照, desktop build only], then one row per preset [name 120px][command 1fr, mono][編集…][削除], then プリセットを追加, which copies the default row's command into a new row. The default row is the entry's `command`; the others are `presets`. A name used twice (the default row's included) shows 「同じ名前があります: {name}」 in the error line. Its label aligns to the top of the block. モデルフォルダー (mono, 参照 in the desktop build) and モデルの引数 (mono, default `-m`) sit after ポート and show only for Web. Command and path inputs use mono. 参照 (outlined `.btn`) sits right of the default command and 作業フォルダー only in the desktop build. 編集… (outlined `.btn`, every build) opens the command dialog for its row. Under 640px each command row takes two lines: [name][参照 / 削除] above [command][編集…]. One error line in `--danger` above the buttons. Buttons: キャンセル, 保存 (accent).
- **Command dialog** (opened by 編集… of a command row, over the tool form): title コマンドを編集, width min(960px, 100vw − 32px). One mono 12px textarea, 50vh high (min 160px), `--panel-2` fill, 1px `--border`, radius 6px, padding 8px 10px, resizable vertically, long lines wrap. It shows the command one option per line (a new line starts at each argument beginning with `-`); line breaks count as spaces, so the command reads the same as on one line. Buttons: キャンセル, OK (accent); OK writes the command back on one line to the field it was opened from. Ctrl+Enter is OK.
- **GPU memory dialog**: shown when 起動 / ターミナル is pressed for a tool with `vram_gb` (every kind, terminal included) and the GPU's free memory is below it. Title GPU メモリが足りない可能性があります, body 「{name} は約 {need} GB を使います。空きは {free} GB です。」, then the running tools with their GPU memory. Buttons: キャンセル, そのまま起動, 停止して起動 (accent, only when something runs).
- **Remove dialog**: title 「{name} を一覧から削除しますか？」, body ツールのファイルは削除されません。, buttons キャンセル, 削除 (accent).
- **Status dot**: 8px. idle = `--border`, starting = `--warn` with a 1.2s opacity pulse, running = `--ok`, error = `--danger`, stopping = `--danger` with a 0.8s opacity pulse plus a ring that grows to 6px and fades (box-shadow from `--danger` 55% to transparent).
- **Stopping** (from the moment 停止 is pressed until the server reports the tool down, at most 20s): the dot above, 停止中 in `--danger` 12px in the アドレス cell, 開く and 停止 disabled, name and sub line at 55% opacity.
- **VRAM meter** (sidebar bottom): GPU name 12px `--text-2`, 4px bar (`--panel-2` track, `--accent` fill, `--warn` above 85%), `1.7 / 10.0 GB` mono 12px.
- **Dialog**: `--panel`, radius 10px, width min(640px, 100vw − 32px), padding 20px, backdrop `rgb(0 0 0 / .5)`, shadow `0 12px 32px rgb(0 0 0 / .3)`. Text buttons 32px; the confirming one is `--accent` filled.
- **Settings page** (shown in the content panel when 設定 is selected; the toolbar keeps the title, search hides): groups with a 13px/600 heading, 24px apart, max-width 720px, padding 8px 24px. Each setting is a row: label 13px on the left, control on the right, 44px min-height, 1px `--border` line below. Read-only facts (version, last check) use the same row with `--text-2` value text.
- **Select / text input**: height 32px, radius 6px, `--panel-2` fill, 1px `--border`, 13px. Select width 200px; text input 260px.
- **Switch**: 36×20 track, radius 10px, off = `--border`, on = `--accent`; 16px white knob. Paired with a visible label (the row label).
- **Update badge**: when a newer version exists, the 設定 nav item shows a 6px `--accent` dot in place of the count.
- **Focus**: 2px `--accent` outline, offset 2px, on every interactive element.
- **Text selection**: off for UI chrome (names, nav, headers, buttons). On only for addresses, error messages, logs and dialog body text.

## 5. Layout

- Spacing scale: 4 / 6 / 8 / 12 / 16 / 20 / 24 px.
- Window: `--backdrop`, grid `[sidebar 220px] [content 1fr]`, gap 8px, padding 8px, full height. The content panel scrolls inside; the toolbar and table header stay put.
- Sidebar: app name (14px/600) at the top, nav list (すべて, 実行中, divider, categories that have tools), then pinned to the bottom: 設定 nav item, VRAM meter.
- Theme: `data-theme="light|dark"` on `<html>` selects the token set. "System" resolves through `prefers-color-scheme` in script. The last resolved theme is cached locally so the first paint matches.
- Language: every UI string comes from one string table per language (ja, en). `<html lang>` follows the setting.
- Content uses the full width; no max-width.
- Search filters the current view by name, description and category name.

## 6. Depth

- Panels: border only. Menus and dialogs: the shadows listed above. Nothing else has a shadow.

## 7. Do / Don't

- Do keep labels to verbs and nouns the OS uses: 起動, 停止, 開く, ターミナル, ログ, フォルダー. One word, one meaning.
- Do show real state and facts (running, address, GPU memory). Leave a cell empty when there is nothing to say.
- Don't add usage hints, onboarding copy, emoji or decorative icons. Nav icons stand for the category itself.
- Don't color categories; color is for state and the open action only.
- Don't animate anything except the starting pulse and the stopping pulse and ring.

## 8. Responsive

- Under 1100px: hide the カテゴリ and GPU columns.
- 641–899px: the sidebar becomes a 52px icon rail (nav icons only, 40×32 items, centered; app name, labels, counts and VRAM meter hidden; the update badge sits on the 設定 icon's top right). Labels stay available as tooltips.
- 641–759px: also hide the アドレス column (the address stays reachable through 開く).
- Keep the name column at least ~140px at every width down to the 720px minimum window width.
- Under 640px, the tool form becomes one column (label above control).
- Under 640px: the sidebar becomes a top panel with the nav in a horizontal scroll row and the 設定 icon on the right of the app name (VRAM meter hidden); 種類 and アドレス columns hide (the address stays reachable through 開く); buttons grow to 34px height.

## 9. Prompt guide

"A dark desktop-app tool manager: two rounded panels on a near-black backdrop, a sidebar with icon + label nav where the selected item is outlined, a toolbar with title, refresh and a wide search field, and a borderless table with a muted header row. Each row: status dot, name with a muted sub line, small fact columns, then a light neutral 起動 button, a blue 開く when running, and a … menu. Segoe UI, 13px base, mono only for addresses."
