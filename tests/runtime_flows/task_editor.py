"""Open the task editor, edit fields and recover from rejected or stale replies."""

MEMBERS = r"""
  // A property section's value row text (its words), "" when hidden.
  function valueText(editor, name) {
    var row = shell.find(editor, name);
    return row && row.visible ? row.text : "";
  }
  // The editor's apply requests since `from`, as their update commands.
  function updatesSince(from) {
    return shell.calls("apply").slice(from).map(function(line) { return JSON.parse(line.slice("apply ".length)).commands[0]; });
  }
  // A save reply for t4 with these fields (the helper reads it as it answers).
  function t4Reply(fields) {
    shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: fields }), { results: { t4: "ok" } })));
  }
  // A move Todoist refuses, picked from the keys (Space on the place, the
  // Project control): why and Retry on one line right under the control
  // (the page's band, the pane's header), inside the editor's width, and
  // above the form, which doesn't scroll it; Tab from the control reaches
  // Retry before the task's fields (in Small after Open in Todoist); Retry
  // sends the same move again and the line goes. `now`: the snapshot's
  // changes that keep the task where it is; `pick`: the menu's entry;
  // `after`: the changes once it moved (the move's update). Then done().
  function failedMove(editor, now, pick, after, done) {
    var store = Plugin.TodoStore;
    var id = editor.taskId;
    var line = shell.find(editor, "placeError");
    var error = shell.find(line, "settingsErrorText");
    var retry = error.parent.children.find(function(item) { return item.label === "Retry"; });
    var scroll = shell.find(editor, "editorScroll");
    var head = shell.find(editor, editor.pane ? "paneHeader" : "editorBand");
    var y = function(item) { return item.mapToItem(editor, 0, 0).y; };
    var x = function(item) { return item.mapToItem(editor, 0, 0).x; };
    var update = [Object.assign({ op: "update", id: id }, after[id])];
    var refused = {};
    refused[id] = { code: "HTTP", error: "Todoist answered HTTP %1.\u001f502" };
    shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(now), { results: refused })));
    var from = shell.calls("apply").length;
    editor.placeButton.forceActiveFocus();
    ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
    var at = editor.menu.entries.findIndex(function(entry) { return entry.text === pick; });
    if (!check(editor.menu.opened && editor.menu.currentIndex >= 0 && editor.menu.entries[editor.menu.currentIndex].checked && at >= 0, "Space on the place: the move menu, on the task's place (" + editor.menu.currentIndex + ")")) return;
    editor.menu.activate(at);
    wait.waitFor(function() { return shell.calls("apply").length === from + 1 && !store.busy && !editor.saving; }, 15000, function(ok) {
      var sent = shell.updatesSince(from);
      if (!check(ok && JSON.stringify(sent) === JSON.stringify(update) && line.visible && error.text === "Todoist answered HTTP 502." && retry.visible, "a refused move: why and Retry under the place (" + JSON.stringify([line.visible, error.text, sent]) + ")")) return;
      if (!check(x(error) >= -0.5 && x(error) + error.width <= editor.width + 0.5 && x(retry) >= -0.5 && x(retry) + retry.width <= editor.width + 0.5 && x(retry) >= x(error) + error.paintedWidth - 0.5, "the why and Retry inside the editor's width (" + JSON.stringify([x(error), error.width, x(retry), retry.width, editor.width]) + ")")) return;
      if (!check(Math.abs(y(line) - (y(head) + head.height)) <= 1 && Math.abs(y(scroll) - (y(line) + line.height)) <= 1 && error.mapToItem(editor, 0, 0).y >= y(line) && shell.find(editor, "section-due").mapToItem(editor, 0, 0).y > y(line) + line.height, "the line right under the place, the form below it (" + JSON.stringify([y(head) + head.height, y(line), line.height, y(scroll)]) + ")")) return;
      // Tab from the control: Retry, before the task's fields (in Small
      // the band's Open in Todoist comes first, as it shows).
      editor.placeButton.forceActiveFocus();
      var tabbed = [];
      for (var tab = 0; tab < 2 && !retry.activeFocus; tab++) {
        ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
        var at = editor.Window.window.activeFocusItem;
        tabbed.push(at === retry ? "Retry" : at ? at.objectName : "");
      }
      if (!check(JSON.stringify(tabbed) === JSON.stringify(editor.pane ? ["Retry"] : ["editOpen", "Retry"]), "Tab from the place: Retry (" + JSON.stringify(tabbed) + ")")) return;
      var moved = {};
      moved[id] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(after), { results: moved })));
      ev.mouseClick(retry, retry.width / 2, retry.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return shell.calls("apply").length === from + 2 && !store.busy && !editor.saving; }, 15000, function(ok2) {
        var again = shell.updatesSince(from);
        if (!check(ok2 && JSON.stringify(again) === JSON.stringify(update.concat(update)) && !line.visible && Math.abs(y(scroll) - (y(head) + head.height)) <= 1 && editor.placeLabel === pick, "Retry sent the same move; the line went (" + JSON.stringify(again) + ")")) return;
        done();
      });
    });
  }
  // Two saves of one field before the first reply (both held, then the
  // first passed while the second waits): each reply is matched to its own
  // request, and each edit builds on the one in flight. Then `done`.
  function racingSaves(view, done) {
    var store = Plugin.TodoStore;
    var editor = view.editor;
    var from = shell.calls("apply").length;
    shell.hold("apply");
    shell.t4Reply({ content: "One", priority: 4, labels: ["code", "calls"] });
    editor.contentField.focusInput();
    editor.contentField.selectAll();
    for (var c1 of "One") ev.keyClickChar(c1, Qt.NoModifier, -1);
    ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
    for (var c2 of " Two") ev.keyClickChar(c2, Qt.NoModifier, -1);
    ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
    if (!check(Object.keys(editor.pending).length === 2, "two saves of the text in flight")) return;
    shell.passFirst("apply", function(ok) {
      // The first reply: Todoist has "One"; the newer text stays, still tracked.
      var left = Object.keys(editor.pending).length;
      if (!check(ok && left === 1 && store.model.byId.t4.content === "One" && editor.contentField.text === "One Two" && editor.newest("content") > 0, "the first reply kept the newer text (" + JSON.stringify([left, editor.contentField.text]) + ")")) return;
      shell.t4Reply({ content: "One Two", priority: 4, labels: ["code", "calls"] });
      shell.release("apply");
      wait.waitFor(function() { return Object.keys(editor.pending).length === 0 && !store.busy; }, 15000, function(ok2) {
        var sent = shell.updatesSince(from).map(function(command) { return command.content; });
        if (!check(ok2 && JSON.stringify(sent) === JSON.stringify(["One", "One Two"]) && editor.contentField.text === "One Two" && editor.errorOf("content") === "" && !editor.dirty("content"), "both replies: the field shows the newest (" + JSON.stringify([sent, editor.contentField.text]) + ")")) return;
        // Leaving the field sends nothing more.
        editor.openField("deadline");
        if (!check(shell.calls("apply").length === from + 2, "the next blur sent nothing")) return;
        // Two labels removed before the first reply: the second keeps the first off.
        var from2 = shell.calls("apply").length;
        shell.hold("apply");
        shell.t4Reply({ content: "One Two", priority: 4, labels: ["calls"] });
        // The chip's × by the pointer: it removes the label, the section's menu stays shut.
        var codeX = shell.find(shell.find(editor, "label-code"), "removeLabel");
        ev.mouseClick(codeX, codeX.width / 2, codeX.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(!editor.menu.opened, "the × didn't open the label menu")) return;
        if (!check(shell.find(editor, "label-code") === null && shell.find(editor, "label-calls") !== null, "the chips show the list in flight")) return;
        shell.find(shell.find(editor, "label-calls"), "removeLabel").clicked();
        shell.passFirst("apply", function(ok3) {
          var left3 = Object.keys(editor.pending).length;
          if (!check(ok3 && left3 === 1 && shell.find(editor, "label-code") === null && shell.find(editor, "label-calls") === null, "the first reply didn't bring a label back (" + left3 + " saves in flight)")) return;
          shell.t4Reply({ content: "One Two", priority: 4, labels: [] });
          shell.release("apply");
          wait.waitFor(function() { return Object.keys(editor.pending).length === 0 && !store.busy; }, 15000, function(ok4) {
            var lists = shell.updatesSince(from2).map(function(command) { return command.labels; });
            if (!check(ok4 && JSON.stringify(lists) === JSON.stringify([["calls"], []]) && store.model.byId.t4.labels.length === 0, "each removal built on the one in flight (" + JSON.stringify(lists) + ")")) return;
            done();
          });
        });
      });
    });
  }
  // A field's baseline comes from what Todoist confirmed and the saves in
  // flight. t4 holds "One Two" before and after. Then `done`.
  function baselineSaves(view, done) {
    var store = Plugin.TodoStore;
    var editor = view.editor;
    var from = shell.calls("apply").length;
    // Only a trailing space added: nothing to send; the field shows the
    // task's text again and follows Todoist (untouched).
    editor.contentField.focusInput();
    editor.contentField.cursorPosition = editor.contentField.text.length;
    ev.keyClickChar(" ", Qt.NoModifier, -1);
    editor.openField("deadline");
    if (!check(shell.calls("apply").length === from && editor.contentField.text === "One Two" && !editor.touched("content"), "a space at the end is no change; the field shows the task (" + JSON.stringify(editor.contentField.text) + ")")) return;
    var t4 = { content: "One Two", priority: 4, labels: [] };
    store.snapshot = shell.snapshotWith({ t4: Object.assign({}, t4, { content: "Renamed elsewhere" }) });
    if (!check(editor.contentField.text === "Renamed elsewhere", "after the no-op save the field follows Todoist (" + JSON.stringify(editor.contentField.text) + ")")) return;
    store.snapshot = shell.snapshotWith({ t4: t4 });
    if (!check(editor.contentField.text === "One Two" && !editor.touched("content"), "and back")) return;
    // Sent B, then C, edited back to B, both refused: B differs from what
    // Todoist holds, so it stays a change and the next blur sends it.
    shell.put("slow-apply", "0.6");
    shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: t4 }), { results: { t4: { code: "HTTP", error: "Todoist answered HTTP %1.\u001f500" } } })));
    editor.contentField.focusInput();
    for (var draft of ["Bee", "Cee", "Bee"]) {
      editor.contentField.selectAll();
      for (var c of draft) ev.keyClickChar(c, Qt.NoModifier, -1);
      if (Object.keys(editor.pending).length < 2) ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
    }
    if (!check(Object.keys(editor.pending).length === 2, "two saves in flight, a third draft typed")) return;
    wait.waitFor(function() { return Object.keys(editor.pending).length === 0 && !store.busy; }, 15000, function(ok) {
      if (!check(ok && editor.contentField.text === "Bee" && editor.errorOf("content") !== "" && editor.dirty("content"), "both refused: the draft stays a change (" + JSON.stringify([editor.contentField.text, editor.errorOf("content"), editor.dirty("content")]) + ")")) return;
      shell.put("slow-apply", "");
      shell.t4Reply(Object.assign({}, t4, { content: "Bee" }));
      var from2 = shell.calls("apply").length;
      editor.openField("deadline");
      wait.waitFor(function() { return Object.keys(editor.pending).length === 0 && !store.busy && shell.calls("apply").length === from2 + 1; }, 15000, function(ok2) {
        var sent = shell.updatesSince(from2).map(function(command) { return command.content; });
        if (!check(ok2 && JSON.stringify(sent) === JSON.stringify(["Bee"]) && editor.contentField.text === "Bee" && editor.errorOf("content") === "", "the blur sent the kept draft (" + JSON.stringify([sent, editor.contentField.text]) + ")")) return;
        // Back to "One Two" for the steps after.
        shell.t4Reply(t4);
        editor.contentField.focusInput();
        editor.contentField.selectAll();
        for (var c2 of "One Two") ev.keyClickChar(c2, Qt.NoModifier, -1);
        ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
        wait.waitFor(function() { return Object.keys(editor.pending).length === 0 && !store.busy; }, 15000, function(ok3) {
          if (!check(ok3 && store.model.byId.t4.content === "One Two" && editor.contentField.text === "One Two", "t4 is One Two again")) return;
          done();
        });
      });
    });
  }
  // The editor's context menus (Small's page, t7 open): a one-line field
  // that saves and closes when its edit ends, and the description, which
  // saves; back to the list, then done().
  function editorMenus(view, done) {
    view.openTask("t7", true);
    wait.waitFor(function() { var d = Plugin.TodoStore.description; return view.pageShown && view.editor.taskId === "t7" && d.id === "t7" && d.state === "ready" && view.editor.descriptionField.enabled; }, 15000, function(ok) {
      if (!check(ok, "t7 open in the editor, its description read")) return;
      var ed = view.editor;
      shell.contextPaste(ed, [
        { name: "dueField", open: "due" },
        { name: "descriptionField", open: "" }
      ], function() {
        shell.editorRefusedPastes(ed, function() {
          shell.menuLeave(ed, function() {
            view.editor.back();
            done();
          });
        });
      });
    });
  }
  // A paste each of the editor's text fields refuses: why shows under the
  // field, without Retry (nothing was sent). Then done().
  function editorRefusedPastes(ed, done) {
    var fields = [
      { name: "the title", field: ed.contentField, line: "contentError", focus: function() { ed.contentField.focusInput(); } },
      { name: "the description", field: ed.descriptionField, line: "descriptionError", focus: function() { ed.descriptionField.focusInput(); } },
      { name: "the Date field", field: ed.dueField, line: "section-due", focus: function() { ed.openField("due"); } },
      { name: "the Deadline field", field: ed.deadlineField, line: "section-deadline", focus: function() { ed.openField("deadline"); } }
    ];
    var next = function(i) {
      if (i === fields.length) { done(); return; }
      var f = fields[i];
      var part = function(name) { return function() { return shell.find(shell.find(ed, f.line), name); }; };
      f.focus();
      shell.refusedPaste(f.name, f.field, part("fieldErrorText"), part("fieldRetry"), function() { next(i + 1); });
    };
    next(0);
  }
  // A right-click on an editor field opens its context menu: the menu takes
  // the keys, but the field stays open and nothing is saved; the menu's
  // Paste lands in it (the stand-in clipboard reads "folder"); Esc drops it.
  function contextPaste(ed, fields, done) {
    if (!fields.length) { done(); return; }
    var f = fields[0];
    var field = ed[f.name];
    if (f.open) ed.openField(f.open); else field.focusInput();
    field.cursorPosition = field.text.length;
    var before = field.text;
    var calls = shell.calls("apply").length;
    var editor = field.editorItem;
    var menu = editor.Controls.ContextMenu.menu;
    var still = function() { return field.visible && (!f.open || ed.opened === f.open) && Object.keys(ed.pending).length === 0 && shell.calls("apply").length === calls; };
    // The opened field is laid out by the next frame: click what is drawn.
    shell.afterFrame(field, function() {
    ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.RightButton, Qt.NoModifier, -1);
    wait.waitFor(function() { return menu.opened; }, 5000, function(ok) {
      if (!check(ok && !field.inputActiveFocus && still(), f.name + ": the context menu has the keys, the field stays open, nothing saved (" + JSON.stringify([ok, field.visible, ed.opened, Object.keys(ed.pending)]) + ")")) return;
      var paste = null;
      for (var i = 0; i < menu.count; i++)
        if (menu.itemAt(i) && menu.itemAt(i).text === "Paste") paste = menu.itemAt(i);
      if (!check(paste && paste.enabled, f.name + ": the menu has Paste")) return;
      ev.mouseClick(paste, paste.width / 2, paste.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return !menu.visible && !field.pasteRunning && field.text !== before; }, 10000, function(pasted) {
        if (!check(pasted && field.text === before + "folder" && field.inputActiveFocus && still(), f.name + ": the menu's Paste landed in the open field, nothing saved (" + JSON.stringify([field.text, field.pasteError, ed.opened, Object.keys(ed.pending)]) + ")")) return;
        ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
        if (!check(field.text === before && shell.calls("apply").length === calls && (!f.open || ed.opened === ""), f.name + ": Esc dropped the paste, nothing sent (" + JSON.stringify([field.text, ed.opened]) + ")")) return;
        shell.contextPaste(ed, fields.slice(1), done);
      });
    });
    });
  }
  // From the Date field's menu, a press on the title: the edit ends there
  // (the untouched field closes, nothing to send), the title has the keys.
  function menuLeave(ed, done) {
    ed.openField("due");
    var editor = ed.dueField.editorItem;
    var menu = editor.Controls.ContextMenu.menu;
    var calls = shell.calls("apply").length;
    shell.afterFrame(ed.dueField, function() {
    ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.RightButton, Qt.NoModifier, -1);
    wait.waitFor(function() { return menu.opened; }, 5000, function(ok) {
      if (!check(ok && ed.opened === "due", "the Date field's menu is open")) return;
      var title = ed.contentField.editorItem;
      var menuLeft = menu.contentItem.mapToItem(title, 0, 0).x;
      ev.mouseClick(title, menuLeft > 12 ? 6 : title.width - 6, title.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return !menu.visible && ed.opened === ""; }, 5000, function(left) {
        if (!check(left && ed.contentField.inputActiveFocus && shell.calls("apply").length === calls, "a press on the title from the menu closed the Date field (" + JSON.stringify([menu.visible, ed.opened]) + ")")) return;
        done();
      });
    });
    });
  }
  // A property section's click target (its caption and value).
  function sectionBox(editor, name) {
    return shell.find(shell.find(editor, name), "sectionBox");
  }
  // The section whose click target has the keys ("" for none).
  function focusedSection(editor) {
    var focused = editor.Window.window.activeFocusItem;
    if (focused && focused.objectName === "sectionBox")
      for (var at = focused; at; at = at.parent)
        if (String(at.objectName).indexOf("section-") === 0) return at.objectName;
    return focused ? String(focused.objectName) : "";
  }
"""

GATES = r"""
    case 69: return [function() { return one.opened && view && view.active && view.pref("afterAdd") === "close" && shell.builtRows(view).some(function(r) { return r.entry.id === "t4"; }); }, 10000, "the popup for the editor"];
    case 70: return [function() { return view.pageShown && store.description.state === "ready" && store.description.id === "t4"; }, 15000, "the editor page with the description"];
    case 71: return [function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy && !view.editor.saving; }, 15000, "the text saved"];
    case 72: return [function() { return shell.calls("apply").length === shell.callsBefore + 2 && !store.busy && !view.editor.saving; }, 15000, "the refused date"];
    case 73: return [function() { return shell.calls("apply").length === shell.callsBefore + 3 && !store.busy && !view.editor.saving; }, 15000, "the date sent again"];
    case 74: return [function() { return shell.calls("apply").length === shell.callsBefore + 4 && !store.busy && !view.editor.saving; }, 15000, "the priority saved"];
    case 75: return [function() { return view.pageShown && store.description.state === "error"; }, 15000, "the failed description read"];
    case 76: return [function() { return store.description.state === "ready"; }, 15000, "the description read again"];
    case 77: return [function() { return store.current !== null && store.current.command === "task" && shell.held("task"); }, 15000, "the description read is held"];
    case 78: return [function() { return !store.busy; }, 15000, "the late reply came"];
    case 79: return [function() { return store.description.state === "ready" && store.description.id === "t7"; }, 15000, "t7's description"];
    case 80: return [function() { return view.active && !view.wide && !view.pageShown; }, 20000, "Small's list again"];
"""

STEPS = r"""
    case 69:
      // The editor page (Small): a click on a task opens it, not Todoist.
      var t4row = shell.builtRows(view).find(function(r) { return r.entry.id === "t4"; });
      var t4surface = shell.find(t4row, "taskSurface");
      shell.openedBefore = shell.opened().length;
      shell.callsBefore = shell.calls("task").length;
      ev.mouseClick(t4surface, t4surface.width * 0.6, t4surface.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(view.pageShown && view.editingTask === "t4", "a click opens the task on the editor page")) return;
      break;
    case 70:
      var editor = view.editor;
      if (!check(shell.opened().length === shell.openedBefore, "nothing opened in Todoist")) return;
      if (!check(!view.band.visible && editor.visible && shell.find(editor, "editorBand").compactTitle === "Work › Review" && !view.footer.visible, "the page: the task's place as the title, no band, no footer (" + shell.find(editor, "editorBand").compactTitle + ")")) return;
      if (!check(shell.calls("task").length === shell.callsBefore + 1 && JSON.parse(shell.calls("task").pop().slice("task ".length)).id === "t4", "the description is read with the task command")) return;
      if (!check(editor.contentField.text === "Review **pull request** #482" && editor.descriptionField.text === "Check the tests\nthen merge" && editor.descriptionField.enabled, "the fields hold the task: the raw text, the description (" + JSON.stringify([editor.contentField.text, editor.descriptionField.text]) + ")")) return;
      if (!check(shell.valueText(editor, "dueRow") === "Today 14:00" && !editor.dueField.visible, "the date in the panel's words, the field closed (" + shell.valueText(editor, "dueRow") + ")")) return;
      if (!check(editor.dueField.text === "today 14:00", "the Date field holds Todoist's words for it (" + JSON.stringify(editor.dueField.text) + ")")) return;
      if (!check(shell.valueText(editor, "editPriority") === "P3", "P3 is the task's priority (the API's 2)")) return;
      // It reads like the task: the title, each value with its caption at
      // the row's end, an empty row saying what a click adds, no help text
      // and no form buttons (the description is a field).
      var shown = shell.visibleTexts(editor);
      // The place once, in the band (its Project control).
      var expected = ["Work › Review", "Review pull request #482", "Date", "Today 14:00", "Add deadline", "Priority", "P3", "Labels", "@code"];
      if (!check(JSON.stringify(shown) === JSON.stringify(expected), "the page shows the task, no help text (" + JSON.stringify(shown) + ")")) return;
      // At rest the title reads as the list shows it, in the field's place
      // and font; the field holds Todoist's raw text under it.
      var title = editor.contentField;
      var titleText = shell.find(editor, "editTitleText");
      var atRest = function() { return titleText.visible && Qt.colorEqual(title.color, "transparent"); };
      if (!check(atRest() && titleText.text === "Review pull request #482" && titleText.text === store.model.byId.t4.text && title.text === "Review **pull request** #482", "at rest: the title as the list shows it (" + JSON.stringify([titleText.text, title.text]) + ")")) return;
      if (!check(Math.abs(titleText.mapToItem(editor, 0, 0).y - title.mapToItem(editor, 0, 0).y) < 1 && Math.abs(titleText.height - title.height) < 1 && titleText.leftPadding === title.leftPadding && titleText.font.pixelSize === title.font.pixelSize && titleText.font.weight === title.font.weight, "in the field's place and font")) return;
      // A click on it: the raw text, the caret in it; leaving: rendered
      // again (nothing sent); Shift+Tab back: the raw text.
      var applyBefore = shell.calls("apply").length;
      ev.mouseClick(titleText, titleText.width / 3, titleText.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(title.inputActiveFocus && !atRest() && Qt.colorEqual(title.color, title.foreground) && title.cursorPosition > 0 && title.cursorPosition <= title.text.length, "a click: the raw text with the caret (" + title.cursorPosition + ")")) return;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(editor.descriptionField.inputActiveFocus && atRest() && titleText.text === "Review pull request #482" && shell.calls("apply").length === applyBefore, "Tab away: rendered again, nothing sent")) return;
      ev.keyClick(Qt.Key_Tab, Qt.ShiftModifier, -1);
      if (!check(title.inputActiveFocus && !atRest(), "Shift+Tab back: the raw text")) return;
      // A save refused at once (a line break): the raw text, without the
      // keys too; Esc drops it, and leaving shows it rendered.
      title.text = "Review **pull request**\n#482";
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(!title.inputActiveFocus && editor.errorOf("content") !== "" && shell.find(editor, "contentError").visible && !atRest(), "a refused title: the raw text with its error")) return;
      ev.keyClick(Qt.Key_Tab, Qt.ShiftModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(title.text === "Review **pull request** #482" && editor.errorOf("content") === "" && atRest() && view.pageShown, "Esc dropped it; rendered again")) return;
      // A change not saved (the field holds it without the keys): the raw text.
      title.text = "Review **it**";
      if (!check(editor.touched("content") && !atRest(), "an unsaved change: the raw text")) return;
      editor.revert("content");
      if (!check(atRest() && shell.calls("apply").length === applyBefore, "reverted: rendered, nothing sent")) return;
      // The task text: only it is sent.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { content: "Review the **PR**" } }), { results: { t4: "ok" } })));
      shell.callsBefore = shell.calls("apply").length;
      editor.contentField.focusInput();
      editor.contentField.selectAll();
      for (var e1 of "Review the **PR**") ev.keyClickChar(e1, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(editor.saving && shell.find(editor, "editorBand").saving, "Saving… while it runs")) return;
      if (!check(title.inputActiveFocus && !atRest(), "Enter keeps the keys: the raw text")) return;
      // Leaving while it saves: what the field holds, rendered (Todoist
      // still has the old title).
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(editor.saving && atRest() && titleText.text === "Review the PR" && store.model.byId.t4.content === "Review **pull request** #482", "left while it saves: the field's text, rendered (" + titleText.text + ")")) return;
      break;
    case 71:
      var editor1 = view.editor;
      var sent1 = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
      if (!check(JSON.stringify(sent1) === JSON.stringify({ commands: [{ op: "update", id: "t4", content: "Review the **PR**" }], expected_account: "1" }), "only the text was sent (" + JSON.stringify(sent1) + ")")) return;
      if (!check(editor1.contentField.text === "Review the **PR**" && store.model.byId.t4.content === "Review the **PR**" && shell.find(editor1, "editTitleText").text === "Review the PR" && editor1.errorOf("content") === "" && !editor1.saving, "saved: the field shows Todoist's value")) return;
      // The band's empty space, between the place and Open in Todoist: a
      // click there takes the keys from a field and leaves them in the page
      // (its key home); nothing is sent.
      var bandPlace = editor1.placeButton;
      var bandOpen = shell.find(editor1, "editOpen");
      var bandFrom = bandPlace.mapToItem(editor1, bandPlace.width, 0).x;
      var bandTo = bandOpen.mapToItem(editor1, 0, 0).x;
      var bandY = bandOpen.mapToItem(editor1, 0, bandOpen.height / 2).y;
      var applied = shell.calls("apply").length;
      editor1.contentField.focusInput();
      ev.mouseClick(editor1, (bandFrom + bandTo) / 2, bandY, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(bandTo - bandFrom > 2 * Kit.FoamyStyle.gap && !editor1.contentField.inputActiveFocus && editor1.activeFocus && view.pageShown && !editor1.menu.opened && shell.calls("apply").length === applied, "a click on the band's empty space took the keys to the page (" + JSON.stringify([bandFrom, bandTo, editor1.contentField.inputActiveFocus, editor1.activeFocus]) + ")")) return;
      // No deadline: the row says "Add deadline" (no caption); a click
      // opens the deadline picker (no This weekend). A typed deadline that
      // isn't a day: said at once, nothing sent, the row's field open with
      // it; Esc drops it and closes the field.
      var deadlineSection = shell.find(editor1, "section-deadline");
      var deadlineEmpty = shell.find(deadlineSection, "sectionEmpty");
      var deadlineBox = shell.find(deadlineSection, "sectionBox");
      if (!check(deadlineEmpty.visible && deadlineEmpty.text === "Add deadline" && !shell.find(deadlineSection, "sectionCaption").visible && deadlineBox.Accessible.name === "Add deadline" && shell.valueText(editor1, "deadlineRow") === "" && !editor1.deadlineField.visible, "no deadline: the row says Add deadline")) return;
      // The row is one click target, as in Todoist: the pointer over its
      // words lights all of it, a click there opens the picker.
      ev.mouseMove(deadlineEmpty, 4, deadlineEmpty.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      if (!check(deadlineBox.lit && !shell.sectionBox(editor1, "section-due").lit, "hover lights the whole section, alone")) return;
      ev.mouseClick(deadlineEmpty, 4, deadlineEmpty.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var deadlinePicker = editor1.deadlineDatePicker;
      var deadlineTexts = deadlinePicker.menu.entries.map(function(e) { return e.text; });
      if (!check(deadlinePicker.opened && deadlinePicker.field.inputActiveFocus && JSON.stringify(deadlineTexts) === JSON.stringify(["Today", "Tomorrow", "Next week", "No deadline"]) && deadlinePicker.grid.title === "November 2026", "a click on the row opened the deadline picker, the caret in its field (" + JSON.stringify(deadlineTexts) + ")")) return;
      for (var d1 of "2026-02-30") ev.keyClickChar(d1, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      var deadlineError = shell.find(deadlineSection, "fieldErrorText");
      if (!check(!deadlinePicker.opened && deadlineError.visible && deadlineError.text === "Enter a deadline as YYYY-MM-DD." && shell.calls("apply").length === shell.callsBefore + 1 && editor1.deadlineField.visible && editor1.deadlineField.text === "2026-02-30" && editor1.deadlineField.inputActiveFocus, "a bad deadline is caught before sending, the row's field open with it")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(editor1.deadlineField.text === "" && !deadlineError.visible && !editor1.deadlineField.visible && deadlineBox.activeFocus && view.pageShown, "Esc dropped the change, closed the field, the keys on its section")) return;
      // A save Todoist refuses: the error under the date, with Retry, the text kept.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { content: "Review the **PR**" } }), { results: { t4: { code: "HTTP", error: "Todoist answered HTTP %1.\u001f500" } } })));
      var dueRow1 = shell.find(editor1, "dueRow");
      // Date: a click opens the picker (as the list's): the quick picks with
      // their weekday, the task's day checked, its month.
      ev.mouseClick(dueRow1, dueRow1.width / 2, dueRow1.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var duePicker = editor1.datePicker;
      var dueTexts = duePicker.menu.entries.map(function(e) { return e.text + (e.detail ? " " + e.detail : "") + (e.checked ? " ✓" : ""); });
      if (!check(duePicker.opened && editor1.menuOpen && JSON.stringify(dueTexts) === JSON.stringify(["Today Wed ✓", "Tomorrow Thu", "This weekend Sat", "Next week Sun 22 Nov", "No date"]) && duePicker.grid.selectedKey === shell.today, "the date row opens the picker (" + JSON.stringify(dueTexts) + ")")) return;
      // Tomorrow: the row says so at once (the time kept); undone here.
      duePicker.menu.activate(1);
      if (!check(!duePicker.opened && store.moves.t4 === Model.addDays(shell.today, 1) && shell.valueText(editor1, "dueRow") === "Tomorrow 14:00", "Tomorrow from the editor: the row says Tomorrow 14:00 (" + shell.valueText(editor1, "dueRow") + ")")) return;
      store.undo("t4");
      // A day of the month moves it too, the time kept; undone here.
      ev.mouseClick(dueRow1, dueRow1.width / 2, dueRow1.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      duePicker.grid.dayActivated("2026-11-27");
      if (!check(!duePicker.opened && store.moves.t4 === "2026-11-27", "a day of the month moves the task (" + JSON.stringify(store.moves) + ")")) return;
      store.undo("t4");
      // From the keys a menu starts on the current choice: Enter twice
      // keeps P3 (it used to set P1).
      shell.sectionBox(editor1, "section-priority").forceActiveFocus();
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      var priorityAt = editor1.menu.currentIndex;
      if (!check(editor1.menu.opened && priorityAt >= 0 && editor1.menu.entries[priorityAt].text === "P3", "Enter on Priority: the menu starts on P3 (" + priorityAt + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      // Words in the picker's field: Enter saves them, as the row's field would.
      ev.mouseClick(dueRow1, dueRow1.width / 2, dueRow1.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(duePicker.opened && duePicker.field.inputActiveFocus && duePicker.field.text === "today 14:00" && duePicker.field.selectionStart === 0 && duePicker.field.selectionEnd === 11, "the picker opens with Todoist's words in its field, selected (" + JSON.stringify(duePicker.field.text) + ")")) return;
      for (var n1 of "next monday") ev.keyClickChar(n1, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      break;
    case 72:
      var editor2 = view.editor;
      var sent2 = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
      if (!check(JSON.stringify(sent2) === JSON.stringify({ commands: [{ op: "update", id: "t4", due_string: "next monday" }], expected_account: "1" }), "Enter in the picker's field saved the date alone (" + JSON.stringify(sent2) + ")")) return;
      var dueBlock = shell.find(editor2, "section-due");
      if (!check(shell.find(dueBlock, "fieldErrorText").text === "Todoist answered HTTP 500." && shell.find(dueBlock, "fieldRetry").visible && editor2.dueField.text === "next monday", "refused: why, Retry, the text kept")) return;
      if (!check(!editor2.dueField.visible && shell.valueText(editor2, "dueRow") === "next monday", "the field closed; the row shows the kept text (" + shell.valueText(editor2, "dueRow") + ")")) return;
      if (!check(store.error === "", "the list's error line stays clear (" + store.error + ")")) return;
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { content: "Review the **PR**", due: Fixtures.due("2026-11-23", false, "next monday") } }), { results: { t4: "ok" } })));
      shell.find(dueBlock, "fieldRetry").clicked();
      break;
    case 73:
      var editor3 = view.editor;
      if (!check(shell.calls("apply").length === shell.callsBefore + 3 && editor3.errorOf("due") === "" && editor3.dueField.text === "next monday" && shell.valueText(editor3, "dueRow") === "Monday", "Retry sent it again; saved (" + shell.valueText(editor3, "dueRow") + ")")) return;
      // Priority: Enter on its row opens the menu of the four; a pick sends
      // it alone (P1 is the API's 4).
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { content: "Review the **PR**", priority: 4 } }), { results: { t4: "ok" } })));
      // Tab as it shows: Back, the place (the Project control), Open in
      // Todoist, then the task: the ring, the title, the description, one
      // cursor stop per section in order, then the label chips' ×.
      editor3.backButton.forceActiveFocus();
      var stops = [];
      for (var tab = 0; tab < 10; tab++) {
        ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
        stops.push(editor3.descriptionField.inputActiveFocus ? "editDescription" : editor3.contentField.inputActiveFocus ? "editContent" : shell.focusedSection(editor3));
      }
      if (!check(JSON.stringify(stops) === JSON.stringify(["foamyTitleAction", "editOpen", "editRing", "editContent", "editDescription", "section-due", "section-deadline", "section-priority", "section-labels", "removeLabel"]), "Tab: the place after Back, then one stop per section (" + JSON.stringify(stops) + ")")) return;
      // A large account can reach every section with a bounded number of live rows.
      var savedSnapshot = store.snapshot;
      var largeSnapshot = Object.assign({}, savedSnapshot, { sections: savedSnapshot.sections.slice() });
      for (var n = 0; n < 120; n++)
        largeSnapshot.sections.push({ id: "extra-" + n, project_id: "work", name: "Section " + n, section_order: n + 10 });
      store.snapshot = largeSnapshot;
      editor3.openPlaceMenu(true);
      if (!check(editor3.menu.entries.length <= 34, "large project menus create at most one page of live entries")) return;
      var placeLabels = [];
      for (var page = 0; page < 10; page++) {
        var entries = editor3.menu.entries;
        placeLabels = placeLabels.concat(entries.map(function(entry) { return entry.text; }));
        var nextPage = entries.findIndex(function(entry) { return entry.text === "Next"; });
        if (nextPage < 0) break;
        editor3.menu.activate(nextPage);
      }
      if (!check(placeLabels.indexOf("Work › Section 119") >= 0 && editor3.menu.entries.some(function(entry) { return entry.text === "Back"; }), "the last section and the route back remain available")) return;
      editor3.menu.close();
      store.snapshot = savedSnapshot;
      // Enter starts on the current place; Esc returns focus to its button.
      editor3.placeButton.forceActiveFocus();
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      var placeAt = editor3.menu.currentIndex;
      if (!check(editor3.menu.opened && placeAt >= 0 && editor3.menu.entries[placeAt].text === "Work › Review" && editor3.menu.entries[placeAt].checked, "Enter on the place: the move menu, on Work › Review (" + placeAt + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!editor3.menu.opened && editor3.placeButton.activeFocus && view.pageShown, "Esc closed the menu, the keys on the place")) return;
      shell.sectionBox(editor3, "section-priority").forceActiveFocus();
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      var levels = editor3.menu.entries.map(function(entry) { return entry.text + (entry.checked ? "*" : ""); });
      if (!check(editor3.menu.opened && editor3.menuOpen && JSON.stringify(levels) === JSON.stringify(["P1", "P2", "P3*", "P4"]), "Enter on the priority opens the four, P3 checked (" + JSON.stringify(levels) + ")")) return;
      editor3.menu.activate(0);
      break;
    case 74:
      var editor4 = view.editor;
      var sent4 = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
      if (!check(JSON.stringify(sent4) === JSON.stringify({ commands: [{ op: "update", id: "t4", priority: 4 }], expected_account: "1" }) && shell.valueText(editor4, "editPriority") === "P1" && !editor4.menu.opened, "P1 sent alone (" + JSON.stringify(sent4) + ")")) return;
      // + at the Labels caption: the personal labels the task doesn't have; one picked sends the whole list.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { content: "Review the **PR**", priority: 4, labels: ["code", "calls"] } }), { results: { t4: "ok" } })));
      var plusLabel = shell.find(editor4, "addLabel");
      var labelsCaption = shell.find(shell.find(editor4, "section-labels"), "sectionCaption");
      ev.mouseClick(labelsCaption, 4, labelsCaption.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var offered = editor4.menu.entries.map(function(entry) { return entry.text; });
      if (!check(plusLabel.visible && shell.sectionBox(editor4, "section-labels").Accessible.name === "Add label" && editor4.menu.opened && JSON.stringify(offered) === JSON.stringify(["calls", "errand", "office", "Waiting on"]), "+ offers the personal labels the task lacks (" + JSON.stringify(offered) + ")")) return;
      editor4.menu.close();
      // Keep "calls" last so its real pick also exercises the full update below.
      var manyLabels = Array.from({ length: 100 }, function(_, n) { return { id: "extra-" + n, name: "A label " + n }; });
      manyLabels.push({ id: "calls", name: "calls" });
      store.snapshot = Object.assign({}, store.snapshot, { labels: manyLabels });
      ev.mouseClick(labelsCaption, 4, labelsCaption.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      for (var p = 0; p < manyLabels.length; p++) {
        var labelEntries = editor4.menu.entries;
        if (!check(labelEntries.length <= 34, "the label menu limits its live rows on every page, got " + labelEntries.length)) return;
        var nextLabels = labelEntries.findIndex(function(entry) { return entry.text === "Next"; });
        if (nextLabels < 0) break;
        editor4.menu.activate(nextLabels);
      }
      var finalLabel = editor4.menu.entries.findIndex(function(entry) { return entry.text === "calls"; });
      if (!check(finalLabel >= 0 && editor4.menu.entries.some(function(entry) { return entry.text === "Back"; }), "the last label is selectable and the previous page is reachable")) return;
      editor4.menu.activate(finalLabel);
      wait.waitFor(function() { return shell.calls("apply").length === shell.callsBefore + 5 && !store.busy && !editor4.saving; }, 15000, function(ok) {
        if (!check(ok, "the labels were saved")) return;
        var sentLabels = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
        if (!check(JSON.stringify(sentLabels) === JSON.stringify({ commands: [{ op: "update", id: "t4", labels: ["code", "calls"] }], expected_account: "1" }) && shell.find(editor4, "label-calls") !== null, "the whole list was sent (" + JSON.stringify(sentLabels) + ")")) return;
        shell.racingSaves(view, function() {
        shell.baselineSaves(view, function() {
          // Typed, then Back (no Enter): saved as the page closes.
          var from3 = shell.calls("apply").length;
          shell.t4Reply({ content: "One Two Three", priority: 4, labels: [] });
          editor4.contentField.focusInput();
          editor4.contentField.cursorPosition = editor4.contentField.text.length;
          for (var c3 of " Three") ev.keyClickChar(c3, Qt.NoModifier, -1);
          view.cursor.byKeys = true;
          ev.mouseClick(editor4.backButton, editor4.backButton.width / 2, editor4.backButton.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
          if (!check(!view.pageShown && !view.cursor.byKeys, "clicking Back closed the page without the keys' cursor border (" + JSON.stringify([view.pageShown, view.cursor.byKeys]) + ")")) return;
          wait.waitFor(function() { return shell.calls("apply").length === from3 + 1 && !store.busy; }, 15000, function(ok5) {
            var backSent = shell.updatesSince(from3);
            if (!check(ok5 && JSON.stringify(backSent) === JSON.stringify([{ op: "update", id: "t4", content: "One Two Three" }]), "Back saved the typed text (" + JSON.stringify(backSent) + ")")) return;
            view.openTask("t4", false);
            wait.waitFor(function() { return view.pageShown && store.description.state === "ready" && editor4.contentField.text === "One Two Three"; }, 15000, function(ok6) {
              if (!check(ok6, "the page again, with the saved text")) return;
              // Esc in a field without a change: back to the list, t4 under the keys' cursor.
              editor4.contentField.focusInput();
              ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
              var back4 = view.cursorRow();
              if (!check(!view.pageShown && back4 && back4.id === "t4" && view.cursor.byKeys && view.band.visible && !view.blocked, "Esc went back, t4 under the keys' cursor (" + JSON.stringify([back4 && back4.id, view.cursor.byKeys]) + ")")) return;
              if (!check(store.description.id === "", "the description went with the editor")) return;
              // Enter on the row: the page; a description read that fails says so, with Retry.
              shell.put("reply-task.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
              view.returnRequested();
              view.activateRequested(Qt.NoModifier);
            });
          });
        });
        });
      });
      break;
    case 75:
      var editor5 = view.editor;
      var descBlock = shell.find(editor5, "descriptionError");
      if (!check(!editor5.descriptionField.enabled && shell.find(descBlock, "fieldErrorText").text === "Can't reach Todoist. Check your connection." && shell.find(descBlock, "fieldRetry").visible, "the failed read: disabled, why, Retry")) return;
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t4", description: "Retried", truncated: false } }));
      shell.find(descBlock, "fieldRetry").clicked();
      break;
    case 76:
      if (!check(view.editor.descriptionField.text === "Retried" && view.editor.descriptionField.enabled, "Retry read it")) return;
      // A reply that comes after its editor closed is dropped. The read is
      // held until the editor has closed.
      shell.hold("task");
      view.editor.back();
      view.openTask("t5", true);
      break;
    case 77:
      view.closeTask();
      if (!check(store.description.id === "" && store.description.state === "", "closed: no description")) return;
      shell.release("task");
      break;
    case 78:
      if (!check(store.description.id === "" && store.description.state === "", "the late reply was dropped (" + JSON.stringify(store.description) + ")")) return;
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t7", description: "Seven", truncated: false } }));
      view.openTask("t7", true);
      break;
    case 79:
      // A reply for an earlier request (another task) changes nothing.
      store.handle({ command: "task", input: "", extra: { describe: "t7", request: store.descriptionRequest - 1 }, generation: store.generation }, 0, JSON.stringify({ ok: true, task: { id: "t7", description: "stale" } }));
      if (!check(store.description.text === "Seven" && view.editor.descriptionField.text === "Seven", "an earlier request's reply is ignored")) return;
      // A cut description with CRLF line ends never saves itself on leaving.
      var whole = store.description;
      store.description = { id: "t7", state: "ready", text: "Line one\r\nLine two", truncated: true };
      view.editor.commit();
      if (!check(!view.editor.dirty("description") && Object.keys(view.editor.pending).length === 0, "a cut description is never saved")) return;
      // Untouched CRLF text is not a change either.
      store.description = { id: "t7", state: "ready", text: "Line one\r\nLine two", truncated: false };
      view.editor.descriptionField.text = "Line one\nLine two";
      if (!check(!view.editor.dirty("description"), "CRLF read back as LF is no change")) return;
      // Ctrl+Enter and leaving the field send no untouched CRLF description.
      view.editor.descriptionField.focusInput();
      ev.keyClick(Qt.Key_Return, Qt.ControlModifier, -1);
      view.editor.contentField.focusInput();
      if (!check(Object.keys(view.editor.pending).length === 0, "Ctrl+Enter and the blur sent no untouched CRLF description")) return;
      store.description = whole;
      view.editor.descriptionField.text = "Seven";
      // Changed in Todoist while a field has the keys: untouched, the field
      // follows and leaving it sends nothing; typed in, the typed text stays.
      var ed = view.editor;
      ed.contentField.focusInput();
      var elsewhere = { content: "Call the dentist today" };
      store.snapshot = shell.snapshotWith({ t7: elsewhere });
      if (!check(ed.contentField.inputActiveFocus && ed.contentField.text === "Call the dentist today", "the untouched field with the keys follows Todoist (" + JSON.stringify(ed.contentField.text) + ")")) return;
      ed.openField("due");
      elsewhere.due = Fixtures.due(shell.today, false, "today");
      store.snapshot = shell.snapshotWith({ t7: elsewhere });
      if (!check(ed.dueField.text === "today", "the date follows too (" + JSON.stringify(ed.dueField.text) + ")")) return;
      ed.openField("deadline");
      elsewhere.deadline = "2026-12-01";
      store.snapshot = shell.snapshotWith({ t7: elsewhere });
      if (!check(ed.deadlineField.text === "2026-12-01", "the deadline follows too (" + JSON.stringify(ed.deadlineField.text) + ")")) return;
      ed.descriptionField.focusInput();
      store.description = { id: "t7", state: "ready", text: "Seven, from elsewhere", truncated: false };
      if (!check(ed.descriptionField.text === "Seven, from elsewhere", "the description follows too (" + JSON.stringify(ed.descriptionField.text) + ")")) return;
      ed.contentField.focusInput();
      if (!check(Object.keys(ed.pending).length === 0 && !store.busy, "leaving the untouched fields sent nothing back")) return;
      ed.contentField.cursorPosition = ed.contentField.text.length;
      for (var t7c of " now") ev.keyClickChar(t7c, Qt.NoModifier, -1);
      store.snapshot = shell.snapshotWith({ t7: { content: "Call the dentist soon" } });
      if (!check(ed.contentField.text === "Call the dentist today now" && ed.dirty("content"), "the typed text stays over Todoist's (" + JSON.stringify(ed.contentField.text) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      store.snapshot = shell.snapshot();
      if (!check(ed.contentField.text === "Call the dentist" && ed.dueField.text === "" && ed.deadlineField.text === "" && Object.keys(ed.pending).length === 0, "Esc dropped it; the fields follow back (" + JSON.stringify([ed.contentField.text, ed.dueField.text, ed.deadlineField.text]) + ")")) return;
      store.description = whole;
      if (!check(ed.descriptionField.text === "Seven", "the description back")) return;
      // A picked choice that Todoist refuses: Retry sends the same pick again.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(), { results: { t7: { code: "HTTP", error: "Todoist answered HTTP %1.\u001f502" } } })));
      shell.callsBefore = shell.calls("apply").length;
      var p2row = shell.find(view.editor, "editPriority");
      ev.mouseClick(p2row, p2row.width / 2, p2row.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(view.editor.menu.opened, "a click on the priority opens its menu")) return;
      view.editor.menu.activate(1);
      var priorityBlock = shell.find(view.editor, "section-priority");
      wait.waitFor(function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy && !view.editor.saving; }, 15000, function(ok) {
        if (!check(ok && shell.find(priorityBlock, "fieldErrorText").text === "Todoist answered HTTP 502." && shell.find(priorityBlock, "fieldRetry").visible, "the refused pick: why, Retry")) return;
        shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t7: { priority: 3 } }), { results: { t7: "ok" } })));
        shell.find(priorityBlock, "fieldRetry").clicked();
        wait.waitFor(function() { return shell.calls("apply").length === shell.callsBefore + 2 && !store.busy && !view.editor.saving; }, 15000, function(ok2) {
          var again = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
          if (!check(ok2 && JSON.stringify(again) === JSON.stringify({ commands: [{ op: "update", id: "t7", priority: 3 }], expected_account: "1" }) && !shell.find(priorityBlock, "fieldError").visible && shell.valueText(view.editor, "editPriority") === "P2", "Retry sent the pick again (" + JSON.stringify(again) + ")")) return;
          // The task goes from the snapshot: the page says so, Back stays.
          store.snapshot = shell.snapshot(["t7"]);
          var gone = shell.find(view.editor, "editorEmpty");
          if (!check(gone.visible && gone.text === "This task is no longer in Todoist." && view.editor.backButton.visible, "a task that went: said, Back stays")) return;
          view.editor.back();
          store.snapshot = shell.snapshot();
        });
      });
      break;
    case 80:
      // Small's page, laid out by the next drawn frame (the clicks below
      // go to what is drawn).
      view.openTask("t4", true);
      var pageEditor = view.editor;
      // The card has settled at the page's height: a menu opened while it
      // still grows would grow it for room the page is about to have. Its
      // height the same over several polls, at least the body's.
      var cardOf = function(item) { while (item && !("borderSpec" in item && "contentBottomInset" in item)) item = item.parent; return item; };
      var bodyOf = function(item) { while (item && !("foamyMenuReserve" in item)) item = item.parent; return item; };
      var settled = { height: -1, polls: 0 };
      wait.waitFor(function() {
        var card = cardOf(pageEditor), body = bodyOf(pageEditor);
        if (!view.pageShown || pageEditor.taskId !== "t4" || pageEditor.mode !== "page" || !card || !body || card.height + 0.5 < body.height)
          return false;
        settled.polls = Math.abs(card.height - settled.height) < 0.5 ? settled.polls + 1 : 0;
        settled.height = card.height;
        return settled.polls >= 5;
      }, 5000, function(shown) {
      if (!check(shown, "Small's page shows t4 (" + JSON.stringify([view.pageShown, pageEditor.taskId, pageEditor.mode]) + ")")) return;
      shell.afterFrame(pageEditor, function() {
      // The project: the band's title is the place, the Project control (no
      // Project row); a click opens a menu of the projects and their
      // sections under it from its start, the task's place checked; a pick
      // saves the move alone.
      var placeButton = pageEditor.placeButton;
      var bandTitle = function() { return shell.find(placeButton, "foamyTitleActionText").text; };
      if (!check(placeButton.visible && bandTitle() === "Work › Review" && placeButton.Accessible.role === Accessible.Button && placeButton.Accessible.name === "Project: Work › Review" && shell.find(pageEditor, "section-place") === null, "the band's title: Work › Review, a button named Project: Work › Review, no Project row (" + JSON.stringify([bandTitle(), placeButton.Accessible.name]) + ")")) return;
      ev.mouseClick(placeButton, placeButton.width / 2, placeButton.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var places = pageEditor.menu.entries.map(function(entry) { return entry.text + (entry.checked ? "*" : ""); });
      if (!check(pageEditor.menu.opened && JSON.stringify(places.slice(0, 4)) === JSON.stringify(["Inbox", "Work", "Work › Review*", "Work › Ops"]), "a click on the place: projects and sections, the place checked (" + JSON.stringify(places) + ")")) return;
      var hung = pageEditor.menu.panel.mapToItem(pageEditor, 0, 0);
      var from = placeButton.mapToItem(pageEditor, 0, 0);
      if (!check(Math.abs(hung.x - from.x) <= 1 && hung.y >= from.y + placeButton.height && hung.y <= from.y + placeButton.height + Kit.FoamyStyle.gapSmall + 1, "the menu hangs under the place from its start (" + JSON.stringify([hung, from]) + ")")) return;
      // The page's card doesn't grow for a menu that fits under the place.
      var reserve = pageEditor;
      while (reserve && !("foamyMenuReserve" in reserve)) reserve = reserve.parent;
      if (!check(reserve && reserve.foamyMenuReserve === 0, "the menu fits: the card doesn't grow (" + (reserve ? reserve.foamyMenuReserve : "no body") + ")")) return;
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { section_id: "s-ops" } }), { results: { t4: "ok" } })));
      shell.callsBefore = shell.calls("apply").length;
      pageEditor.menu.activate(3);
      wait.waitFor(function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy && !pageEditor.saving; }, 15000, function(ok) {
        var moved = shell.updatesSince(shell.callsBefore);
        if (!check(ok && JSON.stringify(moved) === JSON.stringify([{ op: "update", id: "t4", section_id: "s-ops" }]) && bandTitle() === "Work › Ops" && placeButton.Accessible.name === "Project: Work › Ops", "the pick moved it to Ops alone (" + JSON.stringify(moved) + ")")) return;
        shell.failedMove(pageEditor, { t4: { section_id: "s-ops" } }, "Work › Review", { t4: { section_id: "s-review" } }, function() {
        // Open in Todoist: the band's icon opens the task.
        shell.openedBefore = shell.opened().length;
        var bandOpen = pageEditor.openButton;
        ev.mouseClick(bandOpen, bandOpen.width / 2, bandOpen.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        wait.waitFor(function() { return shell.opened().length === shell.openedBefore + 1 && !store.launchRunning; }, 15000, function(ok2) {
          var launched = ok2 ? shell.opened()[shell.openedBefore] : [];
          if (!check(ok2 && launched.indexOf(Model.webUrl("task", "t4")) >= 0 && bandOpen.Accessible.name === "Open in Todoist", "the band's icon, named Open in Todoist, opened the task (" + JSON.stringify([launched, bandOpen.Accessible.name]) + ")")) return;
          // The ring beside the title completes the task and leaves the page.
          var ring = pageEditor.ring;
          if (!check(ring.Accessible.name === "Complete" && ring.activeFocusOnTab, "the ring is named and on the Tab path")) return;
          ev.mouseClick(ring, ring.width / 2, ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
          if (!check(store.struck.t4 === true && !view.pageShown, "the ring completed it, back to the list")) return;
          // Opened again while its Undo time runs: the page shows it
          // completed, its band offers Undo, which brings it back and stays.
          view.openTask("t4", false);
          shell.afterFrame(pageEditor, function() {
            var pageUndo = shell.find(pageEditor, "pageUndo");
            var pageMark = shell.find(pageEditor.ring, "editRingCheck");
            if (!check(view.pageShown && pageUndo.visible && pageUndo.label === "Undo" && pageMark.visible && pageEditor.contentField.font.strikeout, "the page of a completed task: struck, with Undo (" + JSON.stringify([view.pageShown, pageUndo.visible, pageMark.visible]) + ")")) return;
            ev.mouseClick(pageUndo, pageUndo.width / 2, pageUndo.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
            // Undone within its window: nothing is sent.
            if (!check(!store.struck.t4 && view.pageShown && !pageUndo.visible && !pageMark.visible && !pageEditor.contentField.font.strikeout && shell.calls("apply").length === shell.callsBefore + 3, "the page's Undo: back, still on the page, nothing sent")) return;
            pageEditor.back();
            // The size as a version before this one saved it: "large".
            shell.editorMenus(view, function() { shell.entry = Object.assign({}, shell.entry, { panelWidth: "large" }); });
          });
        });
        });
      });
      });
      });
      break;
"""
