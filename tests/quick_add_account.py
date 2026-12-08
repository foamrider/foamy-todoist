"""Quick Add from a real Small or Wide panel, using the shipped helper and two synthetic accounts."""

import json
import os
import secrets
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

plugin = Path(__file__).resolve().parents[1]
kit = Path(os.environ.get("FOAMY_KIT") or Path.home() / "GitHub/Personal/foamy-kit")
sys.path.insert(0, str(kit / "preview"))
import harness  # noqa: E402

SCENE = """
import QtQuick
import Quickshell
import Quickshell.Io
import "harness"
import "plugin" as Plugin

ShellRoot {
  id: scene
  readonly property var store: Plugin.TodoStore
  readonly property var view: panel.popup.bodyItem
  readonly property string mode: Quickshell.env("STARTUP")
  readonly property bool wide: Quickshell.env("WIDTH") === "wide"
  FoamyWait { id: wait }
  MockBar { id: mockBar }
  FloatingWindow {
    implicitWidth: 1920; implicitHeight: 1080
    ScreenSim {}
    Plugin.Panel {
      id: panel; x: 1400; y: 4; bar: mockBar; moduleName: "foamy.todoist"
      settings: ({panelWidth: Quickshell.env("WIDTH"), openOn: "last", afterAdd: "keep"})
    }
  }
  function check(ok, message) {
    if (!ok) { console.log("FOAMY FAIL", message); Qt.quit(); }
    return ok;
  }
  function until(condition, label, next) {
    wait.waitFor(condition, 5000, function(ok) { if (check(ok, label)) next(); });
  }
  function send(text) {
    panel.openToAdd();
    view.field.text = text;
    view.submit(false);
  }
  function startup() {
    if (!check(view.wide === wide && !store.loaded, "requested layout before first snapshot")) return;
    panel.openToAdd();
    view.textKey("a", Qt.NoModifier);
    if (!check(view.fieldOpen === (mode === "verified"), "only a verified credential can start a draft")) return;
    if (mode === "verified") {
      view.field.text = "A private draft";
      view.startSearch();
      panel.close();
      panel.open();
      until(function() { return view.adding && view.field.text === "A private draft"; },
            "same verified account restored its parked draft", function() {
              const editor = view.field.editorItem;
              if (wide) {
                editor.text = "";
                editor.insert(0, "A private draft");
                editor.undo();
                if (!check(editor.canRedo && editor.text === "", "empty local draft retains ordinary Redo")) return;
              } else {
                editor.selectAll();
                editor.remove(0, editor.length);
                if (!check(editor.canUndo && editor.text === "", "empty local draft retains ordinary Undo")) return;
              }
              switchAccount();
            });
    } else {
      store.loadDescription("shared");
      if (!check(store.description.state === "error" && store.description.error === "Refresh Todoist before changing tasks.",
                 "a description read without an owner is refused before dispatch")) return;
      view.textKey("/", Qt.NoModifier);
      view.searchLabel("A label");
      view.addQuery();
      if (!check(!view.fieldOpen && view.field.text === "", "no ownerless query can become a draft")) return;
      panel.close();
      panel.openToAdd();
      until(function() { return view.active && !panel.addOnOpen; }, "IPC add opened panel", function() {
        if (check(!view.fieldOpen, "IPC could not restore or edit an ownerless draft")) switchAccount();
      });
    }
  }
  function project() {
    view.setView("project", "work");
    panel.close();
    panel.open();
    until(function() { return view.active && view.view === "project" && view.projectId === "work"; },
          "ordinary reopen remembered the selected project", function() {
      send("A project task");
      until(function() { return !store.busy && !!store.model.byId.created; }, "A task created", function() {
        view.openAdd();
        view.field.text = "A retained draft";
        store.sync();
        until(function() { return !store.busy && !store.model.projects.work; }, "project removed", function() {
          view.submit(false);
          if (!check(!store.adding && !!view.addError && view.field.text === "A retained draft",
                     "removed project refused before enqueue and kept draft")) return;
          view.setView("inbox");
          view.submit(false);
          until(function() { return !store.busy && view.field.text === ""; }, "recovered in chosen Inbox", staleAdd);
        });
      });
    });
  }
  function staleAdd() {
    const before = store.model.tasks.map(task => task.id);
    const lastRefresh = store.syncedAt;
    if (!check(before.length >= 2 && !!store.model.byId.created, "preexisting tasks loaded")) return;
    store.move("older", "2027-03-11");
    store.flushCompletions();
    until(function() { return !store.busy && store.unconfirmed.older; }, "unanswered move needs a fresh date", function() {
      send("A confirmed task");
      until(function() { return !store.busy && !store.addPending; }, "stale add settled", function() {
        if (!check(store.addErrorKind === "added" && !!store.addError && view.field.text === "", "creation acknowledged with warning")) return;
        const ids = store.model.tasks.map(task => task.id);
        if (!check(JSON.stringify(ids) === JSON.stringify(before.concat(["ack"])) &&
                   store.model.byId.ack.content === "A confirmed task" && store.syncedAt === lastRefresh,
                   "confirmed row appended once, previous order and refresh time preserved")) return;
        if (!check(store.unconfirmed.older && !store.canMove("older"), "acknowledged add kept the earlier move unconfirmed")) return;
        view.setView("project", "shared");
        switchAccount();
      });
    });
  }
  function switchAccount() { other.stdinEnabled = true; other.running = true; }
  Process {
    id: other
    command: scene.store.helperCommand(["token-set"])
    onStarted: { write(JSON.stringify({token: Quickshell.env("SECOND_TEST_TOKEN")})); stdinEnabled = false; }
    onExited: function(code) {
      if (!scene.check(code === 0, "independent helper switched to B")) return;
      scene.store.sync();
      scene.until(function() { return !scene.store.busy; }, "sync settled", function() {
        if (scene.store.accountErrorCode === "ACCOUNT_CHANGED") scene.store.retry();
        scene.until(function() { return scene.store.accountId === "B" && scene.store.loaded && !scene.store.busy; },
                    "B loaded", function() {
          scene.view.leaveSearch(true, false);
          scene.view.submit(false);
          if (!scene.check(!scene.store.adding && !scene.view.fieldOpen && !scene.view.field.text,
                           "no earlier draft could be submitted under B")) return;
          if (!scene.check(scene.view.view !== "project" && !scene.view.projectId && !scene.store.lastProject &&
                           scene.store.lastView !== "project", "B has no active or remembered project from A")) return;
          scene.view.openAdd();
          const editor = scene.view.field.editorItem;
          if (!scene.check(!editor.canUndo && !editor.canRedo, "new account starts with empty Undo and Redo history")) return;
          scene.send("B ordinary task");
          scene.until(function() { return !scene.store.busy && !!scene.store.model.byId.created; }, "B task created",
                      function() { console.log("FOAMY DONE"); Qt.quit(); });
        });
      });
    }
  }
  Component.onCompleted: {
    until(function() { return store.signedIn && !store.busy && (mode === "project" ? store.loaded : !!store.error); },
          "startup status and first refresh settled", function() {
      panel.open();
      until(function() { return view && view.active && !store.busy; }, "panel opened",
            mode === "project" ? project : startup);
    });
  }
}
"""


class Todoist:
    def __init__(self, mode):
        self.tokens = {secrets.token_hex(20): owner for owner in ("A", "B")}
        self.mode = mode
        self.tasks = {}
        self.created = []
        self.moves = []
        self.full_reads = []
        self.fail_refresh = False

    def __call__(self, environ, start_response):
        owner = self.tokens[environ["HTTP_AUTHORIZATION"].removeprefix("Bearer ")]
        body = environ["wsgi.input"].read(int(environ["CONTENT_LENGTH"]))
        status = "200 OK"
        if environ["PATH_INFO"] == "/tasks/quick":
            text = json.loads(body)["text"]
            self.created.append((owner, text))
            task_id = "ack" if text == "A confirmed task" else "created"
            self.tasks[owner] = {"id": task_id, "content": text, "project_id": "inbox"}
            reply = self.tasks[owner]
        else:
            assert environ["PATH_INFO"] == "/sync"
            fields = parse_qs(body.decode())
            commands = json.loads(fields.get("commands", ["[]"])[0])
            if fields["sync_token"] == ["*"] and "items" in json.loads(fields["resource_types"][0]):
                self.full_reads.append((owner, commands))
            if any(cmd["type"] == "item_update" and cmd["args"]["id"] == "older" for cmd in commands):
                self.fail_refresh = True
            if owner == "A" and (self.mode != "project" or self.fail_refresh):
                status, reply = "503 Unavailable", {}
            else:
                reply = self.snapshot(owner, commands)
        start_response(status, [("Content-Type", "application/json")])
        return [json.dumps(reply).encode()]

    def snapshot(self, owner, commands):
        for command in commands:
            if command["type"] == "item_move":
                project_id = command["args"]["project_id"]
                self.moves.append((owner, project_id))
                self.tasks[owner]["project_id"] = project_id
        # A later refresh removes the selected project after the first add finished.
        removed = owner in self.tasks and not commands
        items = [self.tasks[owner]] if owner in self.tasks else []
        if self.mode == "project" and owner == "A":
            items.append({"id": "older", "content": "An existing task", "project_id": "inbox"})
        return {
            "user": {"id": owner, "inbox_project_id": "inbox"},
            "sync_token": owner + "-sync",
            "projects": [
                {"id": "inbox", "name": "Inbox", "inbox_project": True},
                {"id": "work", "name": "Work", "is_deleted": removed},
                {"id": "shared", "name": "Shared " + owner},
            ],
            "items": items,
            "sync_status": {cmd["uuid"]: "ok" for cmd in commands},
        }


def exercise(mode, width):
    todoist = Todoist(mode)
    vault = (plugin / "native/tests/fake-secret-tool.sh").read_text()
    with make_server("127.0.0.1", 0, todoist) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with harness.Run(
                harness.test_host(), SCENE, plugin=plugin, language="en", fakebin={"secret-tool": vault}
            ) as run:
                first, second = todoist.tokens
                (run.base / "bin/item").write_text(first if mode == "legacy" else f"v1\nA\n{first}")
                run.env.update(
                    WIDTH=width,
                    STARTUP=mode,
                    SECOND_TEST_TOKEN=second,
                    FOAMY_TODOIST_BASE_URL=f"http://127.0.0.1:{server.server_port}",
                )
                run.run(timeout=40)
                assert run.ok and not run.host_commands(), f"{width} {mode}: {run.log}"
        finally:
            server.shutdown()
            thread.join()
    expected = (
        [("A", "A project task"), ("A", "A retained draft"), ("A", "A confirmed task")] if mode == "project" else []
    )
    assert todoist.created == [*expected, ("B", "B ordinary task")], todoist.created
    assert todoist.moves == ([("A", "work")] if mode == "project" else []), todoist.moves
    assert ("A", []) in todoist.full_reads, "startup did not attempt a read-only full sync"
    print(f"PASS: {width} {mode}; created {todoist.created}, moved {todoist.moves}")


if __name__ == "__main__":
    for size in ("standard", "wide"):
        for startup in ("legacy", "verified"):
            exercise(startup, size)
    exercise("project", "wide")
