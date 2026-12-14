# Foamy Todoist

An Omarchy bar plugin for Todoist: the tasks left today in the bar, and a
panel with your Inbox, Today, Upcoming and (in the Wide size) each of
your projects, with the icon you gave it in Todoist (else its #). Add tasks with Todoist's own Quick Add syntax,
complete them with a click or Space, and change a task's text, date,
deadline, project, priority, labels and description in the panel.

![Foamy Todoist: the Today view with the Inbox, Today and Upcoming tabs, overdue tasks, and + and Search in the band](preview.png)

The bar shows the Todoist mark and, in the bar's urgent colour, the number
of tasks left today (overdue plus due today), like Foamy Zendesk's count.
Nothing left today, or **Show in the bar: Icon only**, leaves just the mark;
signed out, the mark stands alone. The tooltip says how many are left and how
many of them are overdue. When a task you added was refused, or Todoist
gave no answer, and the panel didn't show why (it was closed, or on
Settings or a task's page), a dot in the bar's urgent colour sits on the
mark's corner (the button keeps its width) and the tooltip says so, until
the panel shows the add field with the text and why on any monitor.

## The panel

Small has tabs for Inbox, Today and Upcoming. Wide adds projects, the Week
board and a details pane. The popup uses Small when the screen cannot fit Wide.

- **Add** a task with **+** or `a`. The selected view supplies the default
  date or project. [Quick Add syntax](#quick-add-syntax) lists the overrides.
- **Search** with `/`. Open a result to edit its task. Use `Ctrl+O` to open
  the task in Todoist.
- **Complete** with the ring or Space. Move a task with `t` or the date
  picker: its field starts with the date in Todoist's words (type over
  them), or pick Today, Tomorrow, This weekend, Next week or No date, or a
  day in the month. Under the month, **Time** opens a dialog to set the
  task's time (× removes it), and **Repeat** a menu: every day, week (on
  its weekday), weekday, month (on its day) or year (on its date), from the
  task's date and time, or Custom… to type a rule. A date fixed to a time
  zone gets Custom… only: the presets' local words would make it floating.
  On a recurring task, the month rings the next dates its rule gives (common
  rules, in English or Norwegian; none for one the panel can't read), and a
  pick, a day, `t` or the Week view's ‹ › move this occurrence and the rule
  stays. Type a new rule in the field, or stop it repeating on the day the
  picker shows with Repeat's × (or Remove).
- **Undo** a completion or move within four seconds of the last change.
  Closing the panel sends pending changes immediately. A refused change
  restores the task and shows the reason. If Todoist might have received a
  request, the panel shows *Checking with Todoist* and refreshes before
  allowing another change to that task.
- **Edit** the title, description, date, deadline, project, priority or
  labels in the task details. Enter saves text (Ctrl+Enter in a description).
  Leaving the field also saves. Esc discards the current text edit. Use
  Todoist itself to edit descriptions over 16,384 characters or the labels
  on a task with more than 50 labels.

The footer shows when tasks last refreshed. A failed refresh keeps the
previous tasks and timestamp. When Todoist rate-limits the account, the
panel waits for the indicated time. If an account exceeds 20,000 open tasks,
2,000 projects or 5,000 sections, the panel marks the results as partial.

## Quick Add syntax

The text you add goes to Todoist's own Quick Add, which reads it the way the
Todoist apps do: `#Project`, `/Section`, `@label`, `p1` to `p4`, dates in
plain words in your account's language ("tomorrow 9am", "every Monday"),
`{deadline}`, `!reminder` (`!30m`), `+assignee` in a shared project, and
` // description` at the end. The view's date (today in Today, the day
the placeholder names in Upcoming) applies only when the text gives no date, and the
project's view moves the task there only when the text names no project: a
`#` at the start or after a space, followed by a non-space
(`Buy milk #Inbox` stays in the Inbox; `C#` and `email#1` don't count).

## Keyboard

One cursor for the keys and the pointer. Where the keys moved it, it has a
thin accent border; the selected task (the one the Wide pane shows) has an
accent tint and a bar at its start.

| Key | Where | Does |
|---|---|---|
| Alt+1, Alt+2, Alt+3 | anywhere, also while typing | Inbox, Today, Upcoming |
| 1, 2, 3 | the list | the same |
| ↓ | nothing selected | the first row |
| a | anywhere (signed in) | open the add field |
| Enter, Shift+Enter | the add field | add the task using the action shown in the footer |
| Enter | the search field | go to the results |
| ↓ | the field | the first row |
| Esc | the field | clear the text; when empty close the field (and leave search) |
| ↓ ↑, Enter or Tab, Esc | the suggestion list | pick, put it in, close the list (Enter on a word that already is the entry: add the task) |
| ↑ ↓ j k | the list | move; ↑ on the first row goes to the tabs (the rail), ↑ from there to ⋯, Search and + |
| Space | a row | complete (again, or on a moved row: undo) |
| Enter, e | a row | open the task in the editor (Wide: the caret in the details pane) |
| Ctrl+O | a row | open the task in Todoist |
| t | a row | move to tomorrow, keeping the time (a recurring task: this occurrence) |
| d | a row | the date picker: type a date, or ↓ to the quick picks and the month |
| ↑ ↓, ← → | the date picker's month | a week, a day; PgUp/PgDn or [ ] a month, t today, Enter picks, ↑ in the first week back to the picks |
| T | an Overdue row in Today | move all of Overdue to today, as **Move to today** |
| / | the list | search |
| ← → | the tabs | pick a view (Enter or Space shows it) |
| ↑ ↓, Enter | the rail (Wide) | pick a view or project; ← from the list goes to the rail |
| ↑ ↓ ← → | the Week view | move in a column, across columns |
| Ctrl+← Ctrl+→ | the Week view | move the task a day earlier or later (also the card's ‹ and › buttons) |
| Enter, Space | a value in the editor, or its project at the top | change it (a menu, or the date picker for Date and Deadline) |
| Esc | the editor's field | drop the change; with none, back to the list (the date field: close it) |
| Tab, Shift+Tab | the list (Wide) | into the details pane (the task's fields, or the overview's parts); with neither, the next or previous panel |
| Enter, Space | a part of the overview | what a click does |
| Esc | the overview | the keys back to the list |
| r, s | the list | refresh, Settings |
| Esc | the list | close (Wide: close the details pane first; in a list that clears the selection) |
| Tab, Shift+Tab | the list (Small), or an empty field | the next or previous panel (in a field with text: nothing) |

## Settings

Open them from the ⋯ menu (signed out: the gear in its place), with `s`,
or by right-clicking the bar icon.

The page has five sections: **Panel**, **Open command**, **Bar**,
**Refresh** and **Account** last; signed out, **Account** comes first.

- **Panel**:
  - **Size**: Small (default) or Wide (see "The panel"). A **Large** saved
    by an earlier version opens as Wide.
  - **Action on submit**: Keep input open, Close input (default), or Close panel.
  - **Open on**: Today, Inbox, Upcoming or Last view (kept until the shell
    restarts).
  - **Tasks assigned to others**: Hide (default) or Show. A task is someone
    else's when it is assigned to a person other than you (unassigned tasks
    are yours). Hidden, they stay out of Today, Upcoming, Week and the
    Inbox, the bar number and its tooltip, and the Inbox/Today/Upcoming
    counts (the line under the setting says so). A project view, search
    and the projects' counts in the rail always show every task.
- **Open command**: what opens Todoist links (the footer button, Ctrl+O on
  a task, **Open in Todoist**); the (i) beside the title explains it.
  Empty (**Browser (default)**) uses `xdg-open`. Otherwise, for example
  `omarchy-launch-or-focus-webapp Todoist {url}`: the command is split on
  spaces and run without a shell (quotes and pipes aren't supported),
  `{url}` is replaced with the link, and without it the link is added at
  the end. It must start with a command name or an absolute path, at most
  300 characters. It runs in its own session, so what it opens stays when
  the shell restarts. Only `https://app.todoist.com/` links are ever
  opened.
- **Bar**: **Show in the bar**: Tasks left today or Icon only.
- **Refresh**: **Refresh every**: 1 to 30 minutes (5 by default). The
  panel also refreshes when it opens and the data is older than 30
  seconds. After a failure the wait doubles, up to 30 minutes, and never
  ends before Todoist's own retry time when it asks to slow down.
- **Account**: signed out, the section says where the API token is in
  Todoist (Settings → Integrations → Developer; **Open Todoist settings**
  beside the field's label goes there); paste it in the field and press
  **Save token** beside it. The token is checked with Todoist before it is
  stored. Signed in, the page shows who, and **Sign out**, which asks
  first: "Sign out of Ada Lovelace?" with **Sign out** and, where the first
  button stood, **Cancel** (so a double-click doesn't sign you out; Cancel,
  Esc, leaving the page or closing the panel keep you signed in).
  While completions, moves, adds or changes haven't been sent to Todoist
  yet, the question says they will be lost. When the stored token can't
  be used (for example the keyring holds a value that isn't a token), the
  page shows why, the token field and **Sign out**. A stored token that
  Todoist refuses keeps the page signed in; the list says why. While the
  list has no tasks to show, it offers **Open settings** when Todoist
  refuses the token or the keyring holds a value that isn't one, and
  **Retry** for other failures, such as a locked keyring.

IPC (`omarchy-shell foamy.todoist <function>`): `toggle` (the panel),
`add` (opens the panel with the add field open and the caret in it) and
`refresh`. To open the panel or the add field with keys, bind them in
Hyprland, for example in `~/.config/hypr/bindings.conf` (pick your own
keys in place of `MODS` and `KEY`):

```ini
bindd = MODS, KEY, Todoist, exec, omarchy-shell foamy.todoist toggle
bindd = MODS SHIFT, KEY, Add a Todoist task, exec, omarchy-shell foamy.todoist add
```

## Privacy

- The API token lives in your keyring (Secret Service, through
  `secret-tool`, as "Foamy Todoist API token"). It is never written to a
  file, a log or the settings, and never passed on a command line.
- Task changes and description reads carry the account ID from the panel.
  The helper checks it against the verified ID stored with the token.
  For older raw tokens it checks the owner with Todoist before using the
  account cache or sending a task request. Only signing in or signing out
  changes your keyring. If another client switches accounts while Undo or
  the task editor is open, the panel clears the old session. Choose **Retry**
  to load the current account. Quick Add becomes available once the account
  is known. A verified token identifies the account even when
  its cache is missing. Switching accounts clears Quick Add drafts and the
  previous project selection. If the selected project disappears, choose
  another view to submit the draft.
- `$XDG_CACHE_HOME/foamy-todoist/cache.json` (else
  `~/.cache/foamy-todoist/`, owner-only) keeps the open tasks, projects,
  sections, your personal labels, the names and emails of the people you
  share projects with (for `+` suggestions), your name, email and Inbox id, and
  Todoist's sync token, so a refresh only fetches what changed. Signing out
  removes it. Descriptions are not kept: the editor reads the shown task's
  description from Todoist and holds only that one, in memory, while it
  shows the task.
- The only server contacted is `api.todoist.com`. Opening a task or view
  hands an `https://app.todoist.com/app/…` link to your browser.

## Languages

English and Norwegian (`i18n/en.json`, `i18n/no.json`), following the
shell's language. Dates, weekdays and months use the locale, and so does the
first day of the week in Upcoming. Every text the panel shows is a catalog
key, including the helper's errors; `tests/i18n.test.cjs` checks that both
catalogs cover everything, with matching placeholders and no unused entries.

## Install

Requires Omarchy 4.5 or 4.6.

```sh
omarchy plugin add https://github.com/foamrider/foamy-todoist.git --enable
```

To remove it, sign out first (that removes the token from the keyring and
the cache), then run `omarchy plugin remove foamy.todoist`.

## Verifying the helper binaries

`bin/x86_64/foamy-todoist-helper` and `bin/aarch64/foamy-todoist-helper`
are compiled from the Rust source in this repository: `native/`, the shared
crate in `kit/rust/`, the dependencies locked in `Cargo.lock` and the
toolchain pinned in `rust-toolchain.toml`, with the build tool in
`kit/native/`. The build is reproducible. `native/native.pin` records the
toolchain, a hash of every build input (`source`) and the SHA-256 of each
binary. [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) lists the
third-party code linked into the binaries (crates, the Rust standard
library, musl, LLVM's libunwind) with the license texts and copyright
notices it ships; the build writes it and the verification below
regenerates and compares it.

**CI.** The [Verify native helpers](https://github.com/foamrider/foamy-todoist/actions/workflows/verify-native.yml)
workflow rebuilds both binaries on a GitHub-hosted runner for every push,
compares them byte for byte with `bin/`, and attests the rebuilt files. To
check the committed files against that attestation (GitHub CLI):

```sh
gh attestation verify bin/x86_64/foamy-todoist-helper --repo foamrider/foamy-todoist \
  --signer-workflow foamrider/foamy-todoist/.github/workflows/verify-native.yml \
  --deny-self-hosted-runners
gh attestation verify bin/aarch64/foamy-todoist-helper --repo foamrider/foamy-todoist \
  --signer-workflow foamrider/foamy-todoist/.github/workflows/verify-native.yml \
  --deny-self-hosted-runners
```

Add `--source-digest <commit>` to require a particular commit.

**Yourself.** You need `rustup`, Python 3.11 or newer and `file`. From a
checkout of this repository at the commit you want to check:

```sh
rustup toolchain install "$(awk '$1 == "toolchain" { print $2 }' native/native.pin)" \
  --profile minimal --target x86_64-unknown-linux-musl,aarch64-unknown-linux-musl
kit/native/build-native.sh . --verify
```

It builds both binaries from scratch in `~/.cache/foamy-native/` (nothing is
written to the checkout), compares them byte for byte with `bin/`, checks
that the kit files are unmodified, that `native.pin` matches the source and
that `THIRD_PARTY_NOTICES.md` equals a fresh generation, and ends with
`verify OK (<binary>, <toolchain>, both arches reproducible)`.

## License

Licensed under [MIT](LICENSE). Omarchy and Lucide notices are in
[kit/LICENSE-OMARCHY](kit/LICENSE-OMARCHY) and [kit/LICENSE-LUCIDE](kit/LICENSE-LUCIDE).
Todoist is a trademark of Doist Inc.; this plugin is not affiliated with or
endorsed by Doist.

Provided **as is**, without warranty or guaranteed support. Use at your own risk.

## Validation

```sh
mise install            # once: the linters and node that mise.toml pins
tests/validate.sh       # kit-check, omarchy-plugin-validate, linters, formatters,
                        # the helper's tests and tests/suite.sh (node, i18n, runtime)
tests/validate.sh --ci  # what GitHub's runner can do: no Quickshell or Omarchy host
kit/native/build-native.sh . --test     # fmt, clippy, cargo test
kit/native/build-native.sh .            # rebuild bin/<arch>/ and native/native.pin
kit/native/build-native.sh . --verify   # byte-identical clean rebuild
python3 ../foamy-kit/preview/render.py . --out /tmp/foamy-todoist-preview   # add --theme light
```

The helper's tests run the real binary against a Todoist stand-in on
loopback (`FOAMY_TODOIST_BASE_URL`) and a fake `secret-tool`, in temporary
HOME and XDG directories. The runtime test loads the real panel and store
offscreen with a stand-in helper. Nothing touches a real account or keyring.
The previews and tests use the sample tasks in `preview/Fixtures.js`.

Shared components are copied from foamy-kit and pinned by `foamy-kit.lock`.
Change the kit source and sync; never edit its stamped copies here.
