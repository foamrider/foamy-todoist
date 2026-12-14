"""Undo, send and reconcile task operations, including a missing helper."""

MEMBERS = r"""
  // The apply calls made before the operations scene's snapshots.
  property int applyCalls: 0
  property double lastFresh: 0
  property int lateAdd: -1
  property int afterAdd: -1
  readonly property string truncatedText: "Showing part of your tasks: the account has more than this panel keeps"
  function operationSnapshot() {
    var states = Model.dict();
    Plugin.TodoStore.operations.forEach(function(op, id) { states[id] = op; });
    return JSON.stringify(states);
  }
"""

GATES = r"""
    case 20: return [function() { return store.model.truncated && !store.busy; }, 15000, "a truncated snapshot"];
    case 21: return [function() { return !!store.unconfirmed && store.unconfirmed.t2 === true && store.syncing && shell.held("sync"); }, 15000, "a failed completion is unconfirmed while the sync is held"];
    case 22: return [function() { return !store.busy && !store.unconfirmed.t2; }, 15000, "the sync after the failed completion"];
    case 119: return [function() { var v = one.popup.bodyItem; return one.size === "wide" && one.opened && v && v.active && v.size === "wide" && v.rows.length > 0; }, 40000, "Wide again, for the moves' edges"];
    case 120: return [function() { return !Model.has(store.movesSent, "t1") && shell.calls("sync").length > shell.callsBefore; }, 15000, "the failed move settled, a sync after it"];
    case 121: return [function() { return !store.busy && store.loaded; }, 15000, "the held sync answered"];
    case 122: return [function() { return shell.held("sync"); }, 15000, "both apply calls failed, the sync after them held"];
    case 123: return [function() { return !store.busy && !store.addPending; }, 15000, "the failed sync and acknowledged Quick Add"];
    case 124: return [function() { return !store.busy && shell.calls("sync").length > shell.callsBefore; }, 15000, "the fresh snapshot"];
    case 125: return [function() { return shell.held("sync"); }, 15000, "the sync that will find no helper, held"];
    case 126: return [function() { return store.account === "unavailable"; }, 15000, "the helper unavailable"];
"""

STEPS = r"""
    case 20:
      var cut = shell.find(view, "truncatedLine");
      if (!check(cut.visible && cut.text === shell.truncatedText, "the truncated line shows (" + cut.text + ")")) return;
      if (!check(!shell.find(view, "errorLine").visible, "it is not an error")) return;
      view.startSearch();
      view.field.text = "zzzz";
      view.query = "zzzz";
      if (!check(shell.find(view, "stateText").text === shell.truncatedText, "an empty search doesn't claim nothing matches (" + shell.find(view, "stateText").text + ")")) return;
      view.leaveSearch();
      // A completion whose apply call fails as a whole: unknown, so unconfirmed until a snapshot.
      shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
      shell.hold("sync");
      shell.put("reply-apply.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
      shell.callsBefore = shell.calls("sync").length;
      view.setView("today");
      store.complete("t2");
      store.flushCompletions();
      break;
    case 21:
      var row = view.rows.find(function(r) { return r.id === "t2"; });
      if (!check(row && row.unconfirmed, "t2 is shown, marked unconfirmed")) return;
      // It reads whole, not dimmed: the title in the secondary tone, a
      // plain 1 px ring, a refresh mark in the time's place that says why.
      var pendingRow = shell.builtRows(view).find(function(r) { return r.entry.id === "t2"; });
      var pendingSurface = shell.find(pendingRow, "taskSurface");
      var pendingTitle = shell.find(pendingRow, "taskText");
      var pendingRing = shell.find(pendingRow, "ringMark");
      var checking = shell.find(pendingRow, "taskChecking");
      if (!check(pendingRow.opacity === 1 && pendingSurface.opacity === 1 && shell.find(pendingRow, "taskDetail").opacity === 1, "the unconfirmed row isn't dimmed (" + [pendingRow.opacity, pendingSurface.opacity] + ")")) return;
      if (!check(shell.sameColor(pendingTitle.color, Kit.FoamyPalette.secondaryText) && shell.ringIs(pendingRing, 1, 0) === "", "its title in the secondary tone, a plain ring (" + pendingTitle.color + " vs " + Kit.FoamyPalette.secondaryText + ", " + shell.ringIs(pendingRing, 1, 0) + ")")) return;
      // It can't complete: no pointing hand over its ring.
      if (!check(shell.find(pendingRow, "ring").cursorShape === Qt.ArrowCursor, "the unconfirmed ring has the plain cursor (" + shell.find(pendingRow, "ring").cursorShape + ")")) return;
      var checkingTip = shell.tipOf(checking, "taskCheckingTip");
      var checkingEnd = checking.mapToItem(pendingSurface, 0, 0).x + checking.width;
      if (!check(checking.visible && checking.name === "refresh-cw" && checkingEnd <= pendingSurface.width && checking.mapToItem(pendingSurface, 0, 0).x > pendingTitle.mapToItem(pendingSurface, 0, 0).x + pendingTitle.width, "the refresh mark in the trailing slot")) return;
      ev.mouseMove(checking, checking.width / 2, checking.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      // The sync stays held (gate 22 waits for it) until this is done.
      wait.waitFor(function() { return checkingTip.visible; }, 5000, function(hovered) {
        if (!check(hovered && checkingTip.text === "Checking with Todoist…", "its tooltip says why (" + checkingTip.text + ")")) return;
        ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
        store.complete("t2");
        store.moveToTomorrow("t2");
        if (!check(!store.struck.t2 && store.queue.length === 0, "an unconfirmed task can't be completed or moved again")) return;
        shell.release("sync");
      });
      break;
    case 22:
      if (!check(shell.calls("sync").length === shell.callsBefore + 1, "a sync followed the failed completion")) return;
      // Rate limited: an add records Todoist's retry time.
      shell.put("reply-add.json", JSON.stringify({ ok: false, code: "RATE_LIMITED", error: "Todoist is limiting requests. Try again in %1 seconds.\u001f60", retry_after: 60 }));
      view.openAdd();
      view.field.text = "Rate me";
      view.submit(true);
      break;
    case 119:
      // The edges of a move. Saves fail here, so nothing changes Todoist's
      // side of the fixture.
      var wv = one.popup.bodyItem;
      var tomorrowDay = Model.addDays(shell.today, 1);
      shell.put("reply-apply.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
      wv.setView("today");
      wv.selectTask("t4");
      // A typed date still on its way: a move of the same task waits for it
      // when the undo window ends (built later from Todoist's new date).
      shell.hold("apply");
      wv.editor.openField("due");
      for (var td of " friday") ev.keyClickChar(td, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      store.move("t4", tomorrowDay);
      store.flushCompletions();
      if (!check(store.current && store.current.extra.update === "t4" && store.moves.t4 === tomorrowDay && !Model.has(store.movesSent, "t4") && store.undoWindow.running, "a move waits for the typed date on its way")) return;
      store.undo("t4");
      shell.release("apply");
      // A refused typed date, then Tomorrow from the Date menu: the pick
      // wins (the draft gave way), and the undo window waits while a menu
      // is open.
      wv.editor.setError("due", "Todoist answered HTTP 500.");
      wv.editor.openDateMenu(false);
      if (!check(wv.editor.datePicker.opened && store.holdingUndo, "the date picker open: the undo window waits")) return;
      wv.editor.datePicker.menu.activate(1);
      if (!check(store.moves.t4 === tomorrowDay && wv.editor.errorOf("due") === "" && wv.editor.dueLabel === "Tomorrow 14:00" && !store.holdingUndo && store.undoWindow.running, "the pick replaced the refused draft; the window runs again (" + wv.editor.dueLabel + ")")) return;
      store.undo("t4");
      // A moved Week card: Space completes it (it has no Undo to show).
      wv.setView("week");
      store.move("t2", tomorrowDay);
      wv.completeTask("t2");
      if (!check(store.struck.t2 && !Model.has(store.moves, "t2"), "Space on a moved Week card completes it")) return;
      store.undo("t2");
      wv.setView("today");
      wv.selectTask("t4");
      store.move("t4", tomorrowDay);
      store.move("t6", tomorrowDay);
      // A date typed for t4, and the pane changes task while the field
      // still has the keys: t4's save cancels t4's move only (it used to
      // cancel the newly shown task's).
      wv.editor.openField("due");
      for (var fd of " friday") ev.keyClickChar(fd, Qt.NoModifier, -1);
      wv.paneTask = "t6";
      if (!check(wv.paneTask === "t6" && !Model.has(store.moves, "t4") && store.moves.t6 === tomorrowDay, "a typed date cancels its own task's move, not the next one's (" + JSON.stringify(store.moves) + ")")) return;
      // Space on a moved row undoes the move, as Undo does.
      wv.completeTask("t6");
      if (!check(!Model.has(store.moves, "t6") && !Model.has(store.struck, "t6") && !store.pending, "Space on a moved row: the move undone, not completed")) return;
      // A task that leaves the snapshot in its undo window: nothing is sent
      // for it, and nothing stays waiting for a reply.
      store.move("t6", tomorrowDay);
      store.snapshot = shell.snapshot(["t6"]);
      store.flushCompletions();
      if (!check(!Model.has(store.movesSent, "t6") && !Model.has(store.moves, "t6"), "a move for a task that left: dropped (" + JSON.stringify(store.movesSent) + ")")) return;
      store.snapshot = shell.snapshot();
      // A move whose call fails as a whole: the row is back where it was,
      // the line says why, and a sync follows.
      store.error = "";
      shell.callsBefore = shell.calls("sync").length;
      // The sync after it is held, so the line still says why.
      shell.hold("sync");
      store.move("t1", shell.today);
      store.flushCompletions();
      if (!check(store.movesSent.t1 === shell.today, "a sent move shows until its reply")) return;
      break;
    case 120:
      var t1Row = one.popup.bodyItem.rows.find(function(r) { return r.id === "t1"; });
      if (!check(t1Row && !t1Row.moved && store.model.byId.t1.due.day !== shell.today && store.error === "Can't reach Todoist. Check your connection." && store.moveErrors.t1 === store.error, "a failed move: the row back, the reason on the line and for its editor, a sync (" + store.error + ")")) return;
      // Its editor says why under Date, without Retry (nothing to retry there).
      var failedView = one.popup.bodyItem;
      failedView.selectTask("t1");
      var dueLine = shell.find(shell.find(failedView.editor, "section-due"), "fieldErrorText");
      if (!check(dueLine.visible && dueLine.text === store.error && !shell.find(shell.find(failedView.editor, "section-due"), "fieldRetry").visible, "the editor's Date says why the move failed (" + dueLine.text + ")")) return;
      failedView.clearSelection();
      // The editor menu on one monitor and the row menu on the other share
      // the same pending move. Closing or unloading either leaves the other usable.
      two.open();
      var other = two.popup.ensureBody();
      other.openTask("t4", false);
      other.editor.openDateMenu(false);
      store.move("t2", Model.addDays(shell.today, 1));
      failedView.openDateMenu("t2", failedView.band, false);
      if (!check(other.editor.datePicker.opened && failedView.dateMenuItem.opened, "pickers open on both panels")) return;
      failedView.dateMenuItem.close();
      if (!check(!store.undoWindow.running && store.pending, "closing the row menu preserves the other panel's editor hold")) return;
      failedView.openDateMenu("t2", failedView.band, false);
      twoLoader.active = false;
      shell.afterFrame(failedView, function() {
        if (!check(!shell.two && failedView.dateMenuItem.opened && !store.undoWindow.running && store.pending, "unloading the editor panel preserves the row menu's hold")) return;
        failedView.dateMenuItem.menu.activate(0);
        if (!check(store.moves.t2 === shell.today && store.undoWindow.running, "the last menu changes the move and resumes Undo")) return;
        store.undo("t2");
        twoLoader.active = Qt.binding(function() { return shell.panelsAlive; });
        shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
        shell.release("sync");
      });
      break;
    case 121:
      // One operation per task (TodoStore.operations): what each command
      // does to a task that has one already, then a sent batch.
      var tomorrowOp = Model.addDays(shell.today, 1);
      store.error = "";
      if (!check(store.operations.size === 0 && !store.undoWindow.running, "nothing under way (" + shell.operationSnapshot() + ")")) return;
      var idSnapshot = shell.snapshot();
      idSnapshot.tasks.push(Fixtures.task("__proto__", "Prototype task", "home", { due: Fixtures.due(shell.today) }));
      for (var n = 1; n <= 99; n++) idSnapshot.tasks.push(Fixtures.task(String(n), "Backlog " + n, "home", {}));
      idSnapshot.tasks.push(Fixtures.task("109", "First completion", "home", {}));
      store.snapshot = idSnapshot;
      view.completeTask("__proto__");
      var protoRow = view.rows.find(function(row) { return row.id === "__proto__"; });
      if (!check(protoRow && protoRow.struck === true, "completing __proto__ strikes its own visible row")) return;
      view.completeTask("__proto__");
      // A completion takes the place of a move, after any earlier completion.
      store.move("t6", tomorrowOp);
      view.completeTask("109");
      store.complete("t6");
      if (!check(store.struck.t6 === true && !Model.has(store.moves, "t6") && !Model.has(store.shownMoves, "t6"), "a moved task completed: struck, its move gone (" + shell.operationSnapshot() + ")")) return;
      // Completed, then moved: refused, alone or among others.
      if (!check(!store.canMove("t6") && store.move("t6", tomorrowOp) === false && store.struck.t6 === true && !Model.has(store.moves, "t6"), "a completed task can't be moved")) return;
      store.moveAll(["t6", "t2"], tomorrowOp);
      if (!check(JSON.stringify(store.moves) === JSON.stringify({ t2: tomorrowOp }) && store.struck.t6 === true, "Move all skips the completed task (" + shell.operationSnapshot() + ")")) return;
      // Each Undo ends its own task's operation only.
      store.undo("t2");
      if (!check(!Model.has(store.moves, "t2") && store.struck.t6 === true && store.pending, "Undo of the move left the completion (" + shell.operationSnapshot() + ")")) return;
      var rebuilds = 0;
      var countRebuild = function() { rebuilds++; };
      view.rowsChanged.connect(countRebuild);
      store.moveAll(["t2", "__proto__"], tomorrowOp);
      view.rowsChanged.disconnect(countRebuild);
      if (!check(rebuilds === 1, "a bulk move publishes the updated list once (" + rebuilds + ")")) return;
      // Numeric IDs run in reverse numeric order across the 100-command boundary.
      for (var xi = 99; xi > 0; xi--) view.completeTask(String(xi));
      shell.callsBefore = shell.calls("apply").length;
      shell.hold("apply");
      store.flushCompletions();
      if (!check(Object.keys(store.sending).length === 101 && store.sending.t6 === true && Object.keys(store.movesSent).length === 2 && store.movesSent.t2 === tomorrowOp && store.movesSent["__proto__"] === tomorrowOp && store.struckCount === 0 && Object.keys(store.moves).length === 0 && !store.pending && !store.undoWindow.running, "sent: 101 completions and two moves (" + JSON.stringify([Object.keys(store.sending).length, store.movesSent, store.struck, store.moves]) + ")")) return;
      // Sent: no command changes a task until its reply, not even the
      // editor's typed date (undoMove) or a second Space.
      var sentOps = shell.operationSnapshot();
      var jobsBefore = store.queue.length + (store.current ? 1 : 0);
      store.complete("t6");
      store.toggleComplete("t6");
      store.undo("t6");
      store.undoMove("t2");
      store.undo("t2");
      store.toggleComplete("t2");
      store.moveAll(["t2", "t6"], shell.today);
      var movedSent = store.move("t2", shell.today) || store.move("t6", shell.today);
      if (!check(!movedSent && shell.operationSnapshot() === sentOps && store.queue.length + (store.current ? 1 : 0) === jobsBefore && !store.undoWindow.running, "a sent task takes no command (" + shell.operationSnapshot() + ")")) return;
      // A typed date behind the move must also wait for a known date.
      store.saveTask("t2", { due_string: "friday" });
      // Neither apply call answers. Hold the read that will establish the dates.
      shell.put("exit-apply", "1");
      shell.hold("sync");
      shell.release("apply");
      break;
    case 122:
      var applied = shell.calls("apply").slice(shell.callsBefore).map(function(line) { return JSON.parse(line.slice("apply ".length)).commands; });
      var tomorrowSent = Model.addDays(shell.today, 1);
      if (!check(applied.length === 2 && applied[0].length === 100 && applied[0].every(function(c) { return c.op === "close"; }) && applied[0][0].id === "109" && applied[0][1].id === "t6" && applied[0].slice(2).every(function(c, i) { return c.id === String(99 - i); }) && JSON.stringify(applied[1]) === JSON.stringify([{ op: "close", id: "1" }, { op: "due", id: "t2", date: tomorrowSent }, { op: "due", id: "__proto__", date: tomorrowSent }]), "two calls: the completions in the order they were made, then the moves (" + JSON.stringify(applied.map(function(a) { return [a.length, a[0].id, a.length > 1 ? a[1].id : ""]; })) + ")")) return;
      if (!check(store.unconfirmed.t6 && store.unconfirmed.t2 && store.unconfirmed["__proto__"] && Object.keys(store.unconfirmed).length === 103 && store.moveErrors.t2 === "The Todoist helper failed." && store.moveErrors["__proto__"] === store.moveErrors.t2, "the unanswered moves and completions wait for confirmation")) return;
      var unconfirmedOps = shell.operationSnapshot();
      store.saveTask("t2", { due_string: "monday" });
      store.complete("t2");
      store.toggleComplete("t6");
      store.moveAll(["t2", "t6"], tomorrowSent);
      if (!check(!store.move("t2", tomorrowSent) && shell.operationSnapshot() === unconfirmedOps && store.queue.length === 0, "an unanswered move cannot be sent or completed again")) return;
      store.holdUndo(shell, true);
      store.move("t4", tomorrowSent);
      shell.applyCalls = shell.calls("apply").length;
      shell.lastFresh = store.syncedAt;
      shell.put("exit-apply", "");
      shell.put("reply-sync.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
      // Without its disk cache, the helper can acknowledge creation but have
      // no listable tasks or timestamp when the follow-up sync fails.
      shell.put("reply-add.json", JSON.stringify({ ok: true, added: "new", stale: true, tasks: [], projects: [], user: store.user, synced_at: null, warning_code: "NETWORK", warning: "Can't reach Todoist. Check your connection." }));
      store.addDraft = "Private task";
      if (!check(store.addFromField(store.addDraft, "", ""), "Quick Add queued behind the held sync")) return;
      shell.release("sync");
      break;
    case 123:
      if (!check(store.addDraft === "" && store.addErrorKind === "added" && store.addError === "Can't reach Todoist. Check your connection.", "creation is acknowledged once with its follow-up warning")) return;
      if (!check(store.model.byId.t2 && store.model.byId.t6 && store.model.projects.home && store.syncedAt === shell.lastFresh, "stale Quick Add preserves the task list and last refresh time")) return;
      if (!check(store.unconfirmed.t2 && store.unconfirmed.t6 && !store.canMove("t2") && shell.calls("apply").length === shell.applyCalls, "failed and stale reads keep the moves locked without resending them")) return;
      shell.callsBefore = shell.calls("sync").length;
      shell.put("reply-sync.json", JSON.stringify(shell.snapshotWith({ t2: { due: Fixtures.due(Model.addDays(shell.today, 1)) } }, ["t6"])));
      store.sync();
      break;
    case 124:
      if (!check(store.canMove("t2") && store.model.byId.t2.due.day === Model.addDays(shell.today, 1) && !store.model.byId.t6 && !Model.has(store.moveErrors, "t2") && Object.keys(store.unconfirmed).length === 0 && store.moves.t4 === Model.addDays(shell.today, 1) && shell.calls("apply").length === shell.applyCalls, "fresh dates unlock the tasks while the unrelated undoable move stays pending")) return;
      store.undo("t4");
      store.holdUndo(shell, false);
      if (!check(store.operations.size === 0 && !store.undoWindow.running, "nothing under way")) return;
      store.snapshot = shell.snapshot();
      // The next sync is the one that finds no helper (below).
      shell.hold("sync");
      store.sync();
      break;
    case 125:
      // No helper for this CPU: says so, no retry loop; an add waiting
      // behind the sync ends as failed, and of the tasks' operations only
      // the unconfirmed completions stay (Todoist may have done them). The
      // held sync is the one that finds no helper: its exit status is in
      // place before it is let go (a helper let go first could answer
      // before the status lands).
      store.operations = new Map([["t2", { state: "struck" }], ["t4", { state: "moveSent", day: shell.today }], ["t6", { state: "unconfirmed" }]]);
      shell.put("exit-sync", "127");
      shell.release("sync");
      store.error = "";
      one.close();
      shell.settled = [];
      store.sync();
      shell.lateAdd = store.add("Waiting", "", "");
      break;
    case 126:
      if (!check(store.accountError === "This plugin's helper isn't available for this CPU.", "unavailable: the message (" + store.accountError + ")")) return;
      if (!check(shell.operationSnapshot() === JSON.stringify({ t6: { state: "unconfirmed" } }), "unavailable: only the unconfirmed completion stays (" + shell.operationSnapshot() + ")")) return;
      var before = shell.calls().length;
      store.sync();
      store.check();
      if (!check(!store.busy && shell.calls().length === before && !store.polling, "unavailable: nothing runs again")) return;
      var late = shell.settled.find(function(s) { return s.request === shell.lateAdd; });
      if (!check(late && !late.ok && late.message === store.accountError, "the waiting add ended as failed (" + JSON.stringify(shell.settled) + ")")) return;
      shell.afterAdd = store.add("After", "", "");
      // One drawn frame: a job queued by the add would have started by then.
      shell.afterFrame(frameProbe, function() {
        // Not signed in any more: no request, so no view waits for one.
        if (!check(shell.afterAdd === -1 && shell.calls().length === before, "an add while unavailable is refused at once, without a helper")) return;
        shell.finishRun();
      });
      return;
"""
