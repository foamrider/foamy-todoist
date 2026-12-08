"""Run the real plugin, store and UI in foamy-kit's isolated offscreen shell.

The helper is a stand-in (TodoStore.helperCommand): a shell script that logs
each call with its standard input to $FOAMY_OUT/calls.log and answers with
$FOAMY_OUT/reply-<command>.json (after $FOAMY_OUT/slow-<command> seconds;
with $FOAMY_OUT/exit-<command> as its exit status instead, when that file
is not empty). While $FOAMY_OUT/hold-<command> is not empty and holds the
text it held when the call came, it holds its reply (the scene's shell.hold,
shell.pass and shell.release) and lists the hold in $FOAMY_OUT/held.log.
Nothing reaches Todoist or a keyring.

  python3 tests/runtime.py

The kit selects the configured test shell or the installed release.
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from runtime_flows import (
    account_sync,
    quick_add,
    task_editor,
    task_list,
    task_operations,
    task_pane,
    week_view,
    wide_panel,
)

plugin = Path(__file__).resolve().parents[1]
# FOAMY_KIT, else the sibling checkout, else the usual one.
kit = Path(
    os.environ.get("FOAMY_KIT")
    or next(
        (p for p in (plugin.parent / "foamy-kit", Path.home() / "GitHub/Personal/foamy-kit") if p.is_dir()),
        plugin.parent / "foamy-kit",
    )
)
sys.path.insert(0, str(kit / "preview"))
import harness  # noqa: E402
import hostenv  # noqa: E402

FAKE_HELPER = r"""
cmd=$1
out=$FOAMY_OUT
input=$(cat)
printf '%s %s\n' "$cmd" "$input" >>"$out/calls.log"
# A held reply waits for the scene to release it, at most 25 s (the store's
# own deadline is 30 s), so a run that never releases still ends. The hold
# file's text is a ticket: a new one (shell.pass) lets the call held now
# answer and holds the next one; an empty file lets every call answer. The
# store runs one call at a time, so the next one reads the new ticket.
if [ -s "$out/hold-$cmd" ]; then
  ticket=$(cat "$out/hold-$cmd")
  printf '%s\n' "$cmd" >>"$out/held.log"
  limit=$(($(date +%s) + 25))
  while [ -s "$out/hold-$cmd" ] && [ "$(cat "$out/hold-$cmd")" = "$ticket" ]; do
    if [ "$(date +%s)" -ge "$limit" ]; then
      printf '%s\n' "$cmd" >>"$out/hold-expired.log"
      exit 1
    fi
    sleep 0.05
  done
fi
if [ -s "$out/slow-$cmd" ]; then sleep "$(cat "$out/slow-$cmd")"; fi
if [ -s "$out/exit-$cmd" ]; then exit "$(cat "$out/exit-$cmd")"; fi
cat "$out/reply-$cmd.json"
"""

# Steps keep their numbers because restoring a draft revisits earlier steps.
# All flows run in one ShellRoot and share the store, panels and helper log.
FLOWS = (account_sync, task_list, quick_add, task_editor, wide_panel, task_pane, week_view, task_operations)

SHELL = (
    r"""
import QtQuick
import QtQuick.Controls as Controls
import QtTest
import Quickshell
import qs.Commons as Commons
import Quickshell.Io
import "harness"
import "plugin" as Plugin
import "plugin/kit" as Kit
import "plugin/preview/Fixtures.js" as Fixtures
import "plugin/Model.js" as Model
ShellRoot {
  id: shell
  property int step: 0
  property bool finished: false
  property int frames: 0
  property int drawTarget: 0
  property var entry: ({})
  property int callsBefore: 0
  // The store's wall clock: moved by setting `clock.at`, which (like a real
  // clock) notifies nothing, so only the store's own checks see it.
  property var clock: ({ at: new Date(2026, 10, 18, 12, 0, 0) })
  // switchPanel calls from the popup's view.
  property int switches: 0
  Connections {
    target: one ? one.popup.bodyItem : null
    ignoreUnknownSignals: true
    function onSwitchPanel() { shell.switches++; }
  }
  // Every launch the stand-in openers saw: their argv, the program by its name.
  FileView { id: openLog; path: shell.out + "/opened.log"; blockAllReads: true; printErrors: false }
  function opened() {
    openLog.reload();
    var text = openLog.text();
    return text ? text.split("\n").filter(function(line) { return line !== ""; }).map(function(line) { return line.split("\t"); }) : [];
  }
  // The bar instances; tests unload them to check nothing polls without one.
  property bool panelsAlive: true
  readonly property var one: oneLoader.item
  readonly property var two: twoLoader.item
  // Every add that settled: {request, ok, message}.
  property var settled: []
  readonly property string out: Quickshell.env("FOAMY_OUT")
  // A fixed Wednesday: Upcoming's groups depend on the weekday.
  readonly property string today: "2026-11-18"
  // A label as long as Todoist allows (60 characters).
  // One word with no break opportunity (no hyphens): the tooltip must still wrap it.
  readonly property string longLabel: "Alabelnamewithnobreakopportunitylongenoughtooverflowthechip"
  TestEvent { id: ev }
  FoamyWait { id: launchWait }
  FoamyWait { id: wait }
  // A fixture file, written and read back. A FileView skips a write of the
  // text it holds, and it may not have read a new path yet, so it reads the
  // file first. Quickshell's atomic write also fails now and then on this
  // host ("Atomic commit failed", about one run in five; the old file
  // stays). A fixture write is safe to repeat: at most three writes, else
  // the run fails.
  FileView { id: writer; blockAllReads: true; blockWrites: true; printErrors: false }
  function writeFile(path, text) {
    writer.path = path;
    for (var attempt = 0; ; attempt++) {
      writer.reload();
      if (writer.text() === text) return true;
      if (attempt === 3) return check(false, "could not write " + path + " (it holds " + JSON.stringify(writer.text()) + ")");
      if (attempt > 0) console.log("FOAMY NOTE write " + attempt + " of " + path + " did not land");
      writer.setText(text);
    }
  }
  function put(name, text) { shell.writeFile(shell.out + "/" + name, text); }
  // The Omarchy language picker's file (the kit's translations follow it).
  function pickLanguage(code) { shell.writeFile(Quickshell.env("OMARCHY_LANGUAGE_FILE"), code + "\n"); }
"""
    + "".join(flow.MEMBERS for flow in FLOWS)
    + r"""
  // The footer's hints as shown: each as its caps' text and its label.
  function footerHints(view) {
    var row = shell.find(view, "keyHints");
    if (!row.visible) return [];
    return row.hints.map(function(unused, i) {
      var hint = shell.find(row, "keyHint" + i);
      var caps = hint.children.filter(function(item) { return item.visible && item.hasOwnProperty("radius"); }).map(function(cap) { return cap.text; });
      return caps.concat([hint.label]).join(" ");
    });
  }
  FileView { id: callLog; path: shell.out + "/calls.log"; blockAllReads: true; printErrors: false }
  function calls(command) {
    callLog.reload();
    var text = callLog.text();
    var all = text ? text.split("\n").filter(function(line) { return line !== ""; }) : [];
    return command ? all.filter(function(line) { return line.split(" ")[0] === command; }) : all;
  }
  // Held replies of the stand-in helper: hold(command) makes its next
  // calls wait until release(command); held(command) is true once one of
  // them waits (held.log lists each hold as it starts). pass(command) lets
  // the call held now answer and holds the next one: held() turns true
  // again once that one waits.
  property var holdsAt: ({})
  property int tickets: 0
  FileView { id: holdLog; path: shell.out + "/held.log"; blockAllReads: true; printErrors: false }
  function holds(command) {
    holdLog.reload();
    var text = holdLog.text();
    return text ? text.split("\n").filter(function(line) { return line === command; }).length : 0;
  }
  function hold(command) {
    var at = Object.assign({}, shell.holdsAt);
    at[command] = shell.holds(command);
    shell.holdsAt = at;
    shell.put("hold-" + command, "1");
  }
  function held(command) { return shell.holds(command) > shell.holdsAt[command]; }
  function pass(command) {
    var at = Object.assign({}, shell.holdsAt);
    at[command] = shell.holds(command);
    shell.holdsAt = at;
    shell.tickets++;
    shell.put("hold-" + command, "ticket " + shell.tickets);
  }
  function release(command) { shell.put("hold-" + command, ""); }
  // The snapshot with some tasks' fields changed ({id: {field: value}}).
  function snapshotWith(changes, drop) {
    var reply = shell.snapshot(drop);
    reply.tasks = reply.tasks.map(function(task) { return changes[task.id] ? Object.assign({}, task, changes[task.id]) : task; });
    return reply;
  }
  // The bar instance that leads (and owns IPC).
  function leader() {
    return one && one.member.isLeader ? one : two;
  }
  // Every text the editor shows (Text items that are visible and not
  // empty; the fields' own text is not a Text item), in tree order.
  function visibleTexts(item) {
    var out = [];
    var walk = function(at) {
      if (!at.visible) return;
      if (typeof at.text === "string" && at.elide !== undefined && at.lineCount !== undefined && at.text !== "" && at.opacity > 0) out.push(at.text);
      for (var child of at.children) walk(child);
    };
    walk(item);
    return out;
  }
  function snapshot(drop) {
    var reply = Fixtures.snapshot(shell.today);
    reply.tasks = reply.tasks.concat(Fixtures.upcomingExtras(shell.today));
    // Nobody else's tasks unless a step assigns one (they'd be hidden).
    reply.tasks = reply.tasks.map(function(task) { return Object.assign({}, task, { responsible_uid: null }); });
    reply.ok = true;
    reply.synced_at = new Date().toISOString();
    reply.tasks = reply.tasks.filter(function(task) { return (drop || []).indexOf(task.id) < 0; });
    return reply;
  }
  // The first held call of `command` answers while the next one waits:
  // then(ok) once that next call is held. The store starts it only after
  // it has handled the first reply. ok is false when that took over 15 s.
  function passFirst(command, then) {
    wait.waitFor(function() { return shell.held(command); }, 15000, function(held) {
      if (!check(held, "a " + command + " call is held")) return;
      shell.pass(command);
      wait.waitFor(function() { return shell.held(command); }, 15000, then);
    });
  }
  // A paste the field (which has the keys) refuses, as the kit refuses a
  // clipboard of more than 16 KiB (the stand-in's "large"): Ctrl+V changes
  // nothing, and line(), the error line that belongs to the field, says
  // why in the panel's words; retry(), when given, is that line's Retry,
  // which a refused paste doesn't offer. Then the clipboard reads "folder"
  // again and done().
  function refusedPaste(name, field, line, retry, done) {
    var clipboard = Quickshell.env("TEST_CLIPBOARD_STATE");
    if (!shell.writeFile(clipboard, "large")) return;
    var before = field.text;
    ev.keyClick(Qt.Key_V, Qt.ControlModifier, -1);
    if (!check(field.pasteRunning, name + ": Ctrl+V started a paste")) return;
    wait.waitFor(function() { return !field.pasteRunning; }, 15000, function(ended) {
      var shown = line();
      var why = Kit.FoamyI18n.t("Clipboard text is too large or contains invalid characters.");
      var offered = retry ? retry().visible : false;
      if (!check(ended && field.text === before && shown.visible && shown.text === why && !offered, name + ": a refused paste changes nothing and its line says why, without Retry (" + JSON.stringify([ended, field.pasteError, field.text === before, shown.visible, shown.text, offered]) + ")")) return;
      if (!shell.writeFile(clipboard, "normal")) return;
      done();
    });
  }
  // Calls `then` once the first bar's popup is hidden, so that the next
  // open() opens it again instead of finding it still on its way out.
  function afterClose(then) {
    wait.waitFor(function() { return !one.popup.visible; }, 5000, function(ok) { if (check(ok, "the popup closed")) then(); });
  }
  // An item's tooltip (a popup: in its data, not its children).
  function tipOf(item, name) {
    for (var i = 0; i < item.data.length; i++)
      if (item.data[i].objectName === name) return item.data[i];
    return null;
  }
  // Calls `then` once `item`'s window has drawn a frame (layouts done).
  function afterFrame(item, then) {
    var window = item.Window.window;
    var fired = false;
    var fire = function() {
      if (fired) return;
      fired = true;
      window.frameSwapped.disconnect(fire);
      then();
    };
    window.frameSwapped.connect(fire);
    window.update();
  }
  function check(ok, message) {
    if (!ok && !shell.finished) { shell.finished = true; console.log("FOAMY FAIL " + message); Qt.quit(); }
    return ok;
  }
  // Every visible item under `item` named `name`.
  function findAll(item, name) {
    var out = [];
    var walk = function(at) {
      if (!at.visible) return;
      if (at.objectName === name) out.push(at);
      for (var child of at.children) walk(child);
    };
    if (item) walk(item);
    return out;
  }
  function find(item, name) {
    if (!item) return null;
    if (item.objectName === name) return item;
    for (var child of item.children) { var hit = find(child, name); if (hit) return hit; }
    return null;
  }
  // The built header rows of the list (between groups).
  function builtHeaders(view) {
    return view.list.contentItem.children.filter(function(item) { return item.hasOwnProperty("entry") && item.visible && item.entry.kind === "header"; });
  }
  // The task rows the list has built, and those with the cursor.
  function builtRows(view) {
    return view.list.contentItem.children.filter(function(item) { return item.hasOwnProperty("entry") && item.visible && item.isTask; });
  }
  function highlighted(view) {
    return shell.builtRows(view).filter(function(row) { return row.hasCursor; });
  }
  FloatingWindow {
    implicitWidth: 1920; implicitHeight: 1080
    ScreenSim { }
    Item {
      id: frameProbe
      Connections {
        target: frameProbe.Window.window
        function onFrameSwapped() {
          shell.frames++;
          if (shell.frames < shell.drawTarget) frameProbe.Window.window.update();
        }
      }
    }
    Loader {
      id: oneLoader
      active: shell.panelsAlive
      x: 1400; y: 4; width: 60; height: 26
      sourceComponent: Plugin.Panel { settings: shell.entry }
      onLoaded: { item.bar = bar; item.moduleName = "foamy.todoist"; }
    }
    Loader {
      id: twoLoader
      active: shell.panelsAlive
      x: 1470; y: 4; width: 60; height: 26
      sourceComponent: Plugin.Panel { settings: shell.entry }
      onLoaded: { item.bar = bar; item.moduleName = "foamy.todoist"; }
    }
    // A row on its own, to give it one entry after another (as a reused
    // delegate gets them). In the window, away from the bars' popups, so
    // the pointer can hover it.
    Plugin.TaskRow {
      id: probeRow
      x: 0; y: 1000
      width: 400
      height: 42
      entry: shell.probeEntry({})
    }
  }
  function probeEntry(extra) {
    return Object.assign({ kind: "task", key: "task:p", id: "p", text: "Gjøre ting", priority: 1, priorityRole: "muted", depth: 0,
      dueDay: "", dueTime: "", dateKind: "", overdue: false, recurring: false, showProject: false, projectName: "", projectRole: "muted",
      labels: [], struck: false, unconfirmed: false, assignee: "", detail: false }, extra);
  }
  MockBar {
    id: bar
    onSavedChanged: if (saved.length) shell.entry = saved[saved.length - 1].settings
  }
  Component.onCompleted: {
    var store = Plugin.TodoStore;
    store.helperCommand = function(args) {
      return ["timeout", "--kill-after=2s", "30s", "sh", "-c", Quickshell.env("FAKE_HELPER"), "fake-helper"].concat(args);
    };
    store.now = function() { return new Date(shell.clock.at.getTime()); };
    store.updateToday();
    shell.advance();
  }
  Connections {
    target: Plugin.TodoStore
    function onAddFinished(request, ok, message) { shell.settled = shell.settled.concat([{ request: request, ok: ok, message: message }]); }
    function onDescriptionChanged() {
      var d = Plugin.TodoStore.description;
      if (d.state === "loading" && d.id === "t1" && shell.readAt === 0) shell.readAt = Date.now();
    }
  }
  function gate(n) {
    var store = Plugin.TodoStore;
    var view = one ? one.popup.bodyItem : null;
    switch (n) {
"""
    + "".join(flow.GATES for flow in FLOWS)
    + r"""
    }
    return null;
  }
  // Two frames, so layouts and deferred calls of the last step are done,
  // then the next step's gate, then the step.
  function advance() {
    if (shell.finished) return;
    if (!frameProbe.Window.window) {
      wait.waitFor(function() { return frameProbe.Window.window; }, 10000, function(ok) { if (check(ok, "the window exists")) shell.advance(); });
      return;
    }
    shell.drawTarget = shell.frames + 2;
    // Keys go to the active window (the panel's focus needs it).
    frameProbe.Window.window.requestActivate();
    frameProbe.Window.window.update();
    wait.waitFor(function() { return shell.frames >= shell.drawTarget; }, 10000, function(ok) {
      if (!check(ok, "step " + shell.step + ": frames were drawn")) return;
      var gate = shell.gate(shell.step) || [function() { return true; }, 0, ""];
      wait.waitFor(gate[0], gate[1], function(ready) {
        var store = Plugin.TodoStore;
        if (!check(ready, "step " + shell.step + ": " + gate[2] + ": not true after " + gate[1] + " ms (account " + store.account + ": " + store.accountError + "; error " + store.error + "; calls " + JSON.stringify(shell.calls()) + ")")) return;
        shell.run();
        shell.advance();
      });
    });
  }
  function run() {
    var store = Plugin.TodoStore;
    var view = one ? one.popup.bodyItem : null;
    var button = one ? one.children.find(function(item) { return item.objectName === "todoistButton"; }) : null;
    switch (shell.step++) {
"""
    + "".join(flow.STEPS for flow in FLOWS)
    + r"""
    }
  }
  function finishRun() {
    {
      one.close();
      shell.finished = true;
      console.log("FOAMY DONE runtime interactions passed"); Qt.quit();
    }
  }
}
"""
)

# Stands in for xdg-open and a custom open command: logs its name and argv
# (tab-separated), and fails with the status in $FOAMY_OUT/open-fail when
# that file isn't empty.
FAKE_OPENER = r"""#!/bin/sh
{ printf '%s' "${0##*/}"; printf '\t%s' "$@"; printf '\n'; } >>"$FOAMY_OUT/opened.log"
if [ -s "$FOAMY_OUT/open-fail" ]; then exit "$(cat "$FOAMY_OUT/open-fail")"; fi
exit 0
"""


def offscreen_copy(dest):
    """The plugin as the offscreen shell loads it: a copy without the helper
    and its build files."""
    shutil.copytree(
        plugin,
        dest,
        ignore=shutil.ignore_patterns(".git", "native", "rust", "bin", "target", "*.png", "THIRD_PARTY_NOTICES.md"),
    )
    return dest


# A fresh shell measures the default dropdowns before any other panel has loaded its fonts.
SETTINGS = r"""
import QtQuick
import Quickshell
import "harness"
import "plugin/preview" as Preview
ShellRoot {
  id: shell
  MockBar { id: bar }
  FloatingWindow {
    implicitWidth: 1920; implicitHeight: 1080
    ScreenSim { id: screen }
  }
  FoamyWait { id: wait }
  Component { id: scene; Preview.Preview {} }
  function label(item) {
    if (item.visible && item.text === "Tasks left today" && item.truncated !== undefined) return item;
    for (var child of item.children) {
      var found = label(child);
      if (found) return found;
    }
    return null;
  }
  function checkSize(preview, wide) {
    preview.previewState = wide ? "wide-settings" : "settings";
    wait.waitFor(function() {
      var view = preview.popup.bodyItem;
      return view && view.editingSettings && view.wide === wide && preview.popup.visible && label(view.settingsPage);
    }, 5000, function(ready) {
      if (!ready) { console.log("FOAMY FAIL no visible English bar count label in", preview.previewState); Qt.quit(); return; }
      var text = label(preview.popup.bodyItem.settingsPage);
      text.grabToImage(function() {
        if (text.truncated) console.log("FOAMY FAIL", preview.previewState, "clips Tasks left today");
        if (!wide) checkSize(preview, true);
        else { console.log("FOAMY DONE settings labels"); Qt.quit(); }
      });
    });
  }
  Component.onCompleted: checkSize(scene.createObject(screen.content, {bar: bar, anchorItem: screen.anchor}), false)
}
"""


def check_settings_labels(plugin_copy):
    labels = harness.Run(
        harness.test_host(), SETTINGS, plugin=plugin_copy, language="en", prefix="foamy-todoist-settings-"
    )
    try:
        labels.run(timeout=20)
        if not labels.ok or labels.host_commands():
            raise SystemExit(labels.log)
    finally:
        labels.cleanup()


copy = Path(tempfile.mkdtemp(prefix="foamy-todoist-runtime-plugin-"))
run = harness.Run(
    harness.test_host(),
    SHELL,
    plugin=offscreen_copy(copy / "plugin"),
    prefix="foamy-todoist-runtime-",
    fakebin={"xdg-open": FAKE_OPENER, "todoist-open": FAKE_OPENER},
)
try:
    check_settings_labels(copy / "plugin")
    (run.out / "reply-status.json").write_text(json.dumps({"ok": True, "state": "signed_out", "user": None}))
    run.env["FAKE_HELPER"] = FAKE_HELPER
    # One zone with an offset from UTC on every machine: the UTC due-date
    # check needs one, and local days then fall the same everywhere.
    run.env["TZ"] = "Europe/Oslo"
    # The kit's stand-in wl-paste: a paste reads "folder", never the real clipboard.
    run.env.update(hostenv.clipboard_fakes(run.base / "clipboard", env=run.env))
    run.run(timeout=200)
    expired = run.out / "hold-expired.log"
    if expired.exists():
        print("FAIL: the scene never released a held reply:", *expired.read_text().split(), sep="\n  ")
        print(run.log)
        sys.exit(1)
    refused = run.host_commands()
    if refused:
        print("FAIL: the plugin ran host commands:", *refused, sep="\n  ")
        sys.exit(1)
    # A binding loop is a layout that depends on itself (RTL's mirrored
    # anchors once made the list's width depend on its own x).
    loops = [line for line in run.log.splitlines() if "Binding loop" in line]
    if loops:
        print("FAIL: binding loops:", *loops, sep="\n  ")
        sys.exit(1)
    # FOAMY_TEST_VERBOSE=1 prints the shell's log on success too.
    print(run.log if not run.ok or os.environ.get("FOAMY_TEST_VERBOSE") else "PASS: real plugin runtime interactions")
    sys.exit(0 if run.ok else 1)
finally:
    run.cleanup()
    shutil.rmtree(copy, ignore_errors=True)
