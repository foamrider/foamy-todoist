"""Navigate the week, act on its selected task and add tasks to a day."""

MEMBERS = r"""
  // The Week view with its pane open on t4, the pointer on t6: Space and
  // Ctrl+→ act on t4. Then `done`, the pane closed and nothing changed.
  function weekPaneKeys(view, done) {
    var store = Plugin.TodoStore;
    shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t4", description: "", truncated: false } }));
    view.focusList();
    view.weekPlace(1, 1);
    view.goTo(view.firstRowStop);
    ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
    ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
    if (!check(view.weekPaneOpen && view.paneTask === "t4" && !view.blocked, "Enter opened the pane on t4 (" + view.paneTask + ")")) return;
    var card = shell.find(view.week, "card-t6");
    ev.mouseMove(card, card.width / 2, card.height / 2, -1, Qt.NoButton, Qt.NoModifier);
    if (!check(view.cursorRow() && view.cursorRow().id === "t6" && !view.cursor.byKeys && view.paneTask === "t4", "the pointer on t6: the cursor there, the pane on t4 (" + JSON.stringify([view.cursorRow() && view.cursorRow().id, view.cursor.byKeys, view.paneTask]) + ")")) return;
    // Beside the pane the cards are narrow: no move actions there (they
    // would cover the date), neither on the pointer's card nor the pane's.
    if (!check(!shell.find(card, "moveActions").visible && !shell.find(shell.find(view.week, "card-t4"), "moveActions").visible, "beside the pane no card shows move actions")) return;
    ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
    if (!check(store.struck.t4 === true && !Model.has(store.struck, "t6"), "Week: Space completed the pane's card (" + JSON.stringify(store.struck) + ")")) return;
    ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
    ev.keyClick(Qt.Key_Right, Qt.ControlModifier, -1);
    if (!check(!Model.has(store.struck, "t4") && store.moves.t4 === Model.addDays(shell.today, 1) && !Model.has(store.moves, "t6"), "Week: Ctrl+→ moved the pane's card (" + JSON.stringify(store.moves) + ")")) return;
    store.undo("t4");
    wait.waitFor(function() { var d = store.description; return d.id === "t4" && d.state === "ready"; }, 15000, function(read) {
      if (!check(read && !store.pending, "t4's description read, nothing pending")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.weekPaneOpen, "Esc closed the week's pane")) return;
      // The pane closed: once the board is wide again, the pointer on t6
      // shows its card's move actions, and they move the card they are on.
      var wideCard = function() { var c = shell.find(view.week, "card-t6"); return !view.week.narrow && !!c && c.width > 150; };
      wait.waitFor(wideCard, 5000, function(wide) {
        var card6 = shell.find(view.week, "card-t6");
        if (!check(wide, "the board is wide again (" + (card6 ? card6.width : -1) + ")")) return;
        ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
        ev.mouseMove(card6, card6.width / 2, card6.height / 2, -1, Qt.NoButton, Qt.NoModifier);
        var later6 = shell.find(card6, "moveLater");
        if (!check(view.cursorRow() && view.cursorRow().id === "t6" && shell.find(card6, "moveActions").visible && !shell.find(shell.find(view.week, "card-t4"), "moveActions").visible, "the pointer's card shows its move actions (" + JSON.stringify([view.cursorRow() && view.cursorRow().id, shell.find(card6, "moveActions").visible]) + ")")) return;
        ev.mouseClick(later6, later6.width / 2, later6.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(store.moves.t6 === Model.addDays(shell.today, 1) && Object.keys(store.moves).length === 1, "a day later moved the card it is on (" + JSON.stringify([store.moves, store.error]) + ")")) return;
        store.undo("t6");
        shell.afterFrame(view, function() {
        // A card due today has no day earlier: only "A day later" shows.
        var point = function(id) { var c = shell.find(view.week, "card-" + id); ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier); ev.mouseMove(c, c.width / 2, c.height / 2, -1, Qt.NoButton, Qt.NoModifier); return c; };
        var today6 = point("t6");
        if (!check(shell.find(today6, "moveActions").visible && !shell.find(today6, "moveEarlier").visible && shell.find(today6, "moveLater").visible && shell.find(today6, "moveLater").tip.indexOf("A day later") === 0, "a card due today: no A day earlier (" + JSON.stringify([shell.find(today6, "moveEarlier").visible, shell.find(today6, "moveLater").visible, shell.find(today6, "moveLater").tip]) + ")")) return;
        // An overdue card: one action, named for what it does.
        var card2 = point("t2");
        if (!check(shell.find(card2, "moveActions").visible && !shell.find(card2, "moveEarlier").visible && shell.find(card2, "moveLater").tip.indexOf("Move to today") === 0, "an overdue card: only Move to today (" + JSON.stringify([shell.find(card2, "moveEarlier").visible, shell.find(card2, "moveLater").tip]) + ")")) return;
        // A card due tomorrow: both.
        var tomorrowId = view.weekColumns[2].entries[view.weekColumns[2].cards[0]].id;
        var cardT = point(tomorrowId);
        if (!check(shell.find(cardT, "moveEarlier").visible && shell.find(cardT, "moveLater").visible && shell.find(cardT, "moveEarlier").tip.indexOf("A day earlier") === 0, "a card due tomorrow: both actions (" + shell.find(cardT, "moveEarlier").tip + ")")) return;
        // An overdue card with a long date and a time: the actions would
        // cover the time, so they don't show; the date and time show whole.
        store.snapshot = shell.snapshotWith({ t2: { due: Fixtures.due("2025-11-17T09:30:00") } });
        shell.afterFrame(view, function() {
        var long2 = point("t2");
        var time2 = shell.find(long2, "cardTime");
        var text2 = shell.find(long2, "cardText");
        if (!check(view.cursorRow() && view.cursorRow().id === "t2" && time2.visible && time2.text === "09:30" && !shell.find(long2, "moveActions").visible && time2.mapToItem(text2, 0, 0).x + time2.width <= text2.width + 0.5, "a long date with a time: no move actions over it, the time whole (" + JSON.stringify([shell.find(long2, "cardDate").text, time2.text, shell.find(long2, "moveActions").visible]) + ")")) return;
        store.snapshot = shell.snapshot();
        // The pointer off the board, so it points at no card from here on.
        ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
        shell.afterFrame(view, function() {
        // The keys on t4: its actions' tooltips name them. The card keeps
        // its height and its text's place while they show.
        var card4 = shell.find(view.week, "card-t4");
        var place4 = function() { return [card4.height, shell.find(card4, "cardText").mapToItem(card4, 0, 0).x, shell.find(card4, "cardTime").mapToItem(card4, 0, 0).x]; };
        view.weekPlace(1, 2);
        shell.afterFrame(view, function() {
          var without = place4();
          view.weekPlace(1, 1);
          view.cursor.byKeys = true;
          shell.afterFrame(view, function() {
            if (!check(shell.find(card4, "moveActions").visible && shell.find(card4, "moveLater").tip === "A day later (Ctrl+→)" && shell.find(card4, "moveEarlier").tip === "A day earlier (Ctrl+←)", "the keys' card: its actions name Ctrl+←/→ (" + shell.find(card4, "moveLater").tip + ")")) return;
            if (!check(JSON.stringify(place4()) === JSON.stringify(without), "the actions change neither the card's height nor its text's place (" + JSON.stringify([without, place4()]) + ")")) return;
            // A repeating task: Ctrl+→ and the card's › move this occurrence
            // a day each, as for any task.
            view.weekPlace(1, 0);
            var t3Day = store.model.byId.t3.due.day;
            ev.keyClick(Qt.Key_Right, Qt.ControlModifier, -1);
            var byKeys = store.moves.t3;
            store.undo("t3");
            shell.afterFrame(view, function() {
              var later3 = shell.find(shell.find(view.week, "card-t3"), "moveLater");
              ev.mouseClick(later3, later3.width / 2, later3.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
              if (!check(byKeys === Model.addDays(t3Day, 1) && store.moves.t3 === Model.addDays(t3Day, 1) && store.error === "", "a repeating card moves a day with Ctrl+→ and with its › (" + JSON.stringify([t3Day, byKeys, store.moves.t3]) + ")")) return;
              store.undo("t3");
              done();
            });
          });
        });
            });
        });
        });
      });
    });
  }
  // The Week view: `a` adds for the day of the column the cursor is in
  // (`cases`: [what, column, card or -1 for no cursor, day, placeholder]),
  // each sent with Shift+Enter (the field stays) and answered before the
  // next. Then `done`.
  function weekAdds(view, cases, done) {
    if (!cases.length) { done(); return; }
    var store = Plugin.TodoStore;
    var c = cases[0];
    view.focusList();
    if (c[2] >= 0) {
      view.weekPlace(c[1], c[2]);
      view.goTo(view.firstRowStop);
    } else
      view.clearSelection();
    view.cursor.emitTextKey(view, "a");
    if (!check(view.fieldFocused && view.field.placeholderText === c[4], c[0] + ": the placeholder (" + view.field.placeholderText + ")")) return;
    var before = shell.calls("add").length;
    for (var ch of "Week " + c[0]) ev.keyClickChar(ch, Qt.NoModifier, -1);
    ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
    wait.waitFor(function() { return shell.calls("add").length === before + 1 && !store.addPending && !store.busy; }, 15000, function(ok) {
      var sent = ok ? JSON.parse(shell.calls("add").pop().slice("add ".length)) : null;
      if (!check(sent && sent.text === "Week " + c[0] && sent.due_date === c[3], c[0] + ": added for " + c[3] + " (" + JSON.stringify(sent) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.fieldOpen, c[0] + ": Esc closed the empty field")) return;
      shell.weekAdds(view, cases.slice(1), done);
    });
  }
"""

GATES = r"""
    case 86: return [function() { return one.popup.bodyItem.weekShown && shell.calls("apply").length === shell.callsBefore + 1 && !store.busy && one.popup.contentWidth === one.cardWidth; }, 20000, "the pane's text saved as the view changed, the card's width settled"];
    case 87: return [function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy; }, 15000, "Ctrl+→ sent"];
    case 88: return [function() { return one.popup.bodyItem.editor.contentField.inputActiveFocus && store.description.id === "t2" && store.description.state === "ready" && Math.abs(one.popup.drawnHeight - one.popup.contentHeight) < 1; }, 10000, "the caret in the week's pane, its description read, the card's height settled"];
"""

STEPS = r"""
    case 86:
      var big2 = one.popup.bodyItem;
      var weekSent = shell.updatesSince(shell.callsBefore);
      if (!check(JSON.stringify(weekSent) === JSON.stringify([{ op: "update", id: shell.paneFrom, content: shell.paneText }]), "the view change saved the typed text (" + JSON.stringify(weekSent) + ")")) return;
      var ids = big2.weekColumns.map(function(col) { return col.entries.map(function(e) { return e.kind === "day" ? e.key : e.id; }); });
      if (!check(big2.weekShown && big2.week.visible && !big2.list.visible && JSON.stringify(ids) === JSON.stringify([["t1", "t2"], ["t3", "t4", "t5", "t6"], ["t10", "t11"], ["day:2026-11-21", "t12"]]), "the Week view's columns (" + JSON.stringify(ids) + ")")) return;
      if (!check(!big2.editor.visible, "no pane until a card is opened")) return;
      if (!check(!big2.overviewShown && one.cardWidth === 880 && one.popup.contentWidth === 880, "the Week view: 880, no overview (" + JSON.stringify([big2.overviewShown, one.cardWidth, one.popup.contentWidth]) + ")")) return;
      big2.goTo(big2.firstRowStop);
      if (!check(big2.cursorRow().id === "t1" && big2.weekColumn === 0, "the first card")) return;
      ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Right, Qt.NoModifier, -1);
      if (!check(big2.weekColumn === 1 && big2.cursorRow().id === "t4", "↓ then →: Today's second card (" + big2.cursorRow().id + ")")) return;
      ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
      if (!check(big2.cursor.index === big2.railStop, "← from the first column: the rail")) return;
      big2.goTo(big2.firstRowStop);
      if (!check(big2.cursorRow().id === "t2", "back on t2")) return;
      ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
      if (!check(store.struck.t2 === true, "Space completes")) return;
      // The card's ring as the list's: its priority's look, the completed
      // check reading on its fill; the columns' counts read.
      var weekCard = shell.find(big2.week, "card-t2");
      var weekRing = shell.find(weekCard, "weekRingMark");
      var weekMark = shell.find(weekCard, "weekRingCheck");
      if (!check(weekMark.visible && weekRing.color.a > 0.995 && shell.checkContrast(weekRing, weekMark) >= 4.5, "the completed card's check reads (" + shell.checkContrast(weekRing, weekMark).toFixed(2) + ":1)")) return;
      var p1Ring = shell.find(shell.find(big2.week, "card-t1"), "weekRingMark");
      if (!check(shell.ringIs(p1Ring, 2, 0.4) === "", "a p1 card's ring: " + shell.ringIs(p1Ring, 2, 0.4))) return;
      var weekCount = shell.find(shell.find(big2.week, "weekColumn-today"), "weekCount");
      var weekRatio = Kit.FoamyPalette.contrastRatio(weekCount.color, Kit.FoamyPalette.background);
      if (!check(weekCount.text !== "" && weekRatio >= 4.5, "a column's count reads (" + weekRatio.toFixed(2) + ":1)")) return;
      ev.keyClick(Qt.Key_Space, Qt.NoModifier, -1);
      if (!check(!store.struck.t2, "and undoes")) return;
      // A card is built from the row's parts: the row's ring and title
      // size; the time in the mono face, the project after the row's
      // hash, the repeat mark; overdue, only the date in red, with the
      // warning mark.
      var cardPart = function(id, name) { return shell.find(shell.find(big2.week, "card-" + id), name); };
      var shownPart = function(id, name) { var item = cardPart(id, name); return !!item && item.visible; };
      var standUp = ["cardTime", "cardHash", "cardProject", "cardRepeat"].map(function(name) { return shownPart("t3", name); });
      if (!check(standUp.every(Boolean) && cardPart("t3", "cardTime").text === "09:30" && cardPart("t3", "cardTime").font.family === Kit.FoamyStyle.monoFamily && cardPart("t3", "cardProject").text === "Work" && Qt.colorEqual(cardPart("t3", "cardHash").color, Kit.FoamyPalette.mutedText) && cardPart("t3", "cardText").font.pixelSize === Kit.FoamyStyle.font.body && cardPart("t3", "weekRingMark").width === 16, "a card's parts as a row's: mono time, hash and project, repeat mark, the title's size, the ring (" + JSON.stringify(standUp) + ")")) return;
      var red = Kit.FoamyPalette.onSurface(Kit.FoamyPalette.error);
      if (!check(shownPart("t1", "cardLateMark") && Qt.colorEqual(cardPart("t1", "cardDate").color, red) && !Qt.colorEqual(cardPart("t1", "cardProject").color, red) && !shownPart("t3", "cardLateMark") && !Qt.colorEqual(cardPart("t3", "cardTime").color, red), "overdue: only the date red, with the warning mark (" + JSON.stringify([String(cardPart("t1", "cardDate").color), String(cardPart("t1", "cardProject").color)]) + ")")) return;
      // An unconfirmed completion: as the list's row, not dimmed: the
      // title in the secondary tone, a plain ring, the refresh mark.
      store.operations = new Map([["t5", { state: "unconfirmed" }]]);
      var unconfirmedRing = cardPart("t5", "weekRingMark");
      if (!check(shownPart("t5", "cardChecking") && shell.sameColor(cardPart("t5", "cardText").color, Kit.FoamyPalette.secondaryText) && unconfirmedRing.border.width === 1 && unconfirmedRing.color.a === 0 && shell.find(big2.week, "card-t5").children.every(function(child) { return child.opacity === 1; }) && shell.find(shell.find(big2.week, "card-t5"), "cardText").opacity === 1, "an unconfirmed card reads as the row: plain ring, secondary title, refresh mark (" + JSON.stringify([shownPart("t5", "cardChecking"), String(cardPart("t5", "cardText").color), unconfirmedRing.border.width, unconfirmedRing.color.a, shell.find(big2.week, "card-t5").children.map(function(child) { return child.opacity; })]) + ")")) return;
      store.operations = new Map();
      // While the board has the keys, the footer names them.
      var weekHints = shell.find(big2, "keyHints");
      if (!check(weekHints.visible && JSON.stringify(shell.footerHints(big2)) === JSON.stringify(["t Tomorrow", "Ctrl ← → Move a day", "Space Complete", "↵ Details"]), "the Week footer names its keys (" + JSON.stringify(shell.footerHints(big2)) + ")")) return;
      big2.goTo(big2.railStop);
      if (!check(!weekHints.visible, "the keys on the rail: no Week hints")) return;
      big2.goTo(big2.firstRowStop);
      // Ctrl+→: a day later with the due op; the cursor follows the task.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t2: { due: Fixtures.due(shell.today) } }), { results: { t2: "ok" } })));
      shell.callsBefore = shell.calls("apply").length;
      big2.focusList();
      ev.keyClick(Qt.Key_Right, Qt.ControlModifier, -1);
      break;
    case 87:
      var big3 = one.popup.bodyItem;
      // The hints fit beside the footer's status, Wide.
      var fitHints = shell.find(big3, "keyHints");
      var footerStatus = shell.find(big3, "foamyFooterStatus");
      var hintsEnd = fitHints.mapToItem(big3, fitHints.width, 0).x;
      var statusStart = footerStatus.mapToItem(big3, 0, 0).x + footerStatus.width - footerStatus.contentWidth;
      if (!check(fitHints.visible && footerStatus.visible && !footerStatus.truncated && hintsEnd + Kit.FoamyStyle.gap <= statusStart, "the Week hints fit beside the status (" + JSON.stringify([hintsEnd, statusStart, footerStatus.text]) + ")")) return;
      var sent5 = JSON.parse(shell.calls("apply").pop().slice("apply ".length));
      if (!check(JSON.stringify(sent5) === JSON.stringify({ commands: [{ op: "due", id: "t2", date: shell.today }], expected_account: "1" }), "Ctrl+→ moved t2 to today (" + JSON.stringify(sent5) + ")")) return;
      if (!check(big3.weekColumn === 1 && big3.cursorRow().id === "t2", "the cursor followed it to Today")) return;
      // Ctrl+←: never before today.
      ev.keyClick(Qt.Key_Left, Qt.ControlModifier, -1);
      if (!check(store.queue.length === 0 && !store.busy && shell.calls("apply").length === shell.callsBefore + 1, "Ctrl+← on today sends nothing")) return;
      // Enter: the pane over the right part, the caret in it.
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t2", description: "", truncated: false } }));
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(big3.weekPaneOpen && big3.editor.visible && big3.editor.taskId === "t2" && Math.abs(big3.week.width - shell.find(big3, "listArea").width) < 1, "Enter opened the pane over the week")) return;
      break;
    case 88:
      var big4 = one.popup.bodyItem;
      // The pane over the Week view: the card is tall enough to show it
      // whole instead of cutting it to the week's height.
      if (!check(big4.bodyHeight >= big4.editor.implicitHeight - 1 && big4.editor.implicitHeight <= big4.maxListHeight, "the card holds the pane, under the cap (" + JSON.stringify([big4.editor.implicitHeight, big4.bodyHeight, big4.maxListHeight]) + ")")) return;
      // The pane stands beside the board: the four columns narrow, none is
      // under the pane.
      var boardEnd = big4.week.mapToItem(big4, big4.week.width, 0).x;
      var paneStart = big4.editor.mapToItem(big4, 0, 0).x;
      var lastColumn = shell.find(big4.week, "weekColumn-later");
      if (!check(big4.week.narrow && boardEnd <= paneStart + 1 && lastColumn.visible && lastColumn.mapToItem(big4, lastColumn.width, 0).x <= paneStart + 1, "the board beside the pane, its four columns whole (" + JSON.stringify([boardEnd, paneStart]) + ")")) return;
      var weekPaneScroll = shell.find(big4.editor, "editorScroll");
      if (!check(weekPaneScroll.contentHeight <= weekPaneScroll.height + 1, "the pane over the week shows whole (" + JSON.stringify([weekPaneScroll.contentHeight, weekPaneScroll.height]) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!big4.blocked && big4.weekPaneOpen, "Esc: the keys back, the pane stays")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!big4.weekPaneOpen && !big4.editor.visible && one.opened, "Esc: the pane closes")) return;
      // The pane again; a click on a column's empty space (below its
      // cards, its heading) closes it and clears the cursor.
      big4.goTo(big4.firstRowStop);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(big4.weekPaneOpen && big4.editor.visible && !big4.blocked, "Enter opened the pane over the week again")) return;
      // The pane's Close: as Esc, the pane closes and the selection stays.
      var weekClose = shell.find(big4.editor, "paneClose");
      ev.mouseClick(weekClose, weekClose.width / 2, weekClose.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!big4.weekPaneOpen && !big4.editor.visible && big4.cursor.index === big4.firstRowStop && !big4.blocked && one.opened, "the pane's Close closed it, the cursor kept")) return;
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(big4.weekPaneOpen && big4.editor.visible && !big4.blocked, "Enter opened the pane over the week once more")) return;
      var todayList = shell.find(big4.week, "weekColumn-today").list;
      var todayBelow = todayList.contentHeight - todayList.contentY;
      if (!check(todayBelow < todayList.height - 12, "Today's column has room below its cards (" + JSON.stringify([todayList.contentHeight, todayList.height]) + ")")) return;
      ev.mouseClick(todayList, todayList.width / 2, todayBelow + 8, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!big4.weekPaneOpen && !big4.editor.visible && big4.cursor.index === -1 && big4.paneTask === "", "a click below a column's cards closed the pane, the cursor gone")) return;
      big4.goTo(big4.firstRowStop);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      var overdueHead = shell.find(big4.week, "weekColumn-overdue");
      ev.mouseClick(overdueHead, overdueHead.width / 2, 6, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!big4.weekPaneOpen && big4.cursor.index === -1, "a click on a column's heading closed it too")) return;
      if (!check(!big4.overviewShown && one.cardWidth === 880, "the Week view: 880 with nothing selected, no overview")) return;
      // Wide keeps its height while open: a view that needs less (Inbox)
      // leaves the card as tall as it has been, and never under 12 rows.
      var heldBody = big4.bodyHeight;
      big4.setView("inbox");
      // The Inbox selected in the rail: its count reads on the selected fill.
      var railInbox = shell.railCounts(big4);
      if (!check(railInbox.selected === 1 && railInbox.low.length === 0, "the selected rail row's count reads (" + JSON.stringify(railInbox) + ")")) return;
      if (!check(big4.fittedBodyHeight < heldBody - 1 && big4.bodyHeight === heldBody && heldBody >= Kit.FoamyStyle.rowHeight * 12, "a shorter view keeps the card's height (" + JSON.stringify([big4.fittedBodyHeight, big4.bodyHeight, heldBody]) + ")")) return;
      big4.setView("week");
      // Overdue with thousands of tasks: only the cards in view are built,
      // and the keys scroll to the cursor's card.
      var many = shell.snapshot();
      for (var m = 0; m < 3000; m++)
        many.tasks.push(Fixtures.task("o" + m, "Old " + m, "home", { due: Fixtures.due(Fixtures.shift(shell.today, -3 - (m % 30))), child_order: 100 + m }));
      store.snapshot = many;
      var overdueList = shell.find(big4.week, "weekColumn-overdue").list;
      var countCards = function(item) { return item.children.reduce(function(sum, child) { return sum + (child.objectName.indexOf("card-") === 0 ? 1 : 0) + countCards(child); }, 0); };
      var built = countCards(overdueList.contentItem);
      if (!check(big4.weekColumns[0].cards.length === 3002 && built > 0 && built < 200, "Overdue builds only what shows (" + built + " of " + big4.weekColumns[0].cards.length + ")")) return;
      big4.weekPlace(0, 0);
      big4.goTo(big4.firstRowStop);
      for (var k = 0; k < 60; k++) ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      var at = big4.cursorRow();
      var atCard = shell.find(overdueList.contentItem, "card-" + at.id);
      var atTop = atCard ? atCard.mapToItem(overdueList, 0, 0).y : -1000;
      if (!check(big4.weekColumn === 0 && big4.weekCard === 60 && at.id === big4.weekColumns[0].entries[60].id && atCard && atTop >= -1 && atTop + atCard.height <= overdueList.height + 1, "↓ 60 times: the card in view (" + JSON.stringify([big4.weekCard, at.id, atTop]) + ")")) return;
      // → and ←: the same row where the column has it, else its last card.
      ev.keyClick(Qt.Key_Right, Qt.NoModifier, -1);
      if (!check(big4.weekColumn === 1 && big4.weekCard === big4.weekCards(1) - 1, "→: Today's last card (" + big4.weekCard + ")")) return;
      ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
      if (!check(big4.weekColumn === 0 && big4.weekCard === big4.weekCards(1) - 1, "←: that row in Overdue (" + big4.weekCard + ")")) return;
      store.snapshot = shell.snapshot();
      shell.weekPaneKeys(big4, function() {
        // A task moved to Monday the 23rd: its card stands there (the undo
        // window held, so the move isn't sent meanwhile).
        store.holdUndo(shell, true);
        store.move("t11", "2026-11-23");
        shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
        var tomorrow = Model.addDays(shell.today, 1);
        shell.weekAdds(big4, [
          ["overdue", 0, 0, shell.today, "Add a task for today…"],
          ["today", 1, 2, shell.today, "Add a task for today…"],
          ["tomorrow", 2, 0, tomorrow, "Add a task for Thursday 19 November…"],
          ["later", 3, 0, "2026-11-21", "Add a task for Saturday 21 November…"],
          ["moved", 3, 1, "2026-11-23", "Add a task for Monday 23 November…"],
          ["off the board", 0, -1, shell.today, "Add a task for today…"]
        ], function() {
          // The cursor leaves the board for +: the day it was on stays
          // (as Upcoming's); "Add as a task" from a search without a match
          // is for today.
          big4.focusList();
          big4.weekPlace(2, 0);
          big4.goTo(big4.firstRowStop);
          var plus = shell.find(big4, "addAction");
          ev.mouseMove(plus, plus.width / 2, plus.height / 2, -1, Qt.NoButton, Qt.NoModifier);
          ev.mouseClick(plus, plus.width / 2, plus.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
          if (!check(big4.fieldFocused && big4.field.placeholderText === "Add a task for Thursday 19 November…", "+ from a Tomorrow card: the add is for tomorrow (" + big4.field.placeholderText + ")")) return;
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          big4.focusList();
          big4.weekPlace(2, 0);
          big4.goTo(big4.firstRowStop);
          big4.startSearch();
          for (var q of "zzzz") ev.keyClickChar(q, Qt.NoModifier, -1);
          big4.addQuery();
          if (!check(big4.adding && big4.field.text === "zzzz" && big4.addDay === shell.today, "Add as a task from a search without a match: for today (" + JSON.stringify([big4.field.text, big4.addDay]) + ")")) return;
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          if (!check(!big4.fieldOpen, "Esc twice: the field closed")) return;
          // The cursor's card moved a day (Ctrl+→): the add is for its new
          // column's day.
          big4.focusList();
          big4.weekPlace(1, 1);
          big4.goTo(big4.firstRowStop);
          var moving = big4.cursorRow().id;
          ev.keyClick(Qt.Key_Right, Qt.ControlModifier, -1);
          if (!check(big4.cursorRow() && big4.cursorRow().id === moving && big4.weekColumns[big4.weekColumn].key === "tomorrow" && store.moves[moving] === tomorrow, "Ctrl+→: the card and the cursor in Tomorrow (" + JSON.stringify([big4.weekColumn, store.moves]) + ")")) return;
          big4.cursor.emitTextKey(big4, "a");
          if (!check(big4.fieldFocused && big4.field.placeholderText === "Add a task for Thursday 19 November…", "a after Ctrl+→: the add is for tomorrow (" + big4.field.placeholderText + ")")) return;
          // A draft keeps the day it was started for: a click on a Later
          // card (the field stays open, its text hides the placeholder)
          // doesn't change it.
          for (var w of "Draft") ev.keyClickChar(w, Qt.NoModifier, -1);
          var laterCard = shell.find(big4.week, "card-" + big4.weekColumns[3].entries[big4.weekColumns[3].cards[0]].id);
          ev.mouseClick(laterCard, laterCard.width / 2, laterCard.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
          if (!check(big4.fieldOpen && big4.field.text === "Draft" && big4.weekColumns[big4.weekColumn].key === "later" && big4.addDay === tomorrow, "a click on a Later card with a draft: the draft's day stays (" + JSON.stringify([big4.fieldOpen, big4.weekColumn, big4.addDay]) + ")")) return;
          big4.field.focusInput();
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          big4.clearSelection();
          big4.focusList();
          store.undo(moving);
          if (!check(!big4.fieldOpen && !big4.weekPaneOpen && !Model.has(store.moves, moving), "the field and the pane closed, the move undone")) return;
          store.undo("t11");
          store.holdUndo(shell, false);
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          check(!one.opened, "Esc: the popup closes");
        });
      });
      break;
"""
