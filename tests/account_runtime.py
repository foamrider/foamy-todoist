"""Exercise account switches and recovery in the real panel with a private keyring."""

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
  property bool refreshFirst: false
  FoamyWait { id: wait }
  MockBar { id: mockBar }
  FloatingWindow {
    implicitWidth: 1920; implicitHeight: 1080
    ScreenSim {}
    Plugin.Panel { id: panel; x: 1400; y: 4; bar: mockBar; moduleName: "foamy.todoist" }
  }

  function check(ok, message) {
    if (!ok) { console.log("FOAMY FAIL", message); Qt.quit(); }
    return ok;
  }
  function until(condition, label, next) {
    wait.waitFor(condition, 5000, function(ok) { if (check(ok, label)) next(); });
  }
  function stageChange() {
    view.openTask("shared", false);
    until(function() { return view.pageShown && store.description.state === "ready" && !store.busy; }, "open shared task", function() {
      view.editor.contentField.text = "Draft belonging to the first account";
      const dueEditor = view.editor.inputOf("due").editorItem;
      dueEditor.insert(0, "2027-01-03");
      dueEditor.undo();
      if (!check(dueEditor.text === "" && dueEditor.canRedo, "empty task date has same-account Redo")) return;
      store.complete("shared");
      if (!check(store.struck.shared && view.editor.dirty("content"), "draft and Undo both open")) return;
      // Drive expiry explicitly so a slow fixture can't send before token-set.
      store.undoWindow.stop();
      otherClient.stdinEnabled = true;
      otherClient.running = true;
    });
  }
  Process {
    id: otherClient
    command: scene.store.helperCommand(["token-set"])
    onStarted: {
      const key = scene.refreshFirst ? "FIRST_TEST_TOKEN" : "SECOND_TEST_TOKEN";
      write(JSON.stringify({token: Quickshell.env(key)}));
      stdinEnabled = false;
    }
    onExited: function(code) {
      if (!scene.check(code === 0, "second client switched accounts")) return;
      if (scene.refreshFirst) scene.store.sync(); else scene.store.flushCompletions();
      scene.until(function() { return scene.store.accountErrorCode === "ACCOUNT_CHANGED" && !scene.store.busy; }, "account switch reported", function() {
        if (!scene.check(!scene.view.pageShown && !scene.store.pending && !scene.store.loaded &&
                         scene.store.accountError.indexOf("Retry") >= 0, "old page and Undo cleared with a recovery action")) return;
        scene.view.goTo(scene.view.firstRowStop);
        scene.view.activate(true);
        const owner = scene.refreshFirst ? "A" : "B";
        scene.until(function() { return scene.store.loaded && scene.store.user.id === owner && !scene.store.busy; }, "new shared task loaded", function() {
          scene.view.openTask("shared", false);
          if (!scene.check(scene.view.editor.contentField.text === "Shared " + owner, "editor reopened without the previous draft")) return;
          const dueEditor = scene.view.editor.inputOf("due").editorItem;
          if (!scene.check(!dueEditor.canUndo && !dueEditor.canRedo, "new account task date has no old edit history")) return;
          scene.view.closeTask();
          if (scene.refreshFirst) { console.log("FOAMY DONE account ownership"); Qt.quit(); return; }
          scene.store.complete("shared");
          scene.store.flushCompletions();
          scene.until(function() { return !scene.store.busy && !scene.store.model.byId.shared; }, "same-account completion accepted", function() {
            scene.refreshFirst = true;
            // A recurring shared task is open again on the next refresh.
            scene.store.sync();
            scene.until(function() { return !scene.store.busy && !!scene.store.model.byId.shared; }, "next occurrence loaded", scene.stageChange);
          });
        });
      });
    }
  }
  Process {
    id: vault
    property bool unlock: false
    command: ["test-vault", unlock ? "unlock" : "lock"]
    onExited: function(code) {
      if (!scene.check(code === 0, "fake vault transition and cache state")) return;
      if (!unlock) {
        scene.store.signOut();
        scene.until(function() { return scene.store.accountErrorCode === "KEYRING_LOCKED" && !scene.store.busy; },
                   "locked sign-out reported", function() { vault.unlock = true; vault.running = true; });
        return;
      }
      scene.view.goTo(scene.view.firstRowStop);
      scene.view.activate(true);
      scene.until(function() { return !scene.store.busy && (scene.store.loaded || scene.store.accountErrorCode === "ACCOUNT_CHANGED"); },
                 "one Retry settled", function() {
        if (!scene.check(scene.store.loaded && scene.store.accountId === "A" && scene.store.model.byId.shared &&
                         !scene.store.accountErrorCode, "one Retry must reload A: " + scene.store.accountErrorCode)) return;
        console.log("FOAMY DONE locked sign-out recovery");
        Qt.quit();
      });
    }
  }
  Component.onCompleted: {
    until(function() { return store.loaded && !store.busy; }, "first account loaded", function() {
      panel.open();
      until(function() { return view && view.active; }, "panel opened", function() {
        if (Quickshell.env("TEST_LOCKED_SIGN_OUT") === "1") vault.running = true;
        else stageChange();
      });
    });
  }
}
"""


def main():
    # Ephemeral test credentials only. Record operations by user ID, never the bearer header.
    tokens = {secrets.token_hex(20): owner for owner in ("A", "B")}
    writes = []

    def todoist(environ, start_response):
        owner = tokens.get(environ["HTTP_AUTHORIZATION"].removeprefix("Bearer "))
        assert owner, "unexpected fixture credential"
        if environ["REQUEST_METHOD"] == "GET":
            assert environ["PATH_INFO"] == "/tasks/shared"
            reply = {"id": "shared", "description": "Description " + owner}
        else:
            assert environ["REQUEST_METHOD"] == "POST" and environ["PATH_INFO"] == "/sync"
            fields = parse_qs(environ["wsgi.input"].read(int(environ["CONTENT_LENGTH"])).decode())
            commands = json.loads(fields.get("commands", ["[]"])[0])
            writes.extend((owner, c["type"], c["args"]["id"]) for c in commands)
            reply = {
                "user": {"id": owner, "full_name": owner, "inbox_project_id": "inbox"},
                "sync_token": owner + "-sync",
                "projects": [{"id": "inbox", "name": "Inbox", "inbox_project": True}],
                "items": [
                    {"id": "shared", "content": "Shared " + owner, "project_id": "inbox", "checked": bool(commands)}
                ],
                "sync_status": {cmd["uuid"]: "ok" for cmd in commands},
            }
        start_response("200 OK", [("Content-Type", "application/json")])
        return [json.dumps(reply).encode()]

    with make_server("127.0.0.1", 0, todoist) as server:
        serve = threading.Thread(target=server.serve_forever, daemon=True)
        serve.start()
        fake_vault = (plugin / "native/tests/fake-secret-tool.sh").read_text()
        # Only the private fake vault can lock. Check the cache at both boundaries.
        vault_control = """#!/bin/sh
set -eu
cache="$XDG_CACHE_HOME/foamy-todoist/cache.json"
lock="$(dirname "$0")/locked"
case "$1" in
  lock) test -f "$cache" && touch "$lock" ;;
  unlock) test ! -e "$cache" && rm "$lock" ;;
  *) exit 1 ;;
esac
"""
        fixtures = {"secret-tool": fake_vault, "test-vault": vault_control}
        try:
            for locked_sign_out in (False, True):
                with harness.Run(harness.test_host(), SCENE, plugin=plugin, language="en", fakebin=fixtures) as run:
                    first, second = tokens
                    (run.base / "bin/item").write_text(first)
                    run.env.update(
                        FOAMY_TODOIST_BASE_URL=f"http://127.0.0.1:{server.server_port}",
                        FIRST_TEST_TOKEN=first,
                        SECOND_TEST_TOKEN=second,
                        TEST_LOCKED_SIGN_OUT="1" if locked_sign_out else "0",
                    )
                    run.run(timeout=40)
                    if not run.ok or run.host_commands():
                        raise SystemExit(run.log)
                    assert writes == ([] if locked_sign_out else [("B", "item_close", "shared")]), writes
                    writes.clear()
        finally:
            server.shutdown()
            serve.join()
    print("PASS: shared task ownership and recovery from a locked sign-out with one Retry")


if __name__ == "__main__":
    main()
