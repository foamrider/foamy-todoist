"""Navigate the wide panel, overview and settings, including mirrored layouts."""

MEMBERS = r"""
  // The popup's margin before a step narrows its room.
  property int savedMargin: 0
  // Wide's list before the pane opened: its width and x in the view.
  property var listBox: []
  // Wide's band field over the list column: it spans the list less
  // gapLarge a side, the title stays (the meta the count alone) and the
  // buttons stay usable: + gives the keys back to the field, Search takes
  // it (the draft set aside); the suggestions are a menu 232 to 320 wide
  // with the glyph under the typed word; over the Week view (no pane) the
  // field stays clear of the buttons. Leaves Today, the field closed.
  // "" when all checks passed, else the failure (already reported).
  function wideField(view) {
    var fail = function(ok, label) { return check(ok, label) ? "" : label; };
    var band = view.band;
    var list = shell.find(view, "listArea");
    var field = shell.find(view, "fieldBox");
    var at = function(item) { return item.mapToItem(view, 0, 0); };
    // The field at its open place at once (no growth to wait for).
    Commons.Style.reduceMotion = true;
    view.openAdd();
    var l = at(list);
    var r = band.fieldRect;
    var out = fail(Math.abs(r.x - (l.x + Kit.FoamyStyle.gapLarge)) <= 1 && Math.abs(r.width - (list.width - Kit.FoamyStyle.gapLarge * 2)) <= 1, "wide: the field spans the list column (" + JSON.stringify([r.x, r.width, l.x, list.width]) + ")");
    if (out) return out;
    out = fail(band.buttonsActive && band.titleRow.opacity === 1 && view.meta === "6 left · 2 overdue", "wide: the title stays, the meta the count alone, the buttons active (" + JSON.stringify([band.buttonsActive, band.titleRow.opacity, view.meta]) + ")");
    if (out) return out;
    for (var ch of "Plan #h") ev.keyClickChar(ch, Qt.NoModifier, -1);
    var menu = shell.find(view, "suggestions");
    var word = band.mapToItem(view, 0, 0).x + r.x + menu.wordX;
    out = fail(menu.visible && menu.width >= Kit.FoamyStyle.menuWidth - 0.5 && menu.width <= Commons.Style.space(320) + 0.5 && menu.width < r.width && Math.abs(at(menu).x + menu.inset - word) <= 1 && Math.abs(at(menu).y - (band.mapToItem(view, 0, 0).y + r.y + r.height + Kit.FoamyStyle.gapSmall)) <= 1, "wide: the suggestions a menu under the word (" + JSON.stringify([menu.visible, menu.width, at(menu).x + menu.inset, word]) + ")");
    if (out) return out;
    ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
    // The keys away, + brings them back to the field, the text kept.
    view.focusList();
    var plus = shell.find(view, "addAction");
    ev.mouseClick(plus, plus.width / 2, plus.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
    out = fail(view.fieldOpen && view.fieldFocused && view.field.text === "Plan #h", "wide: + gives the keys back to the field (" + JSON.stringify([view.fieldFocused, view.field.text]) + ")");
    if (out) return out;
    var search = shell.find(view, "searchAction");
    ev.mouseClick(search, search.width / 2, search.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
    out = fail(view.searching && view.fieldFocused && view.searchDraft === "Plan #h", "wide: Search works with the field open, the draft set aside (" + JSON.stringify([view.searching, view.searchDraft]) + ")");
    if (out) return out;
    view.leaveSearch();
    view.field.text = "";
    view.closeField();
    // The Week view's list runs under the buttons: the field stops before them.
    view.setView("week");
    view.openAdd();
    var firstButton = Math.min(at(plus).x, at(search).x, at(band.menuButton).x);
    out = fail(band.fieldRect.x + band.fieldRect.width <= firstButton - Kit.FoamyStyle.gapLarge + 1, "wide, Week: the field clear of the buttons (" + JSON.stringify([band.fieldRect.x + band.fieldRect.width, firstButton]) + ")");
    view.closeField();
    view.setView("today");
    view.focusList();
    view.cursor.index = -1;
    Commons.Style.reduceMotion = false;
    return out;
  }
  // Wide's rail and frame: with 30 projects the four views stay where
  // they are and only "My projects" scrolls (the keys' cursor on the last
  // project scrolls it into sight, a fade and a hairline at the cut); a
  // cut name shows whole on hover in a tooltip capped at 320 and wrapped,
  // a whole one has none; the footer names the keys of the task row under
  // the cursor (no t or d for a repeating task); the footer's hairline
  // runs the card's full width. Then the snapshot as it was, done().
  function wideRail(view, done) {
    var store = Plugin.TodoStore;
    var before = store.snapshot;
    var crowded = shell.snapshot();
    for (var i = 0; i < 26; i++)
      crowded.projects.push({ id: "p" + i, name: (i === 24 ? "Electrician and plumbing quotes for the kitchen and the bathroom upstairs" : "Project " + i), color: "blue", parent_id: null, child_order: 10 + i, inbox: false });
    // Projects with Todoist's icon have it, the rest the "#".
    var railIconOf = function(id) { var row = shell.find(view, "rail-" + id); return row ? shell.find(row, "railIcon").name : "none"; };
    if (!check(JSON.stringify(["work", "home", "reading"].map(railIconOf)) === JSON.stringify(["hash", "house", "book"]), "the rail: each project's icon (" + JSON.stringify(["work", "home", "reading"].map(railIconOf)) + ")")) return;
    store.snapshot = crowded;
    var at = function(item) { return item.mapToItem(view, 0, 0).y; };
    var today = shell.find(view, "rail-today");
    var todayY = at(today);
    var scroll = shell.find(view, "railProjects");
    // The rail's column lays the new rows out on its next polish.
    wait.waitFor(function() { return scroll.contentHeight > scroll.height + 50; }, 3000, function() {
    if (!check(scroll.contentHeight > scroll.height + 50 && scroll.contentY === 0 && !shell.find(view, "railFadeTop").visible && shell.find(view, "railFadeBottom").visible, "wide, 30 projects: My projects scrolls, cut at the bottom (" + JSON.stringify([scroll.contentHeight, scroll.height]) + ")")) return;
    // The keys to the last project: it scrolls into sight, the views stay.
    view.goTo(view.railStop);
    view.railCursor = view.railEntries.length - 2;
    view.moveRequested(0, 1);
    var last = shell.find(view, "rail-p25");
    wait.waitFor(function() { var y = last.mapToItem(scroll, 0, 0).y; return view.railCursor === view.railEntries.length - 1 && y >= 0 && y + last.height <= scroll.height + 0.5; }, 3000, function(ok) {
      if (!check(ok && scroll.contentY > 0 && Math.abs(at(today) - todayY) < 0.5 && shell.find(view, "railFadeTop").visible && shell.find(view, "railScrolledLine").visible, "the last project in sight, the views where they were (" + JSON.stringify([scroll.contentY, at(today), todayY]) + ")")) return;
      // A cut name (in sight with the last one): the whole name on hover,
      // capped and wrapped.
      var cut = shell.find(shell.find(view, "rail-p24"), "railText");
      var tip = cut.data.find(function(item) { return item.objectName === "railTip"; });
      var whole = shell.find(shell.find(view, "rail-p23"), "railText");
      var wholeTip = whole.data.find(function(item) { return item.objectName === "railTip"; });
      ev.mouseMove(whole, whole.width / 2, whole.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      wait.after(700, function() {
        if (!check(!whole.truncated && !wholeTip.visible, "a whole name has no tooltip")) return;
        ev.mouseMove(cut, cut.width / 2, cut.height / 2, -1, Qt.NoButton, Qt.NoModifier);
        wait.waitFor(function() { return tip.visible; }, 3000, function(shown) {
          if (!check(shown && cut.truncated && tip.text === cut.text && tip.width <= Commons.Style.space(320) + 0.5 && tip.contentItem.lineCount >= 2 && tip.contentItem.wrapMode === Text.WrapAtWordBoundaryOrAnywhere, "a cut name: the whole name on hover, at most 320 wide, wrapped (" + JSON.stringify([shown, tip.width, tip.contentItem.lineCount]) + ")")) return;
          ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
          store.snapshot = before;
          // The keys of the task row under the cursor, a repeating one's too.
          view.goTo(view.firstRowStop);
          var hints = shell.footerHints(view);
          if (!check(JSON.stringify(hints) === JSON.stringify(["Space Complete", "e Edit", "t Tomorrow", "d Date"]), "wide: the footer names the row's keys (" + JSON.stringify(hints) + ")")) return;
          var repeating = view.stops.map(function(index) { return view.rows[index]; }).findIndex(function(row) { return row.kind === "task" && row.recurring; });
          view.goTo(view.firstRowStop + repeating);
          hints = shell.footerHints(view);
          if (!check(repeating >= 0 && JSON.stringify(hints) === JSON.stringify(["Space Complete", "e Edit", "t Tomorrow", "d Date"]), "a repeating task: t and d move this occurrence (" + JSON.stringify(hints) + ")")) return;
          view.cursor.index = -1;
          if (!check(shell.footerHints(view).length === 0, "no row under the cursor: no hints")) return;
          var line = shell.find(view, "footerLine");
          if (!check(line.visible && line.mapToItem(view, 0, 0).x === 0 && line.width === view.width && Math.abs(at(line) - at(view.footer)) < 0.5, "wide: the footer's hairline the card's full width (" + JSON.stringify([line.visible, line.width, view.width]) + ")")) return;
          view.clearSelection();
          done();
        });
      });
    });
    });
  }
  // The footer's row (its refresh button) centred between the hairline
  // over it (the kit footer's own in Small, footerLine in Wide) and the
  // card's bottom, in the list and the Week view: true, else false after
  // reporting the distances. Leaves Today.
  function footerCentred(view, label) {
    var ok = true;
    for (var name of ["today", "week"]) {
      view.setView(name);
      var line = shell.find(view, "footerLine");
      var hairline = line.visible ? line : view.footer.children[0];
      var refresh = view.footer.refreshButton;
      var top = refresh.mapToItem(view, 0, 0).y;
      var above = top - (hairline.mapToItem(view, 0, 0).y + hairline.height);
      var below = view.height - (top + refresh.height);
      ok = ok && check(hairline.visible && hairline.height === 1 && above > 0 && Math.abs(above - below) <= 1, label + ", " + name + ": the footer's row centred under its hairline (above " + above + ", below " + below + ")");
    }
    view.setView("today");
    return ok;
  }
  // The popup's card under its bar button: "" when the host placed it
  // there (`width` wide, centred on the button, clamped to the margins, just
  // below the bar); else what is off.
  function popupPlacement(panel, width) {
    var popup = panel.popup;
    var button = popup.anchorItem;
    var origin = popup.cardOrigin;
    var centre = button.mapToItem(popup.anchorWindow.contentItem, 0, 0).x + button.width / 2;
    var x = Math.round(Math.max(popup.margin, Math.min(centre - width / 2, popup.screenW - width - popup.margin)));
    var off = [];
    if (button.objectName !== "todoistButton") off.push("anchored to " + button);
    if (popup.contentWidth !== width || Math.abs(popup.cardItem.width - width) > 1) off.push("width " + popup.contentWidth + "/" + popup.cardItem.width + ", not " + width);
    if (origin.x !== x) off.push("x " + origin.x + ", not " + x);
    if (origin.y !== Math.round(popup.barThickness + popup.gap)) off.push("y " + origin.y + ", not under the bar");
    return off.join("; ");
  }
  // The rail's counts in the plain tone (not the urgent one): how many,
  // how many on the selected row, and those under 4.5:1 on their row's
  // fill ([name, ratio]).
  function railCounts(view) {
    var counts = shell.findAll(shell.find(view, "rail"), "railCount").filter(function(count) { return count.visible && count.text !== "" && !count.parent.parent.modelData.urgent; });
    var P = Kit.FoamyPalette;
    return {
      counts: counts.length,
      selected: counts.filter(function(count) { return count.parent.parent.selected; }).length,
      low: counts.map(function(count) {
        var surface = count.parent.parent.selected ? Qt.tint(P.background, P.selectedFill) : P.background;
        return [count.parent.parent.modelData.text, P.contrastRatio(count.color, surface)];
      }).filter(function(pair) { return pair[1] < 4.5; })
    };
  }
  // Every choice on the settings page while the widget has no bar entry,
  // so the settings queue refuses each pick: a click opens the list, ↓ (↑
  // from the last option) and Enter pick another option. The choice shows
  // the saved value again at once, beside the error, and nothing is saved.
  // The Open command first: a click in the field, a command typed, Enter;
  // the field shows the saved command again by the next frame. Then the
  // bar entry is back, the error goes, and done().
  function refusedPicks(view, done) {
    var page = view.settingsPage;
    var keys = ["panelWidth", "afterAdd", "openOn", "othersTasks", "barCount", "refreshSeconds"];
    var noEntry = "Settings can't be saved: this widget has no bar entry.";
    var saves = bar.saved.length;
    one.moduleName = "";
    var next = function(i) {
      if (i === keys.length) {
        one.moduleName = "foamy.todoist";
        // The saved value again: nothing to write, and the error goes.
        one.prefs.save("afterAdd", one.prefs.value("afterAdd"));
        if (!check(view.settingsError === "" && bar.saved.length === saves, "the bar entry back: no error, nothing saved (" + view.settingsError + ")")) return;
        done();
        return;
      }
      var dropdown = shell.find(page, keys[i]);
      var saved = dropdown.value;
      var values = dropdown.options.map(function(option) { return dropdown.optionValue(option); });
      var at = values.indexOf(saved);
      var down = at + 1 < values.length;
      var picked = values[down ? at + 1 : at - 1];
      var trigger = dropdown.triggerItem;
      ev.mouseClick(trigger, trigger.width / 2, trigger.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return dropdown.popupOpen; }, 5000, function(opened) {
        if (!check(opened && at >= 0, keys[i] + ": a click opened the list on the saved value " + saved)) return;
        ev.keyClick(down ? Qt.Key_Down : Qt.Key_Up, Qt.NoModifier, -1);
        ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
        if (!check(dropdown.shownValue === saved && dropdown.currentLabel() === dropdown.optionLabel(dropdown.options[at]) && view.settingsError === noEntry && bar.saved.length === saves, keys[i] + ": a refused pick of " + picked + " shows the saved value again at once (" + JSON.stringify([dropdown.shownValue, dropdown.currentLabel(), view.settingsError, bar.saved.length - saves]) + ")")) return;
        wait.waitFor(function() { return !dropdown.popupOpen; }, 5000, function(closed) {
          if (!check(closed, keys[i] + ": the list closed")) return;
          shell.afterFrame(page, function() { next(i + 1); });
        });
      });
    };
    var command = shell.find(page, "openCommand");
    var editor = command.field.editorItem;
    var savedCommand = command.value;
    // The page is laid out by the next frame: click what is drawn. It gives
    // Back the keys in a deferred call (focusBack), which under load can
    // come after a click made sooner and take the keys from the field.
    wait.waitFor(function() { return page.backTarget.activeFocus; }, 5000, function(opened) {
    if (!check(opened, "the settings page gave Back the keys")) return;
    shell.afterFrame(page, function() {
      ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return command.field.inputActiveFocus; }, 5000, function(focused) {
        if (!check(focused, "a click put the keys in the Open command field (" + JSON.stringify([one.popup.drawnHeight, one.popup.contentHeight, editor.mapToItem(null, 0, 0).y, editor.height, String(editor.Window.activeFocusItem)]) + ")")) return;
        for (var c of "todoist-open {url}") ev.keyClickChar(c, Qt.NoModifier, -1);
        ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
        // What the next drawn frame shows.
        shell.afterFrame(page, function() {
          if (!check(command.field.text === savedCommand && !command.editing && view.settingsError === noEntry && bar.saved.length === saves, "a refused Open command shows the saved command " + JSON.stringify(savedCommand) + " again at once (" + JSON.stringify([command.field.text, command.editing, view.settingsError, bar.saved.length - saves]) + ")")) return;
          next(0);
        });
      });
    });
    });
  }
  // The keys once Settings hides (the page has them): Esc on Settings goes
  // back to the list, and the next Esc closes the popup. Then Settings
  // again (s), the popup closes on it and opens again on the list: the
  // first Esc closes it. Then done(), the popup closed.
  function keysAfterSettings(view, done) {
    ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
    if (!check(!view.editingSettings && one.opened, "Esc on Settings went back to the list")) return;
    // The keys move in a deferred call: one drawn frame later.
    shell.afterFrame(view, function() {
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!one.opened, "after going back from Settings, Esc closed the popup")) return;
      shell.afterClose(function() {
        one.open();
        wait.waitFor(function() { return one.opened && view.active; }, 5000, function(opened) {
          if (!check(opened, "the popup opened again")) return;
          view.cursor.emitTextKey(view, "s");
          wait.waitFor(function() { return view.editingSettings && view.settingsPage.activeFocus; }, 5000, function(shown) {
            if (!check(shown, "s opened Settings, with the keys")) return;
            one.close();
            shell.afterClose(function() {
              one.open();
              wait.waitFor(function() { return one.opened && view.active && !view.editingSettings; }, 5000, function(again) {
                if (!check(again, "the popup closed on Settings opened again on the list")) return;
                shell.afterFrame(view, function() {
                  ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
                  if (!check(!one.opened, "closed on Settings and opened again, the first Esc closed the popup")) return;
                  shell.afterClose(done);
                });
              });
            });
          });
        });
      });
    });
  }
  // Wide, mirrored (right to left): "" when the rail is at the card's right
  // edge with its labels and rows readable in it (text right-aligned, left
  // of its icon), the list beside it as wide as the rest (less the pane)
  // with its task rows inside it (text left of the ring), the pane on the
  // far left and the Week columns from the right in reading order; else
  // what is off. Call it with the card's width settled.
  function rtlLayout(view) {
    var off = [];
    var box = function(item) { var at = item.mapToItem(view, 0, 0); return { left: at.x, right: at.x + item.width, width: item.width }; };
    var inside = function(inner, outer) { return inner.left >= outer.left - 0.5 && inner.right <= outer.right + 0.5; };
    var border = Kit.FoamyStyle.borderWidth;
    if (!view.LayoutMirroring.enabled) off.push("not mirrored");
    var card = { left: 0, right: view.width };
    var rail = shell.find(view, "rail");
    var area = shell.find(view, "listArea");
    var railBox = box(rail);
    var areaBox = box(area);
    if (!rail.visible || Math.abs(railBox.right - card.right) > 0.5) off.push("rail " + JSON.stringify(railBox) + " not at the right edge of " + card.right);
    if (Math.abs(areaBox.right - (railBox.left - border)) > 0.5) off.push("list " + JSON.stringify(areaBox) + " not beside the rail");
    var paneSpace = view.paneOpen ? view.paneWidth + border : 0;
    if (Math.abs(areaBox.width - (card.right - railBox.width - border - paneSpace)) > 0.5) off.push("list width " + areaBox.width + " in " + card.right);
    if (!inside(areaBox, card)) off.push("list " + JSON.stringify(areaBox) + " outside the card");
    var labels = shell.findAll(rail, "railLabel");
    var texts = shell.findAll(rail, "railText");
    if (labels.length < 1 || texts.length < 5) off.push(labels.length + " rail labels, " + texts.length + " rail rows");
    for (var label of labels) {
      var lb = box(label);
      if (!inside(lb, railBox) || lb.left < railBox.left + railBox.width / 2) off.push("rail label " + label.text + " at " + JSON.stringify(lb));
    }
    for (var text of texts) {
      var tb = box(text);
      var ib = box(shell.find(text.parent, "railIcon"));
      if (tb.width < 20 || !inside(tb, railBox) || tb.right > ib.left + 0.5 || text.effectiveHorizontalAlignment !== Text.AlignRight) off.push("rail row " + text.text + " at " + JSON.stringify([tb, ib.left, text.effectiveHorizontalAlignment]));
    }
    if (!view.weekShown) {
      var list = shell.find(view, "taskList");
      var rows = shell.findAll(list.contentItem, "taskText").filter(function(item) { var y = item.mapToItem(list, 0, 0).y; return y >= 0 && y + item.height <= list.height; });
      if (rows.length < 3) off.push(rows.length + " task rows in view");
      for (var row of rows) {
        var rb = box(row);
        var ring = box(shell.find(row.parent.parent, "ringMark"));
        if (rb.width < 20 || !inside(rb, areaBox) || !inside(ring, areaBox) || rb.right > ring.left + 0.5 || row.effectiveHorizontalAlignment !== Text.AlignRight) off.push("task row " + row.text + " at " + JSON.stringify([rb, ring.left]));
      }
    } else {
      var keys = ["overdue", "today", "tomorrow", "later"].map(function(key) { return box(shell.find(view, "weekColumn-" + key)); });
      for (var k = 0; k < keys.length; k++)
        if (!inside(keys[k], areaBox) || (k > 0 && keys[k].right > keys[k - 1].left + 0.5)) off.push("Week columns " + JSON.stringify(keys));
    }
    if (view.paneShown || view.overviewShown) {
      var pane = box(view.paneShown ? view.editor : shell.find(view, "overview"));
      if (!inside(pane, card) || pane.left > 0.5 || Math.abs(pane.right + border - areaBox.left) > 0.5) off.push("pane " + JSON.stringify(pane) + " not on the far left");
    }
    // The pane's header and property rows mirror: each icon to the right
    // of its words (the place's mark too, its chevron left of them), the
    // header's buttons at the left.
    if (view.paneShown) {
      var mirroredRow = function(name) {
        var section = shell.find(view.editor, name);
        var words = shell.find(section, "valueText");
        var icon = words ? words.parent.children.find(function(item) { return item !== words && item.name !== undefined; }) : null;
        if (!words || !icon || box(words).right > box(icon).left + 0.5) off.push(name + " not mirrored " + JSON.stringify([words ? box(words) : null, icon ? box(icon) : null]));
      };
      mirroredRow("section-due");
      mirroredRow("section-priority");
      var header = shell.find(view.editor, "paneHeader");
      var placeControl = shell.find(view.editor, "paneHeaderPlace");
      var place = box(placeControl);
      var placeWords = box(shell.find(placeControl, "foamyTitleActionText"));
      var placeMark = box(shell.find(placeControl, "foamyTitleActionMark"));
      var chevron = shell.find(placeControl, "foamyTitleActionChevron");
      var close = box(shell.find(header, "paneClose"));
      if (close.right > place.left + 0.5 || placeWords.right > placeMark.left + 0.5 || box(chevron).right > placeWords.left + 0.5) off.push("pane header not mirrored " + JSON.stringify([place, placeWords, placeMark, close]));
    }
    return off.join("; ");
  }
  // Wide's pane with no task selected: each view's overview, and what its
  // parts do (Today, 12:00 on the store's clock). `view` is open on Today
  // with nothing selected; it ends that way. Then `done`.
  function overviewChecks(view, done) {
    var store = Plugin.TodoStore;
    var pane = shell.find(view, "overview");
    var part = function(name) { return shell.find(pane, name); };
    var shown = function(name) { var item = part(name); return !!item && item.visible; };
    var click = function(item) { ev.mouseClick(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); };
    var wideStill = function() { return one.cardWidth === 880 && one.popup.contentWidth === 880; };
    // Whether `texts` holds `wanted` in this order.
    var inOrder = function(texts, wanted) { var at = 0; for (var text of texts) if (text === wanted[at]) at++; return at === wanted.length; };
    // The project stage's snapshot (more tasks than fit), for the later stages.
    var many = null;
    // The list's header at its top (after a part scrolled it there).
    var headerOnTop = function(test) {
      var header = shell.builtHeaders(view).find(function(h) { return test(h.entry); });
      return !!header && view.list.contentY > 0 && Math.abs(header.mapToItem(view.list, 0, 0).y) < 1;
    };
    // Each stage runs after a frame: the overview's layout is placed then.
    var stages = [function() {
      // Nothing left or overdue today.
      var clear = shell.snapshot();
      clear.tasks = clear.tasks.filter(function(task) { return !task.due || task.due.date.slice(0, 10) > shell.today; });
      store.snapshot = clear;
      return true;
    }, function() {
      // Tomorrow in the figures' place, no zero; the list's line in the
      // middle of its column.
      var clearTexts = shell.visibleTexts(pane);
      var tomorrowCount = pane.summary.tomorrow.count;
      var stateBox = shell.find(view, "stateBox");
      var listArea = shell.find(view, "listArea");
      if (!check(view.rows.length === 0 && tomorrowCount > 0 && !shown("overviewFigures") && shown("overviewTomorrow") && clearTexts.indexOf("Tomorrow · " + tomorrowCount + " tasks") >= 0 && clearTexts.indexOf(pane.summary.tomorrow.tasks[0].text) >= 0 && clearTexts.indexOf("0") < 0 && Math.abs(stateBox.y + stateBox.height / 2 - listArea.height / 2) <= 1, "nothing left today: tomorrow, no zero, the line centred (" + JSON.stringify([clearTexts, stateBox.y, stateBox.height, listArea.height]) + ")")) return false;
      // Tomorrow's first task opens in the pane.
      var first = pane.summary.tomorrow.tasks[0].id;
      click(part("tomorrow-" + first));
      if (!check(view.paneTask === first && view.editor.visible, "tomorrow's task in the pane (" + view.paneTask + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.clearSelection();
      store.snapshot = shell.snapshot();
      return true;
    }, function() {
      // Below the day, as tall as the editor: Deadlines (t1's in three
      // days), whole inside the pane; no room for Tomorrow, so it gave way.
      var texts = shell.visibleTexts(pane);
      var deadlineRow = part("deadline-t1");
      var deadlineBottom = deadlineRow.mapToItem(pane.scroll, 0, 0).y + deadlineRow.height;
      if (!check(shown("overviewTimes") && shown("overviewDeadlines") && inOrder(texts, ["2 tasks without a time", "Deadlines", "Send the quarterly report to Finance", "in 3 days"]) && !shown("deadlinesMore") && pane.summary.tomorrow.count === 2 && !shown("overviewTomorrow") && pane.scroll.contentY === 0 && deadlineBottom <= pane.scroll.height, "Deadlines under the day; Tomorrow gave way (" + JSON.stringify([texts, deadlineBottom, pane.scroll.height]) + ")")) return false;
      // The keys on a deadline: the accent ring; Enter selects its task.
      deadlineRow.forceActiveFocus(Qt.TabFocusReason);
      if (!check(deadlineRow.activeFocus && deadlineRow.border.width === 1 && Qt.colorEqual(deadlineRow.border.color, Commons.Color.accent), "a deadline takes the keys, with the ring")) return false;
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.paneTask === "t1" && view.editor.visible && !pane.visible && wideStill(), "Enter on a deadline selected its task (" + view.paneTask + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.clearSelection();
      // A taller pane: room for Tomorrow too.
      pane.height = Kit.FoamyStyle.rowHeight * 24;
      return true;
    }, function() {
      var texts = shell.visibleTexts(pane);
      var lastRow = part("tomorrow-t11");
      var bottom = lastRow.mapToItem(pane.scroll, 0, 0).y + lastRow.height;
      if (!check(shown("overviewDeadlines") && shown("overviewTomorrow") && inOrder(texts, ["Deadlines", "Send the quarterly report to Finance", "in 3 days", "Tomorrow · 2 tasks", "10:00", "Draft the launch post", "Pay the electricity bill"]) && bottom <= pane.scroll.height, "a taller pane: Tomorrow under Deadlines (" + JSON.stringify([texts, bottom, pane.scroll.height]) + ")")) return false;
      // A click on tomorrow's task (not in Today's list): the pane on it.
      click(part("tomorrow-t10"));
      if (!check(view.paneTask === "t10" && view.editor.visible && !pane.visible, "a click on tomorrow's task opened it (" + view.paneTask + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.clearSelection();
      pane.height = Qt.binding(function() { return view.editor.height; });
      return check(view.paneTask === "" && pane.visible && wideStill(), "the overview again");
    }, function() {
      // Today: the date, the figures, Next, the timeline, the untimed count.
      var todayTexts = shell.visibleTexts(pane);
      if (!check(pane.visible && pane.summary.kind === "today" && inOrder(todayTexts, ["Wednesday 18 November", "4", "due today", "·", "2", "overdue", "Next", "Review pull request #482", "14:00 · in 2 h", "Today's times", "09:30 Stand-up with the platform team", "14:00 Review pull request #482", "2 tasks without a time"]) && todayTexts.indexOf("with a time") < 0, "Today's overview (" + JSON.stringify(todayTexts) + ")")) return false;
      // The figures on one line, in other words than the band's "left":
      // together they are its number.
      var figureLine = shell.visibleTexts(part("overviewFigures")).join(" ");
      if (!check(figureLine === "4 due today · 2 overdue" && view.band.meta.indexOf("6 left") >= 0 && figureLine.indexOf("left") < 0, "one line of figures that add up to the band's (" + JSON.stringify([figureLine, view.band.meta]) + ")")) return false;
      // The hours from the first block's (09) to the end of the last (15).
      var timeline = part("timeline");
      var hourRows = timeline.children.filter(function(item) { return /^(hour|fold)-/.test(item.objectName); }).map(function(item) { return item.objectName; });
      if (!check(JSON.stringify(hourRows) === JSON.stringify(["hour-9", "hour-10", "hour-11", "hour-12", "hour-13", "hour-14"]), "the hours come from the tasks (" + JSON.stringify(hourRows) + ")")) return false;
      // Now: a 1 px line in the text tone under the blocks, its time in
      // the hours' column in place of the hour it covers.
      var nowLabel = part("nowLabel");
      var nowRule = part("nowRule");
      var nowAt = part("nowLine");
      var under = timeline.children.indexOf(nowAt) < timeline.children.indexOf(part("block-t3")) && nowAt.z <= part("block-t3").z;
      if (!check(nowLabel.visible && nowLabel.text === "12:00" && nowRule.height === 1 && Qt.colorEqual(nowRule.color, Kit.FoamyPalette.text) && under && !shell.find(part("hour-12"), "hourLabel").visible && shell.find(part("hour-11"), "hourLabel").visible, "the now line: 12:00 in the hours' column, 1 px, the text tone, under the blocks (" + JSON.stringify([nowLabel.text, nowRule.height, String(nowRule.color), under]) + ")")) return false;
      // A task that started (09:30) and is still open keeps full strength,
      // with its accent bar.
      var startedBar = shell.find(part("block-t3"), "blockBar");
      var startedText = shell.find(part("block-t3"), "blockText");
      if (!check(Qt.colorEqual(startedBar.color, Kit.FoamyPalette.accent) && Qt.colorEqual(startedText.color, Kit.FoamyPalette.text) && Qt.colorEqual(part("block-t3").rest, part("block-t4").rest), "a started open task keeps full strength (" + JSON.stringify([String(startedBar.color), String(startedText.color)]) + ")")) return false;
      // The first line level with the list's first heading (Overdue).
      var dateTop = part("overviewDate").mapToItem(view, 0, 0).y;
      var firstHeading = shell.find(shell.builtHeaders(view)[0], "headerTitle");
      var headingTop = firstHeading.mapToItem(view, 0, 0).y;
      if (!check(firstHeading.text === "Overdue" && Math.abs(dateTop - headingTop) <= 1, "the date level with the list's first heading (" + JSON.stringify([dateTop, headingTop]) + ")")) return false;
      var block3 = part("block-t3");
      var block4 = part("block-t4");
      var nowLine = part("nowLine");
      if (!check(nowLine.visible && block3.y < nowLine.y && nowLine.y < block4.y && part("timeline").height > block4.y + block4.height, "the now line between 09:30 and 14:00 (" + JSON.stringify([block3.y, nowLine.y, block4.y]) + ")")) return false;
      // Hover lights a part.
      ev.mouseMove(block4, block4.width / 2, block4.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      if (!check(block4.lit && !block3.lit, "hover lights a block")) return false;
      // A block: its task selected (the pane shows it, the cursor on its row).
      click(block3);
      if (!check(view.paneTask === "t3" && view.editor.visible && !pane.visible && view.cursorRow() && view.cursorRow().id === "t3" && wideStill(), "a timeline block selected its task (" + JSON.stringify([view.paneTask, view.cursorRow() && view.cursorRow().id]) + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(view.paneTask === "" && pane.visible && wideStill(), "Esc: the overview again")) return false;
      // A crowded hour (t3 at 09:30 and a hundred at 10:00) and a task at
      // 23:59 (its hour cut at midnight).
      var crowded = shell.snapshot();
      for (var c = 0; c < 100; c++)
        crowded.tasks.push(Fixtures.task("c" + (c < 10 ? "0" : "") + c, "Crowd " + c, "home", { due: Fixtures.due(shell.today + "T10:00:00") }));
      crowded.tasks.push(Fixtures.task("late", "Last call", "home", { due: Fixtures.due(shell.today + "T23:59:00") }));
      store.snapshot = crowded;
      return settled;
    }, function() {
      // Every drawn block is big enough to click, inside the timeline; the
      // crowd keeps three lanes, the rest summed up in the last.
      var timeline = part("timeline");
      var drawn = timeline.children.filter(function(item) { return /^(block|more)-/.test(item.objectName); });
      var sizes = drawn.map(function(item) { return [item.objectName, Math.round(item.width), Math.round(item.height)]; });
      if (!check(JSON.stringify(drawn.map(function(item) { return item.objectName; })) === JSON.stringify(["block-t3", "block-c00", "more-c01", "block-t4", "block-late"]), "the crowd in three lanes (" + JSON.stringify(sizes) + ")")) return false;
      if (!check(drawn.every(function(item) { return item.width >= Kit.FoamyStyle.controlHeight && item.height >= Kit.FoamyStyle.iconSize + Kit.FoamyStyle.gapSmall && item.y + item.height <= timeline.height && item.x >= 0 && item.x + item.width <= timeline.width + 1; }), "each block big enough to click (" + JSON.stringify(sizes) + ")")) return false;
      var more = part("more-c01");
      if (!check(shell.visibleTexts(more).indexOf("+99 more") >= 0 && more.Accessible.name === "10:00 +99 more", "the rest summed up: +99 more (" + JSON.stringify(shell.visibleTexts(more)) + ")")) return false;
      // A block that shares its row's width keeps its title, not its time
      // (a screen reader still hears it); one alone keeps both.
      var shared = part("block-c00");
      if (!check(JSON.stringify(shell.visibleTexts(shared)) === JSON.stringify(["Crowd 0"]) && shared.Accessible.name === "10:00 Crowd 0" && JSON.stringify(shell.visibleTexts(part("block-t4"))) === JSON.stringify(["14:00 Review pull request #482"]), "a shared row drops the time (" + JSON.stringify([shell.visibleTexts(shared), shell.visibleTexts(part("block-t4"))]) + ")")) return false;
      // 23:59: the empty hours 18 to 22 fold into one dashed row.
      var crowdRows = timeline.children.filter(function(item) { return /^(hour|fold)-/.test(item.objectName); }).map(function(item) { return item.objectName; });
      var fold = part("fold-18");
      if (!check(JSON.stringify(crowdRows.slice(-3)) === JSON.stringify(["hour-17", "fold-18", "hour-23"]) && shell.find(fold, "hourLabel").text === "18–22", "the evening folds into 18–22 (" + JSON.stringify(crowdRows) + ")")) return false;
      // 23:59, scrolled into view: a click selects it.
      var late = part("block-late");
      pane.reveal(late);
      click(late);
      if (!check(view.paneTask === "late" && view.editor.visible && view.cursorRow() && view.cursorRow().id === "late", "a click on the 23:59 block selected it (" + view.paneTask + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      return check(view.paneTask === "" && pane.visible, "Esc: the overview again");
    }, function() {
      // "+99 more": its first task selected, the list at it.
      var more = part("more-c01");
      pane.reveal(more);
      click(more);
      if (!check(view.paneTask === "c01" && view.cursorRow() && view.cursorRow().id === "c01", "a click on +99 more selected its first task (" + view.paneTask + ")")) return false;
      view.clearSelection();
      // A short pane, today's timed tasks past (no Next): the first block
      // is far down (the timeline has two hours, 09 and 10).
      store.snapshot = shell.snapshot(["t4"]);
      pane.height = Kit.FoamyStyle.rowHeight * 3;
      view.focusList();
      return true;
    }, function() {
      if (!check(!shown("overviewNext") && !shown("overviewDeadlines") && !shown("overviewTomorrow") && pane.scroll.contentHeight > pane.scroll.height * 1.5, "a short pane with no Next, the lower parts gone (" + JSON.stringify([pane.scroll.contentHeight, pane.scroll.height]) + ")")) return false;
      // Tab: the keys on the first block, and it shows.
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      var first = part("block-t3");
      var top = first.mapToItem(pane.scroll, 0, 0).y;
      if (!check(first.activeFocus && top >= 0 && top + first.height <= pane.scroll.height, "Tab: the first block has the keys, inside the view (" + JSON.stringify([top, first.height, pane.scroll.height, pane.scroll.contentY]) + ")")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      pane.height = Qt.binding(function() { return view.editor.height; });
      store.snapshot = shell.snapshot();
      pane.scroll.contentY = 0;
      return check(!pane.activeFocus && Math.abs(pane.height - view.editor.height) < 1, "Esc: the keys back to the list, the pane's height again");
    }, function() {
      // Tab: the keys on Next (the first stop), then the timeline; Esc gives
      // them back; Enter on Next selects its task.
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(part("nextTask").activeFocus && view.blocked, "Tab: the keys on Next")) return false;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(part("block-t3").activeFocus, "Tab: the first block")) return false;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!pane.activeFocus && !view.blocked && one.opened, "Esc: the keys back to the list")) return false;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.paneTask === "t4" && view.editor.visible && !view.blocked && view.cursorRow().id === "t4", "Enter on Next selected t4, the keys with the list")) return false;
      view.clearSelection();
      // A project (with more tasks than fit, so the list can scroll).
      many = shell.snapshot();
      for (var i = 0; i < 30; i++) {
        many.tasks.push(Fixtures.task("w" + i, "Work item " + i, "work", { section_id: "s-review", child_order: 100 + i }));
        many.tasks.push(Fixtures.task("m" + i, "Later item " + i, "home", { due: Fixtures.due(Fixtures.shift(shell.today, 3)), child_order: 100 + i }));
      }
      store.snapshot = many;
      view.setView("project", "work");
      return true;
    }, function() {
      var workTexts = shell.visibleTexts(pane);
      if (!check(pane.summary.kind === "list" && inOrder(workTexts, ["Sections", "(No section)", "2", "Review", "31", "Ops", "3", "Launch", "1", "When", "1 overdue", "2 today", "Labels", "@code", "@office"]) && shown("subproject-launch"), "the project's overview (" + JSON.stringify(workTexts) + ")")) return false;
      click(part("section-s-review"));
      if (!check(headerOnTop(function(entry) { return entry.title === "Review"; }), "a section: the list at its heading (" + JSON.stringify([view.list.contentY, view.list.contentHeight]) + ")")) return false;
      click(part("section-none"));
      if (!check(view.list.contentY === 0, "(No section): the list at its top")) return false;
      // A label: the list searched for it (the label only).
      click(part("labelChip-office"));
      if (!check(view.searching && view.query === "@office" && view.field.text === "@office" && JSON.stringify(view.rows.filter(function(r) { return r.kind === "task"; }).map(function(r) { return r.id; })) === JSON.stringify(["t1"]) && pane.visible && pane.summary.kind === "list" && !shown("overviewSections") && wideStill(), "a label searched @office (" + JSON.stringify([view.query, view.rows.length]) + ")")) return false;
      view.leaveSearch();
      return true;
    }, function() {
      click(part("subproject-launch"));
      if (!check(view.view === "project" && view.projectId === "launch" && pane.visible, "a sub-project opened it")) return false;
      // The Inbox: no Sections part.
      view.setView("inbox");
      if (!check(pane.visible && !shown("overviewSections") && shown("overviewWhen") && shown("labelChip-errand"), "the Inbox's overview")) return false;
      // A label of 60 characters.
      var longLabel = store.snapshot;
      longLabel = JSON.parse(JSON.stringify(longLabel));
      longLabel.tasks.push(Fixtures.task("lng", "Long label", "inbox", { labels: [shell.longLabel] }));
      store.snapshot = longLabel;
      return true;
    }, function() {
      // Its chip at most the part's width: the name elided, the count
      // shown, the full name as the tooltip and the accessible name.
      var chip = part("labelChip-" + shell.longLabel);
      var name = shell.find(chip, "chipName");
      var count = shell.find(chip, "chipCount");
      var tip = chip.tip;
      var flow = chip.parent;
      var countEnd = count.mapToItem(chip, 0, 0).x + count.width;
      if (!check(chip.visible && chip.width <= flow.width && chip.x >= 0 && chip.x + chip.width <= flow.width + 1 && name.truncated && count.visible && count.text === "1" && countEnd <= chip.width && count.mapToItem(chip, 0, 0).x >= name.mapToItem(chip, 0, 0).x + name.width, "the long label's chip fits, its count shows (" + JSON.stringify([chip.width, flow.width, name.width, countEnd]) + ")")) return false;
      if (!check(chip.Accessible.name === "@" + shell.longLabel && tip.text === "@" + shell.longLabel && !tip.visible, "the full name as the accessible name and the tooltip")) return false;
      ev.mouseMove(chip, chip.width / 2, chip.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      // The tooltip shows after its delay.
      return [function() { return chip.hovered && tip.visible; }, "hover shows the tooltip"];
    }, function() {
      // The whole name inside the tooltip, wrapped though it is one word.
      var longChip = part("labelChip-" + shell.longLabel);
      var tipText = longChip.tip.contentItem;
      if (!check(tipText.contentWidth <= tipText.width + 1 && tipText.lineCount > 1 && longChip.tip.width <= view.paneWidth + 1, "the tooltip wraps the one-word name inside it (" + JSON.stringify([tipText.contentWidth, tipText.width, tipText.lineCount, longChip.tip.width]) + ")")) return false;
      // A short name: whole, no tooltip.
      var errand = part("labelChip-errand");
      ev.mouseMove(errand, errand.width / 2, errand.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      if (!check(!shell.find(errand, "chipName").truncated && !errand.tip.visible, "a short label: whole, no tooltip")) return false;
      ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
      store.snapshot = many;
      view.setView("upcoming");
      return true;
    }, function() {
      // Upcoming: tomorrow lit; a day lights and scrolls the list to it.
      // Its day names stand alone: a capital, also in Norwegian, where the
      // locale writes them in lower case.
      var dayNames = function() { return ["19", "20", "21"].map(function(d) { return shell.visibleTexts(part("day-2026-11-" + d)).slice(-1)[0]; }); };
      if (!check(JSON.stringify(dayNames()) === JSON.stringify(["Thu", "Fri", "Sat"]), "Upcoming's day names (" + JSON.stringify(dayNames()) + ")")) return false;
      shell.pickLanguage("no");
      return [function() { return dayNames()[0] !== "Thu"; }, "the overview in Norwegian"];
    }, function() {
      var norwegianDays = shell.visibleTexts(part("day-2026-11-19")).slice(-1)[0];
      if (!check(norwegianDays === "Tor.", "Norwegian day names start with a capital (" + norwegianDays + ")")) return false;
      shell.pickLanguage("en");
      return [function() { return shell.visibleTexts(part("day-2026-11-19")).slice(-1)[0] === "Thu"; }, "the overview in English again"];
    }, function() {
      var upTexts = shell.visibleTexts(pane);
      var day19 = part("day-2026-11-19");
      var day21 = part("day-2026-11-21");
      if (!check(pane.summary.kind === "upcoming" && day19.current && !day21.current && part("day-2026-11-25") !== null && inOrder(upTexts, ["Next 7 days", "2", "0", "31", "Next deadline", "Send the quarterly report to Finance", "Saturday · in 3 days", "35 tasks have no date and don't show here"]), "Upcoming's overview (" + JSON.stringify(upTexts) + ")")) return false;
      click(day21);
      if (!check(view.upcomingDay === "2026-11-21" && day21.current && !day19.current && headerOnTop(function(entry) { return entry.dayKey === "2026-11-21"; }), "a day: lit, the list at its heading (" + view.upcomingDay + ")")) return false;
      // The next deadline: its task, overdue, so Overdue unfolds for its row.
      click(part("deadlineTask"));
      if (!check(view.paneTask === "t1" && view.overdueOpen && view.cursorRow() && view.cursorRow().id === "t1" && view.editor.visible, "the next deadline selected t1, Overdue open")) return false;
      view.clearSelection();
      // Search: When and Labels of the results; none at all: the zero.
      view.startSearch();
      view.field.text = "parcel";
      view.query = "parcel";
      if (!check(pane.visible && !shown("overviewSections") && shown("labelChip-errand"), "search's overview")) return false;
      view.field.text = "zzzz";
      view.query = "zzzz";
      var noneTexts = shell.visibleTexts(pane);
      if (!check(JSON.stringify(noneTexts) === JSON.stringify([]) && !shown("overviewWhen"), "no results: When is left out, no zero (" + JSON.stringify(noneTexts) + ")")) return false;
      view.leaveSearch();
      store.snapshot = shell.snapshot();
      view.setView("today");
      view.clearSelection();
      view.focusList();
      ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
      return check(pane.visible && wideStill(), "Today's overview again, 880 throughout");
    }];
    // A stage returns true to go on, or [condition, what] to go on once
    // the condition holds.
    var run = function() {
      if (!stages.length) { done(); return; }
      var stage = stages.shift();
      shell.afterFrame(view, function() {
        var next = stage();
        if (Array.isArray(next))
          wait.waitFor(next[0], 5000, function(ok) { if (check(ok, next[1])) run(); });
        else if (next)
          run();
      });
    };
    // The card grows or shrinks to new content in an animation.
    var settled = [function() { return Math.abs(one.popup.drawnHeight - one.popup.contentHeight) < 1; }, "the card's height settled"];
    run();
  }
"""

GATES = r"""
    case 19: return [function() { return one.wide && view.wide && one.popup.contentWidth === one.cardWidth; }, 10000, "the wide setting, the card's width settled"];
    case 81: return [function() { return one.size === "wide"; }, 40000, "a saved large: Wide"];
    case 82: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active && v.size === "wide" && one.popup.heightLive && Math.abs(one.popup.cardItem.width - 880) < 1; }, 10000, "the Wide popup, settled"];
    case 89: return [function() { return !one.opened && !one.popup.visible; }, 10000, "the Wide popup closed"];
    case 90: return [function() { var v = one.popup.bodyItem; return one.opened && v.active && Kit.FoamyI18n.language === "no" && v.paneTask === "t1" && store.description.id === "t1" && store.description.state === "ready"; }, 15000, "Wide again, in Norwegian"];
    case 91: return [function() { return shell.calls("apply").length === shell.callsBefore + 1 && !store.busy && Kit.FoamyI18n.language === "en"; }, 15000, "the pane's text saved as the popup closed"];
    case 92: return [function() { var v = one.popup.bodyItem; return one.opened && v.active && Kit.FoamyI18n.rightToLeft && v.size === "wide" && v.rows.length > 0 && one.popup.contentWidth === 880; }, 15000, "Wide in Arabic"];
    case 93: return [function() { return one.popup.bodyItem.paneShown; }, 10000, "Arabic: a task in the pane"];
    case 94: return [function() { return one.popup.bodyItem.weekShown; }, 10000, "Arabic: the Week view"];
    case 95: return [function() { return !one.popup.visible && Kit.FoamyI18n.language === "en" && !Kit.FoamyI18n.rightToLeft; }, 10000, "the Arabic popup closed, English again"];
    case 96: return [function() { var v = one.popup.bodyItem; return one.opened && v.active && v.size === "wide" && one.popup.heightLive; }, 10000, "the Wide popup"];
    case 97: return [function() { var l = shell.leader(); var v = l.popup.bodyItem; return l.opened && v && v.active && v.size === "wide" && Math.abs(l.popup.cardItem.width - 880) < 1; }, 10000, "the Wide popup from IPC"];
    case 98: return [function() { var l = shell.leader(); var v = l.popup.bodyItem; return v.fieldFocused && v.band.fieldProgress === 1 && l.popup.heightLive; }, 10000, "IPC add in the open Wide popup"];
    case 99: return [function() { return one.size === "standard" && one.prefs.value("openOn") === "last" && one.prefs.value("panelWidth") === "standard"; }, 10000, "Small, Open on: Last view"];
    case 100: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active; }, 10000, "the popup on the last view"];
"""

STEPS = r"""
    case 19:
      if (!check(view.width > 540 && shell.find(view, "rail").visible, "wide: the rail shows (" + view.width + ")")) return;
      if (!check(!view.band.fieldShown && !shell.find(view, "viewSwitch").visible, "wide: the title row in the band, no tabs")) return;
      if (!check(shell.find(view, "rail-week") !== null, "wide: Week in the rail")) return;
      // No task selected: the pane shows the overview; the card is 880
      // under the button.
      if (!check(one.wideWidth === 880 && view.overviewShown && shell.find(view, "overview").visible && !view.editor.visible && view.paneTask === "" && shell.popupPlacement(one, 880) === "", "wide, no task: the overview in the pane, the card 880 under the button (" + shell.popupPlacement(one, 880) + ")")) return;
      if (!check(shell.find(view, "rail-work") !== null && shell.find(view, "rail-launch") !== null, "wide: the projects are in the rail")) return;
      if (shell.wideField(view) !== "") return;
      if (!shell.footerCentred(view, "wide")) return;
      shell.wideRail(view, function() {
        // A snapshot the helper had to cut: a muted line says so.
        shell.put("reply-sync.json", JSON.stringify(Object.assign(shell.snapshot(), { truncated: true })));
        store.sync();
      });
      break;
    case 81:
      // A saved "large" (the size Wide took over) reads as Wide: no error,
      // no stored problem, the settings page shows Wide, the entry as it was.
      if (!check(shell.entry.panelWidth === "large" && one.sizeSetting === "wide" && one.prefs.value("panelWidth") === "wide" && one.prefs.error === "" && JSON.stringify(one.prefs.storedProblems) === "{}" && shell.find(view.settingsPage, "panelWidth").value === "wide", "a saved large reads as Wide, quietly (" + JSON.stringify([shell.entry.panelWidth, one.prefs.error, one.prefs.storedProblems]) + ")")) return;
      // Wide: a click on the bar opens the popup under the button.
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t1", description: "One", truncated: false } }));
      // The popup's pointer over its band, as a user's on the bar: no row is
      // under it when Wide opens (only the keys move the cursor below).
      ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
      one.close();
      ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      break;
    case 82:
      var big = one.popup.bodyItem;
      // Nothing selected on open: 880 wide, the overview in the pane.
      if (!check(shell.popupPlacement(one, 880) === "", "the popup, 880 wide under the button (" + shell.popupPlacement(one, 880) + ")")) return;
      if (!check(one.popup.maxHeight === Math.round(one.popup.screenH * 0.7) && one.popup.cardItem.height <= one.popup.maxHeight + 1, "at most 70% of the screen high (" + JSON.stringify([one.popup.cardItem.height, one.popup.maxHeight]) + ")")) return;
      if (!check(big.size === "wide" && shell.find(big, "rail-week") !== null && big.band.visible && !big.editor.visible && big.overviewShown, "the band, the rail with Week, the overview in the pane")) return;
      shell.overviewChecks(big, function() {
        var area0 = shell.find(big, "listArea");
        shell.listBox = [area0.width, area0.mapToItem(big, 0, 0).x];
        shell.callsBefore = shell.calls("task").length;
        shell.readAt = 0;
        shell.keyAt = Date.now();
        ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
        // The cursor may move on at once: the pane reads the description
        // only once the selection rests, so nothing is queued yet.
        if (!check(![store.current].concat(store.queue).some(function(job) { return !!job && job.command === "task"; }), "the pane waits for the selection to rest before it reads the description")) return;
        if (!check(big.cursorRow() && big.paneTask === big.cursorRow().id && big.editor.taskId === "t1" && !big.editor.descriptionField.enabled && big.editor.descriptionField.placeholderText === "Loading…", "↓: the pane shows the row, the description loading (" + big.paneTask + ")")) return;
        // The keys' cursor has the accent border; the selected row its bar.
        var keyRow = shell.highlighted(big)[0];
        var keySurface = shell.find(keyRow, "taskSurface");
        if (!check(big.cursor.byKeys && keySurface.byKeys && keySurface.borderTop > 0 && shell.find(keySurface, "foamyCurrentBar").visible, "↓: the keys' border and the selected row's bar")) return;
        big.cursor.hover(big.cursor.index);
        if (!check(!big.cursor.byKeys && !keySurface.byKeys, "hover: the pointer's cursor, no keys' border")) return;
        // The card stays 880: the list keeps its width and place, the
        // task's details in the overview's place beside it.
        if (!check(one.cardWidth === 880 && one.popup.contentWidth === 880 && big.editor.visible && !big.overviewShown && Math.abs(area0.width - shell.listBox[0]) < 1 && Math.abs(big.editor.x - (area0.x + area0.width + Kit.FoamyStyle.borderWidth)) < 1, "↓: the card stays 880, the list as it was (" + JSON.stringify([one.popup.contentWidth, area0.width, shell.listBox, big.editor.x]) + ")")) return;
      });
      break;
    case 89:
      // Closing lets the held height go.
      if (!check(one.popup.bodyItem.heldBodyHeight === 0, "the closed popup holds no height (" + one.popup.bodyItem.heldBodyHeight + ")")) return;
      // The closed popup keeps its view, but builds no list behind it.
      var hidden = one.popup.bodyItem;
      if (!check(hidden && hidden.weekShown && hidden.weekColumns.length === 0 && hidden.rows.length === 0, "a closed popup builds no Week columns or rows (" + (hidden ? JSON.stringify([hidden.weekColumns.length, hidden.rows.length]) : "no view") + ")")) return;
      // Wide again, in Norwegian.
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t1", description: "One", truncated: false } }));
      shell.pickLanguage("no");
      ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      Qt.callLater(function() { var v = one.popup.bodyItem; if (v) v.goTo(v.firstRowStop); });
      break;
    case 90:
      var big6 = one.popup.bodyItem;
      if (!check(big6.view === "today" && big6.rows.length > 0, "open again (on Today): the rows are back (" + big6.rows.length + ")")) return;
      var noOpen = shell.find(big6.editor, "paneOpen");
      var noClose = shell.find(big6.editor, "paneClose");
      var noTexts = ["section-due", "section-deadline", "section-priority", "section-labels"].map(function(name) { return shell.find(shell.find(big6.editor, name), "sectionCaption").text; });
      var noPlace = big6.editor.placeButton.Accessible.name;
      if (!check(big6.editor.ring.Accessible.name === "Fullfør" && noOpen.tooltipText === "Åpne i Todoist" && noClose.tooltipText === "Lukk" && noPlace === "Prosjekt: Work" && JSON.stringify(noTexts) === JSON.stringify(["Dato", "Frist", "Prioritet", "Etiketter"]), "Norwegian: the ring, Open, Close, the place and the captions (" + JSON.stringify([noPlace, noTexts]) + ")")) return;
      // Typed in the pane, then a click outside the popup: it closes, and
      // the text is saved for its task.
      shell.paneFrom = big6.paneTask;
      shell.paneText = store.model.byId[shell.paneFrom].content + " later";
      var closeChange = {};
      closeChange[shell.paneFrom] = { content: shell.paneText };
      var closeResults = {};
      closeResults[shell.paneFrom] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith(closeChange), { results: closeResults })));
      shell.callsBefore = shell.calls("apply").length;
      big6.editor.contentField.focusInput();
      big6.editor.contentField.cursorPosition = big6.editor.contentField.text.length;
      for (var p6 of " later") ev.keyClickChar(p6, Qt.NoModifier, -1);
      ev.mouseClick(one.popup, 20, one.popup.height - 20, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!one.opened, "a click outside closed the popup")) return;
      shell.pickLanguage("en");
      break;
    case 91:
      var closeSent = shell.updatesSince(shell.callsBefore);
      if (!check(JSON.stringify(closeSent) === JSON.stringify([{ op: "update", id: shell.paneFrom, content: shell.paneText }]), "closing saved the typed text (" + JSON.stringify(closeSent) + ")")) return;
      // Wide in Arabic (right to left).
      shell.pickLanguage("ar");
      ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      break;
    case 92:
      // Mirrored: the rail on the right, the list beside it, the overview
      // on the left.
      if (!check(view.overviewShown && shell.rtlLayout(view) === "", "Arabic, the overview: " + shell.rtlLayout(view))) return;
      var rtlArea = shell.find(view, "listArea");
      shell.listBox = [rtlArea.width, view.width - rtlArea.mapToItem(view, 0, 0).x];
      // The timeline's blocks mirror too: past the hours, on the right.
      var rtlBlock = shell.find(view, "block-t3");
      var rtlBlockBox = rtlBlock.mapToItem(shell.find(view, "timeline"), 0, 0);
      if (!check(rtlBlock.visible && rtlBlockBox.x + rtlBlock.width < shell.find(view, "timeline").width - Kit.FoamyStyle.controlHeight + 1 && rtlBlockBox.x < Kit.FoamyStyle.controlHeight, "Arabic: the block left of the hours (" + JSON.stringify([rtlBlockBox.x, rtlBlock.width]) + ")")) return;
      view.goTo(view.firstRowStop);
      break;
    case 93:
      // A task in the pane: the list keeps its width and place.
      var rtlTask = shell.find(view, "listArea");
      if (!check(shell.popupPlacement(one, 880) === "" && Math.abs(rtlTask.width - shell.listBox[0]) < 0.5 && Math.abs(view.width - rtlTask.mapToItem(view, 0, 0).x - shell.listBox[1]) < 0.5, "Arabic, a task in the pane: 880, the list where it was (" + JSON.stringify([shell.popupPlacement(one, 880), rtlTask.width, shell.listBox]) + ")")) return;
      if (!check(shell.rtlLayout(view) === "", "Arabic, a task in the pane: " + shell.rtlLayout(view))) return;
      view.setView("week");
      break;
    case 94:
      if (!check(view.weekColumns.length === 4 && one.popup.contentWidth === 880 && shell.rtlLayout(view) === "", "Arabic, the Week view: " + shell.rtlLayout(view))) return;
      view.setView("today");
      one.close();
      shell.pickLanguage("en");
      break;
    case 95:
      // Wide needs room for 880 on the bar's screen; with less, Small.
      shell.savedMargin = one.popup.margin;
      one.popup.margin = 520;
      if (!check(one.popup.availableCardWidth === 880 && one.size === "wide", "room for 880: Wide (" + JSON.stringify([one.popup.availableCardWidth, one.size]) + ")")) return;
      one.popup.margin = 521;
      if (!check(one.popup.availableCardWidth === 878 && one.size === "standard" && one.cardWidth === Kit.FoamyStyle.popupWidth, "no room for 880: Small (" + JSON.stringify([one.popup.availableCardWidth, one.size]) + ")")) return;
      one.popup.margin = shell.savedMargin;
      ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      break;
    case 96:
      if (!check(view.size === "wide" && shell.popupPlacement(one, 880) === "", "the popup is Wide, 880 (" + view.size + ", " + shell.popupPlacement(one, 880) + ")")) return;
      // Selecting and clearing never change the width.
      view.goTo(view.firstRowStop);
      var withTask = [one.cardWidth, one.popup.contentWidth, view.paneShown];
      view.clearSelection();
      if (!check(JSON.stringify(withTask) === JSON.stringify([880, 880, true]) && one.cardWidth === 880 && one.popup.contentWidth === 880 && view.overviewShown, "880 with a task and without (" + JSON.stringify([withTask, one.cardWidth]) + ")")) return;
      // Settings: 880 too, its sections in a column of the settings width,
      // centred; Back starts at the column's edge (the kit's columnWidth).
      view.settingsRequested();
      var section = shell.find(view.settingsPage, "accountSection");
      var sectionX = section.mapToItem(view, 0, 0).x;
      var column = Kit.FoamyStyle.popupWidthWide - Kit.FoamyStyle.padding * 2;
      var backX = view.settingsPage.backTarget.mapToItem(view, 0, 0).x;
      if (!check(view.editingSettings && one.cardWidth === 880 && one.popup.contentWidth === 880 && section.width === column && Math.abs(sectionX - (view.width - column) / 2) < 1 && Math.abs(backX - sectionX) < 1, "settings in Wide: 880, the column " + column + " centred, Back on its edge (" + JSON.stringify([one.cardWidth, section.width, sectionX, backX]) + ")")) return;
      view.settingsClosed();
      if (!check(!view.editingSettings && one.popup.contentWidth === 880, "back from settings: 880")) return;
      one.close();
      // IPC toggle: the leader's popup, Wide.
      var ipc = one.data.concat(two.data).find(function(item) { return item.target === "foamy.todoist" && item.enabled && typeof item.toggle === "function"; });
      shell.ipcPanel = one.data.indexOf(ipc) >= 0 ? one : two;
      if (!check(shell.ipcPanel === shell.leader(), "the leader owns IPC")) return;
      shell.afterClose(function() { ipc.toggle(); });
      break;
    case 97:
      var lead = shell.leader();
      if (!check(shell.popupPlacement(lead, 880) === "", "IPC toggle: the leader's popup, 880 wide under its button (" + shell.popupPlacement(lead, 880) + ")")) return;
      // IPC add while Wide is open (even with the pane's menu open): closes
      // the menu and puts the caret in the band's field.
      lead.popup.bodyItem.selectTask("t4");
      lead.popup.bodyItem.editor.openPriorityMenu(false);
      if (!check(lead.popup.bodyItem.editor.menu.opened && store.holdingUndo, "Wide's pane menu is open before IPC add")) return;
      var ipcAdd = lead.data.find(function(item) { return item.target === "foamy.todoist" && item.enabled && typeof item.add === "function"; });
      ipcAdd.add();
      break;
    case 98:
      var lead2 = shell.leader();
      var leadView = lead2.popup.bodyItem;
      var ipcAdd2 = lead2.data.find(function(item) { return item.target === "foamy.todoist" && item.enabled && typeof item.add === "function"; });
      if (!check(lead2.opened && !leadView.editor.menu.opened && !store.holdingUndo && leadView.fieldOpen && leadView.fieldFocused && !leadView.searching && leadView.size === "wide", "IPC add: closed the pane's menu and focused the add field in the Wide popup")) return;
      leadView.band.openMenu(false);
      if (!check(leadView.band.menuOpen, "Wide's ⋯ menu opened while the field is open")) return;
      ipcAdd2.add();
      if (!check(!leadView.band.menuOpen && leadView.fieldOpen && leadView.fieldFocused, "IPC add closed Wide's ⋯ menu and refocused Quick Add")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      leadView.clearSelection();
      // The Week view from Today with nothing selected: 880.
      // Then another size: Today, and "Open on: Last view" opens Today.
      leadView.setView("week");
      if (!check(store.lastView === "week" && lead2.cardWidth === 880, "Week is the last view, at 880")) return;
      one.prefs.save("openOn", "last");
      one.prefs.save("panelWidth", "standard");
      break;
    case 99:
      var lead3 = shell.leader();
      if (!check(lead3.popup.bodyItem.view === "today" && lead3.popup.bodyItem.size === "standard", "another size: the Week view became Today (" + lead3.popup.bodyItem.view + ")")) return;
      lead3.close();
      one.open();
      break;
    case 100:
      if (!check(view.view === "today" && view.size === "standard", "the Week view fell back to Today (" + view.view + ")")) return;
      view.settingsRequested();
      shell.refusedPicks(view, function() {
        shell.keysAfterSettings(view, function() { one.prefs.save("openOn", "today"); });
      });
      break;
"""
