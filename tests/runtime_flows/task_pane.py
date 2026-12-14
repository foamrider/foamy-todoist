"""Select, edit and complete a task in the wide panel's detail pane."""

MEMBERS = r"""
  // Wall-clock times (ms) of a key and of the description read it led to:
  // timers run on the real clock, so a later read never means a shorter wait.
  property real keyAt: 0
  property real readAt: 0
  property int openedBefore: 0
  property string ringTask: ""
  // The task the pane's typed text belongs to, and the text.
  property string paneFrom: ""
  property string paneText: ""
  // Wide: the pane's header while the task completes, its completion is
  // sent and then unconfirmed (the apply fails), for the place `reply`
  // gives it: the place's words keep their room (whole, or at least 40 px,
  // about five characters), the chevron inside the control and before the
  // next item; the state said in words only when they fit whole, else
  // nothing ("Completed") or the sync icon named by the words ("Checking
  // with Todoist…"); the header's height and the form stay put. `says`:
  // for struck, sending and unconfirmed the word, "icon" or "";
  // `says.whole`: the place shows whole. A cut place shows whole in a
  // tooltip on hover, no wider than the pane; the sync icon shows its
  // tooltip on hover. Then the sync
  // brings the task back open, done().
  function headerFlow(view, reply, says, done) {
    var store = Plugin.TodoStore;
    var ed = view.editor;
    var id = view.paneTask;
    var header = shell.find(ed, "paneHeader");
    var height = header.height;
    var place = ed.placeButton;
    var words = shell.find(place, "foamyTitleActionText");
    var chevron = shell.find(place, "foamyTitleActionChevron");
    var tip = place.data.find(function(item) { return item.objectName === "foamyTitleActionTip"; });
    var said = shell.find(header, "paneCompleted");
    var icon = shell.find(header, "paneChecking");
    var iconTip = icon ? icon.data.find(function(item) { return item.objectName === "paneCheckingTip"; }) : null;
    var undo = shell.find(header, "paneUndo");
    var open = shell.find(header, "paneOpen");
    var x = function(item) { return item.mapToItem(ed, 0, 0).x; };
    var formY = ed.ring.mapToItem(ed, 0, 0).y;
    var looks = function(state) {
      var off = [];
      var want = says[state];
      var iconShown = icon !== null && icon.visible;
      if (words.paintedWidth < Math.min(words.implicitWidth, 40) - 0.5) off.push("the place's words " + words.paintedWidth.toFixed(1) + " of " + words.implicitWidth.toFixed(1));
      if (words.truncated === says.whole) off.push("the place " + (says.whole ? "cut" : "whole"));
      if (x(chevron) < x(place) - 0.5 || x(chevron) + chevron.width > x(place) + place.width + 0.5) off.push("the chevron outside the control " + JSON.stringify([x(chevron), x(chevron) + chevron.width, x(place), x(place) + place.width]));
      var next = [said, icon, undo, open].find(function(item) { return item !== null && item.visible; });
      if (x(place) + place.width + Kit.FoamyStyle.gap > x(next) + 0.5) off.push("the control runs into " + next.objectName + " " + JSON.stringify([x(place) + place.width, x(next)]));
      // Cut, it takes all the room: it ends one gap before the next item.
      else if (words.truncated && x(next) - (x(place) + place.width) > Kit.FoamyStyle.gap + 0.5) off.push("the cut place leaves room before " + next.objectName + " " + JSON.stringify([x(place) + place.width, x(next)]));
      if (want === "icon") {
        if (said.visible || !iconShown || icon.Accessible.name !== "Checking with Todoist…" || !iconTip || iconTip.text !== "Checking with Todoist…") off.push("not the icon named Checking with Todoist… (" + [said.visible, iconShown, iconShown ? icon.Accessible.name : ""] + ")");
      } else if (want !== "") {
        var then = undo.visible ? undo : open;
        if (!said.visible || said.text !== want || iconShown || x(said) + said.implicitWidth > x(then) + 0.5) off.push("not the whole word " + want + " (" + [said.visible, said.text, iconShown] + ")");
      } else if (said.visible || iconShown) off.push("a state where none fits (" + [said.visible, said.text, iconShown] + ")");
      if (undo.visible !== (state === "struck")) off.push("Undo " + undo.visible);
      if (Math.abs(header.height - height) > 0.5) off.push("the header " + header.height + " high, was " + height);
      if (Math.abs(ed.ring.mapToItem(ed, 0, 0).y - formY) > 0.5) off.push("the form moved");
      return off.join(", ");
    };
    var label = says.whole ? "a short place" : "a long place";
    store.snapshot = reply;
    shell.put("reply-apply.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
    shell.put("reply-sync.json", JSON.stringify(reply));
    shell.hold("apply");
    shell.hold("sync");
    store.complete(id);
    shell.afterFrame(one.popup.cardItem, function() {
      if (!check(looks("struck") === "", label + ", completed: " + looks("struck") + " (" + [words.text, words.paintedWidth.toFixed(1), place.width.toFixed(1)] + ")")) return;
      var sent = function() {
        // The Undo time ends.
        store.flushCompletions();
        wait.waitFor(function() { return shell.held("apply") && Model.has(store.sending, id); }, 15000, function(ok) {
          shell.afterFrame(one.popup.cardItem, function() {
            if (!check(ok && looks("sending") === "", label + ", sent: " + looks("sending"))) return;
            shell.release("apply");
            wait.waitFor(function() { return Model.has(store.unconfirmed, id) && shell.held("sync"); }, 15000, function(ok2) {
              shell.afterFrame(one.popup.cardItem, function() {
                if (!check(ok2 && looks("unconfirmed") === "", label + ", unconfirmed: " + looks("unconfirmed"))) return;
                ev.mouseMove(icon, icon.width / 2, icon.height / 2, -1, Qt.NoButton, Qt.NoModifier);
                wait.waitFor(function() { return iconTip.visible; }, 3000, function(tipShown) {
                  if (!check(tipShown, label + ", unconfirmed: the sync icon's tooltip on hover")) return;
                  ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
                  shell.release("sync");
                  wait.waitFor(function() { return !store.busy && !Model.has(store.unconfirmed, id) && ed.completion === ""; }, 15000, function(ok3) {
                    if (!check(ok3 && view.paneShown && !said.visible && !icon.visible, label + ": the sync, open again")) return;
                    store.error = "";
                    done();
                  });
                });
              });
            });
          });
        });
      };
      if (says.whole) return sent();
      ev.mouseMove(place, place.width / 2, place.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      wait.waitFor(function() { return tip.visible; }, 3000, function(shown) {
        if (!check(shown && tip.text === words.text && tip.implicitWidth <= ed.width + 0.5, "the whole place in a tooltip, at most the pane's width (" + JSON.stringify([tip.text, tip.implicitWidth, ed.width]) + ")")) return;
        ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
        sent();
      });
    });
  }
  // The pane's header in each state with a short place ("Work") and a long
  // one; at 270 wide only a short place leaves "Completed" room beside it
  // (with Undo it doesn't), "Checking with Todoist…" never. Then done().
  function headerStates(view, done) {
    var long = shell.snapshot();
    long.projects = long.projects.map(function(project) { return project.id === "work" ? Object.assign({}, project, { name: "Work for the quarterly planning group" }) : project; });
    long.sections = long.sections.map(function(section) { return section.id === "s-review" ? Object.assign({}, section, { name: "Reviews waiting for the release" }) : section; });
    long.tasks = long.tasks.map(function(task) { return task.id === view.paneTask ? Object.assign({}, task, { section_id: "s-review" }) : task; });
    shell.headerFlow(view, shell.snapshot(), { struck: "", sending: "Completed", unconfirmed: "icon", whole: true }, function() {
      if (!check(view.editor.placeLabel === "Work", "the short place: Work (" + view.editor.placeLabel + ")")) return;
      shell.headerFlow(view, long, { struck: "", sending: "", unconfirmed: "icon", whole: false }, function() {
        if (!check(view.editor.placeLabel === "Work for the quarterly planning group › Reviews waiting for the release", "the long place (" + view.editor.placeLabel + ")")) return;
        // A later sync gets the standard snapshot again.
        shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
        done();
      });
    });
  }
  // Typed in the pane, then the task completed without leaving the field
  // (`how`: the editor's ring beside the title, or the row's ring): the
  // typed text is saved first, ahead of the completion in the queue. Then
  // `done`.
  function draftThenComplete(view, how, done) {
    var store = Plugin.TodoStore;
    var editor = view.editor;
    var id = view.paneTask;
    var text = store.model.byId[id].content + " " + how;
    var change = {};
    change[id] = { content: text };
    var results = {};
    results[id] = "ok";
    // One reply for both calls: the task stays (as a recurring one would).
    shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(change), { results: results })));
    var from = shell.calls("apply").length;
    editor.contentField.focusInput();
    editor.contentField.cursorPosition = editor.contentField.text.length;
    for (var c of " " + how) ev.keyClickChar(c, Qt.NoModifier, -1);
    if (how === "title ring") {
      // The ring takes no keys: the field keeps them, as with the mouse.
      ev.mouseClick(editor.ring, editor.ring.width / 2, editor.ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
    } else {
      var ring = shell.find(shell.builtRows(view).find(function(r) { return r.entry.id === id; }), "ring");
      ev.mouseClick(ring, ring.width / 2, ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
    }
    var jobs = [store.current].concat(store.queue).filter(function(job) { return !!job; });
    if (!check(store.struck[id] === true && jobs.length === 1 && jobs[0].extra.update === id, how + ": completed, the typed text queued first (" + JSON.stringify(jobs.map(function(job) { return job.extra; })) + ")")) return;
    store.flushCompletions();
    wait.waitFor(function() { return shell.calls("apply").length === from + 2 && !store.busy && !editor.saving; }, 15000, function(ok) {
      var sent = shell.updatesSince(from);
      if (!check(ok && JSON.stringify(sent) === JSON.stringify([{ op: "update", id: id, content: text }, { op: "close", id: id }]), how + ": the text, then the completion (" + JSON.stringify(sent) + ")")) return;
      done();
    });
  }
  // In the pane, the description of a task without one refuses a paste;
  // then another task without a description shows (the field's text stays
  // ""): the line under it is clear. Then the pane is back on the first
  // row, and done().
  function pasteStaysWithItsTask(view, done) {
    var store = Plugin.TodoStore;
    var ed = view.editor;
    var part = function(name) { return function() { return shell.find(shell.find(ed, "descriptionError"), name); }; };
    var show = function(i, then) {
      var id = view.rows[view.stops[i]].id;
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: id, description: "", truncated: false } }));
      view.goTo(view.firstRowStop + i);
      wait.waitFor(function() { var d = store.description; return view.paneTask === id && d.id === id && d.state === "ready" && ed.descriptionField.enabled; }, 15000, function(ok) {
        if (!check(ok && ed.descriptionField.text === "", "row " + i + " in the pane, without a description (" + JSON.stringify([view.paneTask, store.description]) + ")")) return;
        then();
      });
    };
    show(2, function() {
      ed.descriptionField.focusInput();
      shell.refusedPaste("the pane's description", ed.descriptionField, part("fieldErrorText"), part("fieldRetry"), function() {
        show(3, function() {
          if (!check(!part("fieldErrorText")().visible, "the refused paste's message stayed with its task (" + part("fieldErrorText")().text + ")")) return;
          view.goTo(view.firstRowStop);
          done();
        });
      });
    });
  }
  // The pane's task completed from the pane's ring: the ring has the
  // completed look (its check reads on the fill), the title is struck in
  // the muted tone, and the header has Undo, as the row shows it (and
  // "Completed" only where it fits whole: shell.headerFlow). The header's Undo, the ring again, and Undo with the keys
  // bring it back in the pane and the row. The card keeps its height
  // throughout, and nothing is sent. Then done().
  function paneCompleted(view, done) {
    var store = Plugin.TodoStore;
    var ed = view.editor;
    var id = view.paneTask;
    var card = one.popup.cardItem;
    var height = card.height;
    var apply = shell.calls("apply").length;
    var ring = shell.find(ed.ring, "editRingMark");
    var mark = shell.find(ed.ring, "editRingCheck");
    var header = shell.find(ed, "paneHeader");
    var undo = shell.find(header, "paneUndo");
    var said = shell.find(header, "paneCompleted");
    var row = function() { return shell.builtRows(view).find(function(r) { return r.entry.id === id; }); };
    var titleColor = function() { return ed.titleRendered ? shell.find(ed, "editTitleText").color : ed.contentField.color; };
    // "" when the pane and the row show the task completed (done) or not.
    var looks = function(completed) {
      var off = [];
      var r = row();
      if (Model.has(store.struck, id) !== completed) off.push("struck " + !completed);
      if (completed && (!mark.visible || ring.color.a < 0.995 || shell.checkContrast(ring, mark) < 4.5)) off.push("the ring (" + [mark.visible, ring.color.a.toFixed(2), shell.checkContrast(ring, mark).toFixed(2)] + ")");
      if (!completed && ring.color.a > 0.995) off.push("the ring still filled");
      if (ed.contentField.font.strikeout !== completed || shell.sameColor(titleColor(), Kit.FoamyPalette.mutedText) !== completed) off.push("the title (strikeout " + ed.contentField.font.strikeout + ", " + titleColor() + ")");
      if ((said.visible && (!completed || said.text !== "Completed")) || undo.visible !== completed || (completed && undo.label !== "Undo")) off.push("the header (" + [said.visible, said.text, undo.visible] + ")");
      if (!r || shell.find(r, "undo").visible !== completed || shell.find(r, "taskText").font.strikeout !== completed) off.push("the row");
      if (Math.abs(card.height - height) > 0.5) off.push("the card " + card.height + " high, was " + height);
      return off.join(", ");
    };
    if (!check(looks(false) === "", "the pane's task before: " + looks(false))) return;
    var clickRing = function() { ev.mouseClick(ed.ring, ed.ring.width / 2, ed.ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1); };
    clickRing();
    shell.afterFrame(card, function() {
      if (!check(looks(true) === "", "completed from the pane's ring: " + looks(true))) return;
      ev.mouseClick(undo, undo.width / 2, undo.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      shell.afterFrame(card, function() {
        if (!check(looks(false) === "", "the header's Undo: back in the pane and the row: " + looks(false))) return;
        clickRing();
        if (!check(looks(true) === "", "completed again: " + looks(true))) return;
        clickRing();
        shell.afterFrame(card, function() {
          if (!check(looks(false) === "", "the ring again undoes: " + looks(false))) return;
          // With the keys: Tab reaches the header's Undo; Space on it
          // undoes, and Undo hides: the ring has the keys then.
          clickRing();
          if (!check(undo.activeFocusOnTab, "the header's Undo takes the keys")) return;
          undo.forceActiveFocus();
          ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
          shell.afterFrame(card, function() {
            if (!check(looks(false) === "", "Space on Undo: back: " + looks(false))) return;
            if (!check(ed.ring.activeFocus, "Undo used with the keys: the ring has them (" + (one.popup.cardItem.Window.window ? one.popup.cardItem.Window.window.activeFocusItem : "") + ")")) return;
            if (!check(shell.calls("apply").length === apply && !store.pending, "nothing was sent")) return;
            shell.paneSent(view, function() {
              view.focusList();
              done();
            });
          });
        });
      });
    });
  }
  // The pane's task once its completion was sent (the apply call held, the
  // Undo time over): still completed, no Undo, the ring inert. The call
  // fails as a whole: unconfirmed, a plain inert ring and "Checking with
  // Todoist…" (its words where they fit whole, else the sync icon; the
  // header's room: shell.headerFlow). The card keeps its height. The sync
  // after it (held, then the snapshot as it stands) brings the task back
  // open. Then done().
  function paneSent(view, done) {
    var store = Plugin.TodoStore;
    var ed = view.editor;
    var id = view.paneTask;
    var card = one.popup.cardItem;
    var height = card.height;
    var ring = shell.find(ed.ring, "editRingMark");
    var mark = shell.find(ed.ring, "editRingCheck");
    var header = shell.find(ed, "paneHeader");
    var undo = shell.find(header, "paneUndo");
    var said = shell.find(header, "paneCompleted");
    var icon = shell.find(header, "paneChecking");
    var clickRing = function() { ev.mouseClick(ed.ring, ed.ring.width / 2, ed.ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1); };
    // "" when the pane shows the task sent ("sending") or unconfirmed.
    var looks = function(state) {
      var off = [];
      var sent = state === "sending";
      if (sent && (!mark.visible || ring.color.a < 0.995 || shell.checkContrast(ring, mark) < 4.5)) off.push("the ring (" + [mark.visible, ring.color.a.toFixed(2), shell.checkContrast(ring, mark).toFixed(2)] + ")");
      if (!sent && (mark.visible || shell.ringIs(ring, 1, 0) !== "")) off.push("the ring (check " + mark.visible + ", " + shell.ringIs(ring, 1, 0) + ")");
      if (ed.contentField.font.strikeout !== sent) off.push("the title (strikeout " + ed.contentField.font.strikeout + ")");
      var says = sent ? "Completed" : "Checking with Todoist…";
      if ((said.visible && said.text !== says) || (!sent && !said.visible && !icon.visible) || undo.visible) off.push("the header (" + [said.visible, said.text, icon.visible, undo.visible] + ")");
      if (Math.abs(card.height - height) > 0.5) off.push("the card " + card.height + " high, was " + height);
      return off.join(", ");
    };
    shell.put("reply-apply.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
    shell.put("reply-sync.json", JSON.stringify(store.snapshot));
    shell.hold("apply");
    shell.hold("sync");
    clickRing();
    // The Undo time ends.
    store.flushCompletions();
    wait.waitFor(function() { return shell.held("apply"); }, 15000, function(ok) {
      if (!check(ok && Model.has(store.sending, id) && view.paneShown, "the completion is on its way, the pane shows the task")) return;
      shell.afterFrame(card, function() {
        if (!check(looks("sending") === "", "sent: the pane shows it completed: " + looks("sending"))) return;
        clickRing();
        if (!check(!Model.has(store.struck, id) && Model.has(store.sending, id) && view.paneShown, "a click on the sent task's ring does nothing")) return;
        shell.release("apply");
        wait.waitFor(function() { return Model.has(store.unconfirmed, id) && shell.held("sync"); }, 15000, function(ok2) {
          if (!check(ok2 && view.paneShown, "the apply failed: unconfirmed, the sync after it held")) return;
          shell.afterFrame(card, function() {
            if (!check(looks("unconfirmed") === "", "unconfirmed: " + looks("unconfirmed"))) return;
            clickRing();
            if (!check(!Model.has(store.struck, id) && store.queue.length === 0, "a click on the unconfirmed task's ring does nothing")) return;
            shell.release("sync");
            wait.waitFor(function() { return !store.busy && !Model.has(store.unconfirmed, id); }, 15000, function(ok3) {
              if (!check(ok3 && view.paneShown && ed.completion === "" && !said.visible && !icon.visible, "the sync: open again in the pane")) return;
              store.error = "";
              done();
            });
          });
        });
      });
    });
  }
  // Wide, a list: task A in the pane, then the pointer on row B (the
  // cursor goes there, the pane stays). The task keys act on A, the task
  // being read: Space, d, t, e and Ctrl+O. After an arrow key they act on
  // the cursor's row again (the pane follows it). Then `done`, A in the
  // pane again and nothing changed.
  function paneKeys(view, done) {
    var store = Plugin.TodoStore;
    var editor = view.editor;
    view.focusList();
    view.goTo(view.firstRowStop);
    var a = view.cursorRow();
    var bStop = view.firstRowStop + 1;
    var b = view.rows[view.stops[1]];
    var c = view.rows[view.stops[2]];
    if (!check(a.kind === "task" && b.kind === "task" && c.kind === "task" && !a.recurring && view.paneTask === a.id, "three task rows, the first in the pane (" + JSON.stringify([a.id, b.id, c.id, view.paneTask]) + ")")) return;
    var rowB = shell.builtRows(view).find(function(r) { return r.entry.id === b.id; });
    var surfaceB = shell.find(rowB, "taskSurface");
    ev.mouseMove(surfaceB, surfaceB.width * 0.4, surfaceB.height / 2, -1, Qt.NoButton, Qt.NoModifier);
    if (!check(view.cursor.index === bStop && !view.cursor.byKeys && view.paneTask === a.id, "the pointer on " + b.id + ": the cursor there, the pane on " + a.id + " (" + JSON.stringify([view.cursor.index, view.cursor.byKeys, view.paneTask]) + ")")) return;
    // The pointed row's actions don't name keys that act on another task.
    var tips = function(row) { return [shell.find(row, "tomorrowAction").tooltipText, shell.find(row, "dateAction").tooltipText]; };
    if (!check(shell.find(rowB, "rowActions").visible && JSON.stringify(tips(rowB)) === JSON.stringify(["Tomorrow", "Date"]), "the pointed row's actions name no keys (" + JSON.stringify(tips(rowB)) + ")")) return;
    ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
    if (!check(store.struck[a.id] === true && !Model.has(store.struck, b.id), "Space completed the pane's task, not the pointed row (" + JSON.stringify(store.struck) + ")")) return;
    ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
    if (!check(!Model.has(store.struck, a.id) && !store.pending, "Space again undid it")) return;
    view.cursor.emitTextKey(view, "t");
    if (!check(store.moves[a.id] === Model.addDays(shell.today, 1) && Object.keys(store.moves).length === 1, "t moved the pane's task to tomorrow (" + JSON.stringify(store.moves) + ")")) return;
    store.undo(a.id);
    view.cursor.emitTextKey(view, "d");
    if (!check(editor.datePicker.opened && editor.taskId === a.id && !view.dateMenuItem.opened, "d opened the pane's own date picker, on its task (" + JSON.stringify([editor.datePicker.opened, editor.taskId, view.dateMenuItem.opened]) + ")")) return;
    editor.datePicker.close();
    view.focusList();
    view.cursor.emitTextKey(view, "e");
    shell.afterFrame(view, function() {
      if (!check(editor.contentField.inputActiveFocus && view.paneTask === a.id && editor.taskId === a.id, "e put the caret in the pane's task")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.blocked && view.cursor.index === bStop && !view.cursor.byKeys, "Esc: the keys back, the cursor still on the pointed row")) return;
      shell.openedBefore = shell.opened().length;
      ev.keyClick(Qt.Key_O, Qt.ControlModifier, -1);
      wait.waitFor(function() { return shell.opened().length > shell.openedBefore && !store.launchRunning; }, 15000, function(ok) {
        var launched = shell.opened().slice(shell.openedBefore);
        if (!check(ok && launched.length === 1 && launched[0].indexOf(Model.webUrl("task", a.id)) >= 0, "Ctrl+O opened the pane's task (" + JSON.stringify(launched) + ")")) return;
        // ↓ moves from the cursor; the pane follows, and the keys act there.
        shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: c.id, description: "", truncated: false } }));
        ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
        if (!check(view.cursorRow().id === c.id && view.paneTask === c.id && view.cursor.byKeys, "↓ from the pointed row: the next row, in the pane (" + view.paneTask + ")")) return;
        var rowC = shell.builtRows(view).find(function(r) { return r.entry.id === c.id; });
        if (!check(JSON.stringify(tips(rowC)) === JSON.stringify(["Tomorrow (t)", "Date (d)"]), "the keys' row: its actions name their keys (" + JSON.stringify(tips(rowC)) + ")")) return;
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        if (!check(store.struck[c.id] === true && !Model.has(store.struck, a.id) && !Model.has(store.struck, b.id), "after ↓, Space completed the cursor's row (" + JSON.stringify(store.struck) + ")")) return;
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        wait.waitFor(function() { var d = store.description; return d.id === c.id && d.state === "ready"; }, 15000, function(read) {
          if (!check(read && !store.pending && Object.keys(store.moves).length === 0, "undone, " + c.id + "'s description read")) return;
          shell.paneKeysFar(view, function() {
            shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: a.id, description: "", truncated: false } }));
            view.goTo(view.firstRowStop);
            wait.waitFor(function() { var d = store.description; return view.paneTask === a.id && d.id === a.id && d.state === "ready"; }, 15000, function(back) {
              if (check(back, a.id + " in the pane again")) done();
            });
          });
        });
      });
    });
  }
  // The pane's task far down a long list, its row not built, the pointer
  // on the first row: d and Space act on the pane's task (d opens the
  // pane's own Date menu: there is no row to open one on). While its
  // completion is on its way the keys act on the
  // cursor's row. → on the pointed row has nowhere to go: the keys have the
  // cursor then, and the pane shows that row. Then `done`, the fixture's
  // list back.
  function paneKeysFar(view, done) {
    var store = Plugin.TodoStore;
    var far = shell.snapshot();
    for (var i = 0; i < 40; i++)
      far.tasks.push(Fixtures.task("far" + i, "Far " + i, "home", { due: Fixtures.due(shell.today), child_order: 300 + i }));
    store.snapshot = far;
    // The row the list has for a task now (null: not built, or put aside for reuse).
    var built = function(id) { return view.list.itemAtIndex(view.rows.findIndex(function(r) { return r.id === id; })); };
    var pointAtFirst = function() {
      view.list.positionViewAtIndex(0, ListView.Beginning);
      view.list.forceLayout();
      var first = built(view.rows[view.stops[0]].id);
      var surface = shell.find(first, "taskSurface");
      // Away and back, so the move is one the row sees.
      ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
      ev.mouseMove(surface, surface.width * 0.4, surface.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      return first.entry.id;
    };
    shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "far39", description: "", truncated: false } }));
    shell.afterFrame(view, function() {
      view.focusList();
      view.goTo(view.stopOf("far39"));
      wait.waitFor(function() { var d = store.description; return view.paneTask === "far39" && d.id === "far39" && d.state === "ready"; }, 15000, function(shown) {
        if (!check(shown, "far39 in the pane")) return;
        var first = pointAtFirst();
        if (!check(!built("far39") && view.cursor.index === view.firstRowStop && !view.cursor.byKeys && view.paneTask === "far39", "the pointer on the first row, far39's row not built, the pane on far39 (" + JSON.stringify([!!built("far39"), view.cursor.index, view.cursor.byKeys, view.paneTask]) + ")")) return;
        view.cursor.emitTextKey(view, "d");
        if (!check(view.editor.datePicker.opened && view.editor.taskId === "far39" && !view.dateMenuItem.opened && !built("far39"), "d with far39's row not built: the pane's own date picker (" + JSON.stringify([view.editor.datePicker.opened, view.editor.taskId, view.dateMenuItem.opened]) + ")")) return;
        view.editor.datePicker.close();
        view.focusList();
        pointAtFirst();
        if (!check(!built("far39") && view.paneTask === "far39" && !view.cursor.byKeys, "the pointer on the first row again")) return;
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        if (!check(store.struck.far39 === true && Object.keys(store.struck).length === 1, "Space: far39 struck, no other row (" + JSON.stringify(store.struck) + ")")) return;
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        if (!check(!Model.has(store.struck, "far39") && !store.pending, "Space again undid it")) return;
        // Its completion on its way (hidden, no task to act on): Space is
        // the pointed row's.
        first = pointAtFirst();
        store.operations = new Map([["far39", { state: "sending" }]]);
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        if (!check(store.struck[first] === true && Object.keys(store.struck).length === 1, "far39 on its way: Space completed the pointed row (" + JSON.stringify(store.struck) + ")")) return;
        ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
        store.operations = new Map();
        if (!check(!store.pending, "undone")) return;
        // → has nowhere to go from a task row.
        first = pointAtFirst();
        shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: first, description: "", truncated: false } }));
        ev.keyClick(Qt.Key_Right, Qt.NoModifier, -1);
        if (!check(view.cursor.byKeys && view.cursorRow().id === first && view.paneTask === first, "→ on the pointed row: the keys have the cursor, the pane shows it (" + JSON.stringify([view.cursor.byKeys, view.paneTask]) + ")")) return;
        wait.waitFor(function() { var d = store.description; return d.id === first && d.state === "ready"; }, 15000, function(read) {
          if (!check(read, first + "'s description read")) return;
          store.snapshot = shell.snapshot();
          shell.afterFrame(view, done);
        });
      });
    });
  }
  // The middle of the pane's header's empty space, between the place (the
  // Project control) and Open, in the editor's coordinates; null when the
  // place leaves less than two gaps there.
  function headerGap(editor) {
    var place = editor.placeButton;
    var from = place.mapToItem(editor, place.width, 0).x;
    var to = shell.find(editor, "paneOpen").mapToItem(editor, 0, 0).x;
    return to - from > 2 * Kit.FoamyStyle.gap ? { x: (from + to) / 2, y: shell.find(editor, "paneHeader").height / 2 } : null;
  }
  // Wide: a click on the pane's empty space takes the keys from its title
  // (the typed text saved) and keeps the selection; a click on the list's
  // space that isn't a row (below the rows, a heading, the top margin)
  // clears it: no row, no cursor, the pane on the overview and the card at
  // 880 still, the band's Search again, the pane's draft saved first.
  // Then `done`.
  function listSpace(view, done) {
    var store = Plugin.TodoStore;
    var editor = view.editor;
    view.goTo(view.firstRowStop);
    var id = view.paneTask;
    var typed = function(suffix) {
      var text = store.model.byId[id].content + suffix;
      var change = {};
      change[id] = { content: text };
      var results = {};
      results[id] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(change), { results: results })));
      editor.contentField.focusInput();
      editor.contentField.cursorPosition = editor.contentField.text.length;
      for (var c of suffix) ev.keyClickChar(c, Qt.NoModifier, -1);
      return text;
    };
    // The pane's header at its top, the title a gap under it.
    var headTop = shell.find(editor, "editorHead").mapToItem(view, 0, 0).y;
    var paneHeader = shell.find(editor, "paneHeader");
    var headerTop = paneHeader.mapToItem(view, 0, 0).y;
    var paneTop = editor.mapToItem(view, 0, 0).y;
    if (!check(paneHeader.visible && Math.abs(headerTop - paneTop) <= 1 && Math.abs(headTop - paneTop - paneHeader.height - Kit.FoamyStyle.gap) <= 1, "the pane's header at its top, the title under it (" + JSON.stringify([headTop, headerTop, paneTop, paneHeader.height]) + ")")) return;
    var footerStatus = shell.find(view, "foamyFooterStatus");
    var updatedText = footerStatus.text;
    if (!check(updatedText.indexOf("Updated") === 0 && !editor.savedShown, "the footer says how fresh the list is (" + updatedText + ")")) return;
    var from = shell.calls("apply").length;
    var first = typed(" here");
    var stop = view.cursor.index;
    // The pane header's empty space: nothing there takes a click.
    var gap = shell.headerGap(editor);
    if (!check(gap !== null, "the pane's header has empty space between the place and Open")) return;
    ev.mouseClick(editor, gap.x, gap.y, Qt.LeftButton, Qt.NoModifier, -1);
    if (!check(!editor.menu.opened && !editor.contentField.inputActiveFocus && !view.blocked && view.paneTask === id && view.cursor.index === stop && editor.task !== null, "a click in the pane's empty space took the keys, kept the selection")) return;
    if (!check(editor.saving && footerStatus.text === "Saving…" && !view.footer.statusError, "the footer says Saving… while it runs (" + footerStatus.text + ")")) return;
    // An add draft left open (the field without the keys): the save's
    // status takes the key hints' place, and they come back after it.
    var hintsRow = shell.find(view, "keyHints");
    view.fieldOpen = true;
    if (!check(view.adding && footerStatus.text === "Saving…" && !hintsRow.visible, "with an add draft open, Saving… in the hints' place (" + JSON.stringify([footerStatus.text, hintsRow.visible]) + ")")) return;
    view.fieldOpen = false;
    wait.waitFor(function() { return shell.calls("apply").length === from + 1 && !store.busy && !editor.saving; }, 15000, function(ok) {
      if (!check(ok && store.model.byId[id].content === first, "and saved the typed text (" + JSON.stringify(shell.updatesSince(from)) + ")")) return;
      // "Saved" for a moment (the timer's run), then the freshness line again.
      if (!check(footerStatus.text === "Saved" && editor.savedTimer.running, "then Saved (" + footerStatus.text + ")")) return;
      editor.savedTimer.stop();
      if (!check(footerStatus.text.indexOf("Updated") === 0, "and the freshness line when its moment ends (" + footerStatus.text + ")")) return;
      var second = typed(" there");
      var list = view.list;
      var below = list.contentHeight - list.contentY;
      if (!check(below < list.height - 12, "the list has room below its rows (" + JSON.stringify([list.contentHeight, list.height]) + ")")) return;
      ev.mouseClick(list, list.width / 2, below + 8, Qt.LeftButton, Qt.NoModifier, -1);
      var actions = function() { return JSON.stringify(view.band.shownTrailing.map(function(item) { return item.objectName; })); };
      if (!check(view.paneTask === "" && view.cursor.index === -1 && shell.highlighted(view).length === 0 && editor.taskId === "" && !editor.visible && view.overviewShown && shell.find(view, "overview").visible && one.cardWidth === 880 && !view.blocked, "a click below the rows cleared the selection, the pane shows the overview (" + JSON.stringify([view.paneTask, view.cursor.index, one.cardWidth]) + ")")) return;
      // The band lays its buttons out again on the next turn of the event loop.
      wait.waitFor(function() { return actions() === JSON.stringify(["addAction", "searchAction"]) && shell.calls("apply").length === from + 2 && !store.busy; }, 15000, function(ok2) {
        if (!check(ok2 && store.model.byId[id].content === second && shell.popupPlacement(one, 880) === "", "no task in the pane: the band has Search again, the card 880 still; the pane's draft was saved first (" + actions() + ", " + JSON.stringify(shell.updatesSince(from)) + ", " + shell.popupPlacement(one, 880) + ")")) return;
        // A heading between groups, and the list's top margin: the same.
        var headers = shell.builtHeaders(view);
        if (!check(headers.length > 0, "the list has a heading")) return;
        view.goTo(view.firstRowStop);
        ev.mouseClick(headers[0], headers[0].width / 2, headers[0].height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(view.paneTask === "" && view.cursor.index === -1, "a click on a heading cleared the selection")) return;
        view.goTo(view.firstRowStop);
        var area = shell.find(view, "listArea");
        ev.mouseClick(area, area.width / 2, 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(view.paneTask === "" && view.cursor.index === -1, "a click on the list's top margin cleared the selection")) return;
        // A click on a row selects it: the pane shows it, the card keeps its width.
        var clicked = shell.builtRows(view)[1];
        var clickedSurface = shell.find(clicked, "taskSurface");
        ev.mouseClick(clickedSurface, clickedSurface.width * 0.3, clickedSurface.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(view.paneTask === clicked.entry.id && editor.visible && !view.overviewShown && one.cardWidth === 880 && one.popup.contentWidth === 880, "a click on a row: the pane on it, the card 880 (" + JSON.stringify([view.paneTask, one.cardWidth]) + ")")) return;
        // Esc in the list: the selection clears first (the pane shows the
        // overview again), then a second Esc would close the popup.
        view.focusList();
        ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
        if (!check(one.opened && view.paneTask === "" && view.cursor.index === -1 && !editor.visible && view.overviewShown && one.cardWidth === 880, "Esc in the list cleared the selection, the overview is back, the popup stays (" + JSON.stringify([one.opened, view.paneTask, one.cardWidth]) + ")")) return;
        // A row still selects.
        view.goTo(view.firstRowStop);
        if (!check(view.paneTask !== "" && view.editor.task !== null, "the keys select a row again")) return;
        done();
      });
    });
  }
"""

GATES = r"""
    case 83: return [function() { return store.description.state === "ready" && store.description.id === "t1" && one.popup.contentWidth === 880 && Math.abs(one.popup.cardItem.width - 880) < 1; }, 15000, "the pane's description"];
    case 84: return [function() { var v = one.popup.bodyItem; return v.editor.contentField.inputActiveFocus && store.description.state === "ready" && store.description.id === v.paneTask && shell.opened().length > shell.openedBefore && !store.launchRunning; }, 30000, "e put the caret in the pane, the description read, Open launched"];
    case 85: return [function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy; }, 15000, "the pane's text saved as the selection moved"];
"""

STEPS = r"""
    case 83:
      var big1 = one.popup.bodyItem;
      var reads = shell.calls("task");
      if (!check(reads.length === shell.callsBefore + 1 && JSON.parse(reads[reads.length - 1].slice("task ".length)).id === "t1", "one description read where the cursor rested (" + JSON.stringify(reads.slice(shell.callsBefore)) + ")")) return;
      // Held ↓ repeats about every 30 ms: a read only after a real pause
      // keeps the rows it passes from each reading a description.
      if (!check(shell.readAt - shell.keyAt >= 250, "the read waited for the selection to rest (" + (shell.readAt - shell.keyAt) + " ms)")) return;
      // The rail's counts read (4.5:1).
      var railRead = shell.railCounts(big1);
      if (!check(railRead.counts > 1 && railRead.low.length === 0, "the rail's counts read (" + JSON.stringify(railRead) + ")")) return;
      var area1 = shell.find(big1, "listArea");
      if (!check(shell.popupPlacement(one, 880) === "" && Math.abs(area1.width - shell.listBox[0]) < 1 && Math.abs(area1.mapToItem(big1, 0, 0).x - shell.listBox[1]) < 1, "a task in the pane: 880 under the button, the list where it was in the card (" + shell.popupPlacement(one, 880) + ")")) return;
      // The band stays as it is (+, Search, ⋯); the pane has its own header:
      // the task's place, Open in Todoist and Close.
      var taskActions = big1.band.shownTrailing.map(function(item) { return item.objectName; });
      if (!check(JSON.stringify(taskActions) === JSON.stringify(["addAction", "searchAction"]) && big1.band.menuButton.visible, "the band: +, Search, ⋯ (" + JSON.stringify(taskActions) + ")")) return;
      big1.band.openMenu(false);
      var menuTexts = big1.band.menu.entries.filter(function(entry) { return !entry.separator; }).map(function(entry) { return entry.text; });
      if (!check(JSON.stringify(menuTexts) === JSON.stringify(["Open in Todoist", "Settings"]), "the ⋯ menu as without a task (" + JSON.stringify(menuTexts) + ")")) return;
      big1.band.closeMenu();
      big1.goTo(big1.searchStop);
      big1.activate(false);
      if (!check(big1.searching && big1.fieldFocused, "the band's second stop searches with a task in the pane")) return;
      big1.leaveSearch();
      var paneHeader = shell.find(big1.editor, "paneHeader");
      var paneOpen = shell.find(paneHeader, "paneOpen");
      var paneClose = shell.find(paneHeader, "paneClose");
      var panePlace = big1.editor.placeButton;
      if (!check(paneHeader.visible && panePlace.objectName === "paneHeaderPlace" && shell.find(panePlace, "foamyTitleActionText").text === "Work" && panePlace.Accessible.role === Accessible.Button && panePlace.Accessible.name === "Project: Work" && shell.find(big1.editor, "section-place") === null && paneOpen.visible && paneOpen.tooltipText === "Open in Todoist" && paneOpen.Accessible.name === "Open in Todoist" && paneClose.visible && paneClose.tooltipText === "Close", "the pane's header: the place (a button named Project: Work, no Project row), Open and Close")) return;
      // The place is the Project control: a click opens the move menu
      // under it from its start, Enter too (Esc: the keys back on it); a
      // refused move shows under the header (shell.failedMove, Space).
      ev.mouseClick(panePlace, panePlace.width / 2, panePlace.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var paneMenu = big1.editor.menu;
      var paneHung = paneMenu.panel.mapToItem(big1.editor, 0, 0);
      var paneFrom = panePlace.mapToItem(big1.editor, 0, 0);
      var paneEntries = paneMenu.entries.map(function(entry) { return entry.text + (entry.checked ? "*" : ""); });
      if (!check(paneMenu.opened && JSON.stringify(paneEntries.slice(0, 4)) === JSON.stringify(["Inbox", "Work*", "Work › Review", "Work › Ops"]) && Math.abs(paneHung.x - paneFrom.x) <= 1 && paneHung.y >= paneFrom.y + panePlace.height, "a click on the place: the move menu under it from its start (" + JSON.stringify([paneEntries, paneHung, paneFrom]) + ")")) return;
      paneMenu.close();
      panePlace.forceActiveFocus();
      ev.keyClick(Qt.Key_Enter, Qt.KeypadModifier, -1);
      if (!check(paneMenu.opened && paneMenu.entries[paneMenu.currentIndex].text === "Work", "Enter on the place: the menu on Work")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!paneMenu.opened && panePlace.activeFocus && big1.paneTask === "t1", "Esc: the menu closed, the keys on the place")) return;
      shell.failedMove(big1.editor, {}, "Work › Review", { t1: { section_id: "s-review" } }, function() {
      shell.headerStates(big1, function() {
      store.snapshot = shell.snapshot();
      big1.focusList();
      // The header's Open opens the pane's task.
      shell.openedBefore = shell.opened().length;
      ev.mouseClick(paneOpen, paneOpen.width / 2, paneOpen.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      big1.cursor.index = big1.firstRowStop;
      if (!check(big1.editor.descriptionField.text === "One" && big1.editor.contentField.text === store.model.byId.t1.content, "the pane: the task and its description")) return;
      // Hover lights a row; the pane stays. ↓ moves both.
      big1.cursor.hover(big1.firstRowStop + 2);
      if (!check(big1.paneTask === "t1", "hover doesn't move the pane")) return;
      big1.cursor.index = big1.firstRowStop;
      // The next task has a long description and many labels: the pane's
      // form is taller than its view.
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: big1.rows[big1.stops[1]].id, description: Array.from({ length: 60 }, function(_, i) { return "Step " + (i + 1); }).join("\n"), truncated: false } }));
      var tall = {};
      tall[big1.rows[big1.stops[1]].id] = { labels: Array.from({ length: 18 }, function(_, i) { return "label " + (i + 1); }) };
      store.snapshot = shell.snapshotWith(tall);
      ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      if (!check(big1.paneTask === big1.rows[big1.stops[1]].id && big1.paneTask !== "t1", "↓ moves the pane (" + big1.paneTask + ")")) return;
      // e: the caret in the pane.
      big1.cursor.emitTextKey(big1, "e");
      });
      });
      break;
    case 84:
      var big2 = one.popup.bodyItem;
      var launchedTask = shell.opened().slice(shell.openedBefore);
      if (!check(launchedTask.length === 1 && launchedTask[0].indexOf(Model.webUrl("task", "t1")) >= 0, "the pane's Open opened the pane's task once (" + JSON.stringify(launchedTask) + ")")) return;
      if (!check(big2.blocked, "the pane has the keys")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!big2.blocked && !big2.editor.activeFocus && one.opened, "Esc gave the keys back to the list")) return;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(big2.editor.contentField.inputActiveFocus, "Tab goes into the pane")) return;
      // Tab through the pane: each focused control scrolls into view; the
      // first field shows again after it.
      var paneScroll = shell.find(big2.editor, "editorScroll");
      var descriptionField = big2.editor.descriptionField;
      if (!check(descriptionField.height === descriptionField.implicitHeight && descriptionField.height > descriptionField.minimumHeight, "the description field grew with its text (" + JSON.stringify([descriptionField.height, descriptionField.implicitHeight]) + ")")) return;
      if (!check(paneScroll.contentHeight > paneScroll.height + 1, "the pane's form is taller than its view (" + JSON.stringify([paneScroll.contentHeight, paneScroll.height]) + ")")) return;
      var inPane = function(item) { var y = item.mapToItem(paneScroll, 0, 0).y; return y >= -1 && y + item.height <= paneScroll.height + 1; };
      // The last part: the last label's ×, below the fold.
      var lastPart = shell.find(shell.find(big2.editor, "label-label 18"), "removeLabel");
      for (var tabs = 0; tabs < 40 && !lastPart.activeFocus; tabs++) {
        ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
        // The description's inner editor is as tall as its text: its box is what shows.
        var focused = big2.editor.Window.window.activeFocusItem;
        if (focused === descriptionField.editorItem) focused = descriptionField;
        if (!check(focused && inPane(focused), "Tab " + (tabs + 1) + ": the focused control is in view (" + focused + " at " + (focused ? focused.mapToItem(paneScroll, 0, 0).y : "?") + " of " + paneScroll.height + ")")) return;
      }
      if (!check(lastPart.activeFocus && paneScroll.contentY > 0 && Object.keys(big2.editor.pending).length === 0 && !big2.editor.menu.opened, "Tab reached the last label's ×, the pane scrolled, nothing saved or opened (" + paneScroll.contentY + ")")) return;
      // Then the header's buttons, last; the place, before the task.
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      var openNext = shell.find(big2.editor, "paneOpen").activeFocus;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(openNext && shell.find(big2.editor, "paneClose").activeFocus, "after the last ×: Open, then Close")) return;
      big2.editor.ring.forceActiveFocus();
      ev.keyClick(Qt.Key_Tab, Qt.ShiftModifier, -1);
      if (!check(big2.editor.placeButton.activeFocus, "Shift+Tab from the ring: the place")) return;
      // The description scrolled to its end, then Tab away and Shift+Tab
      // back: the field and its caret stay in view (the inner editor is as
      // tall as its text, so it isn't what the pane scrolls to).
      descriptionField.focusInput();
      descriptionField.cursorPosition = descriptionField.length;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(shell.sectionBox(big2.editor, "section-due").activeFocus, "Tab from the description to the date (no Project row)")) return;
      var paneY = paneScroll.contentY;
      ev.keyClick(Qt.Key_Tab, Qt.ShiftModifier, -1);
      var caret = descriptionField.editorItem.cursorRectangle;
      var caretY = descriptionField.editorItem.mapToItem(paneScroll, caret.x, caret.y).y;
      if (!check(descriptionField.inputActiveFocus && descriptionField.contentY > 0 && inPane(descriptionField) && caretY >= 0 && caretY + caret.height <= paneScroll.height && paneScroll.contentY === paneY, "Shift+Tab back: the scrolled description and its caret in view, the pane not moved (" + JSON.stringify([descriptionField.contentY, descriptionField.mapToItem(paneScroll, 0, 0).y, caretY, paneScroll.contentY, paneY, paneScroll.height]) + ")")) return;
      big2.editor.focusFirst();
      if (!check(big2.editor.contentField.cursorPosition === big2.editor.contentField.length && big2.editor.contentField.length > 0, "the first field: the caret after the title (" + big2.editor.contentField.cursorPosition + ")")) return;
      if (!check(big2.editor.contentField.inputActiveFocus && inPane(big2.editor.contentField) && paneScroll.contentY === 0, "the first field: the caret and the pane at the top (" + paneScroll.contentY + ")")) return;
      // Typed in the pane, then a click on another task (no Enter): the
      // text is saved for its own task first, and the keys go to the list.
      shell.paneFrom = big2.paneTask;
      shell.paneText = store.model.byId[shell.paneFrom].content + " now";
      var paneChange = {};
      paneChange[shell.paneFrom] = { content: shell.paneText };
      var paneResults = {};
      paneResults[shell.paneFrom] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(paneChange), { results: paneResults })));
      shell.callsBefore = shell.calls("apply").length;
      big2.editor.contentField.cursorPosition = big2.editor.contentField.text.length;
      for (var p1 of " now") ev.keyClickChar(p1, Qt.NoModifier, -1);
      var otherRow = shell.builtRows(big2).find(function(r) { return r.entry.id !== shell.paneFrom; });
      var otherSurface = shell.find(otherRow, "taskSurface");
      ev.mouseClick(otherSurface, otherSurface.width * 0.6, otherSurface.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(big2.paneTask === otherRow.entry.id && big2.editor.contentField.text === store.model.byId[otherRow.entry.id].content && !big2.blocked && !big2.editor.activeFocus, "the click moved the pane, the keys back to the list (" + big2.paneTask + ", " + JSON.stringify(big2.editor.contentField.text) + ")")) return;
      break;
    case 85:
      var big5 = one.popup.bodyItem;
      var paneSent = shell.updatesSince(shell.callsBefore);
      if (!check(JSON.stringify(paneSent) === JSON.stringify([{ op: "update", id: shell.paneFrom, content: shell.paneText }]) && store.model.byId[shell.paneFrom].content === shell.paneText, "the typed text was saved for its own task (" + JSON.stringify(paneSent) + ")")) return;
      // A draft that can't be sent (a deadline that isn't a day), then
      // another task: the list's error line says why, nothing is sent.
      big5.editor.deadlineField.focusInput();
      // The task may already have a deadline, and a full field takes no
      // more keys: select it, so the typed day replaces it.
      ev.keyClick(Qt.Key_A, Qt.ControlModifier, -1);
      for (var d5 of "2026-02-30") ev.keyClickChar(d5, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(big5.editor.errorOf("deadline") === "Enter a deadline as YYYY-MM-DD.", "the bad deadline is caught in the pane")) return;
      var badFrom = big5.paneTask;
      var thirdRow = shell.builtRows(big5).find(function(r) { return r.entry.id !== badFrom; });
      var thirdSurface = shell.find(thirdRow, "taskSurface");
      ev.mouseClick(thirdSurface, thirdSurface.width * 0.6, thirdSurface.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(big5.paneTask === thirdRow.entry.id && store.error === "Enter a deadline as YYYY-MM-DD." && shell.calls("apply").length === shell.callsBefore + 1, "the unsendable draft is said on the list's line (" + JSON.stringify(store.error) + ")")) return;
      store.error = "";
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(big5.editor.contentField.inputActiveFocus, "Tab into the pane again")) return;
      shell.draftThenComplete(big5, "title ring", function() {
      shell.draftThenComplete(big5, "ring", function() {
      shell.listSpace(big5, function() {
      shell.pasteStaysWithItsTask(big5, function() {
      shell.paneKeys(big5, function() {
      shell.paneCompleted(big5, function() {
      // Typed again, then the Week view from the rail: saved as the pane goes.
      big5.editor.contentField.focusInput();
      shell.paneFrom = big5.paneTask;
      shell.paneText = store.model.byId[shell.paneFrom].content + " too";
      var paneChange2 = {};
      paneChange2[shell.paneFrom] = { content: shell.paneText };
      var paneResults2 = {};
      paneResults2[shell.paneFrom] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(paneChange2), { results: paneResults2 })));
      shell.callsBefore = shell.calls("apply").length;
      big5.editor.contentField.cursorPosition = big5.editor.contentField.text.length;
      for (var p2 of " too") ev.keyClickChar(p2, Qt.NoModifier, -1);
      // The Week view, from the rail: four columns.
      var weekEntry = shell.find(big5, "rail-week");
      ev.mouseClick(weekEntry, weekEntry.width / 2, weekEntry.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(big5.weekShown && !big5.editor.visible && !big5.blocked, "the Week view; the pane went, the keys with the list")) return;
      });
      });
      });
      });
      });
      });
      break;
"""
