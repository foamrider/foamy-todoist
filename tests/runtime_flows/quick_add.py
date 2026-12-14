"""Enter tasks, select suggestions, search and restore drafts across panels."""

MEMBERS = r"""
  property var ipcPanel: null
  property bool othersChecked: false
  property bool submitRepliesChecked: false
  property string restoreCase: "unchanged"
  // Set when step 41's clicks away from the empty add field are done: on
  // the way, the view and the field pass through what gate 42 waits for.
  property bool clickedAway: false
  readonly property string unknownText: "Todoist didn't answer. The task may have been added: check the list before adding it again."
  // The add error at the field: "" when the strip hanging from it shows
  // the whole text (wrapped, not elided) in `tone` (read on the strip),
  // inside the card, over the tab row in Small, the field's border in
  // `tone`, and no row moved (the list's error line is not shown); else
  // what is wrong. `lines`: the least lines the text takes.
  function addErrorLayout(view, text, tone, lines) {
    var strip = shell.find(view, "addErrorStrip");
    var line = shell.find(view, "addErrorText");
    var border = shell.find(view, "fieldErrorBorder");
    var off = [];
    if (!strip.visible || line.text !== text) off.push("the strip reads " + JSON.stringify(line.text) + " (visible " + strip.visible + ")");
    if (line.truncated) off.push("elided");
    if (line.contentWidth > line.width + 1) off.push("text " + line.contentWidth + " wider than " + line.width);
    if (line.lineCount < (lines || 1)) off.push(line.lineCount + " lines, want " + (lines || 1));
    if (String(line.color) !== String(Kit.FoamyPalette.onSurface(tone, Kit.FoamyPalette.raisedMenuFill))) off.push("text colour " + line.color + ", not the tone " + tone);
    if (!border.visible || String(border.border.color) !== String(Kit.FoamyPalette.onSurface(tone, Kit.FoamyPalette.bandFill))) off.push("the field's border " + border.visible + " " + border.border.color + ", not the tone " + tone);
    // The open field's place (it may still be growing there).
    var s = strip.mapToItem(view, 0, 0);
    var b = view.band.mapToItem(view, 0, 0);
    var f = { x: b.x + view.band.fieldRect.x, y: b.y + view.band.fieldRect.y };
    if (Math.abs(s.y - (f.y + view.band.fieldRect.height + Kit.FoamyStyle.gapSmall)) > 1 || Math.abs(s.x - f.x) > 1 || Math.abs(strip.width - view.band.fieldRect.width) > 1) off.push("not hanging from the field " + JSON.stringify([s.x, s.y, strip.width, f.x, f.y + view.band.fieldRect.height, view.band.fieldRect.width]));
    if (s.x < 0 || s.x + strip.width > view.width + 0.5 || s.y + strip.height > view.height + 0.5) off.push("outside the card " + JSON.stringify([s.x, s.y, strip.width, strip.height, view.width, view.height]));
    var tabs = shell.find(view, "viewSwitch");
    if (tabs.visible && s.y + strip.height < tabs.mapToItem(view, 0, 0).y + tabs.height) off.push("the tab row shows under it");
    if (shell.find(view, "errorLine").visible) off.push("the list's error line shows (the rows moved)");
    return off.join("; ");
  }
  function defaultSubmitReplies(view) {
    var cases = ["append", "refusal", "warning", "shift", "reopen", "menu"];
    function runCase(i) {
      var name = cases[i];
      var reply = Object.assign(shell.snapshot(), { added: "t1" });
      if (name === "refusal") reply = {ok: false, code: "HTTP", error: "Todoist answered HTTP %1.\u001f400"};
      if (name === "warning") reply.warning = "Can't save the Todoist cache (%1).\u001fDisk full";
      shell.put("reply-add.json", JSON.stringify(reply));
      view.openAdd();
      view.field.selectAll();
      for (var key of "Milk") ev.keyClickChar(key, Qt.NoModifier, -1);
      shell.hold("add");
      ev.keyClick(Qt.Key_Return, name === "shift" ? Qt.ShiftModifier : Qt.NoModifier, -1);
      if (!check(view.fieldOpen && view.fieldFocused && view.addBusy, name + ": the input stays open until the reply")) return;
      var editor = view.field.editorItem;
      var menu = editor.Controls.ContextMenu.menu;
      if (name === "append") {
        for (var c of " Bread") ev.keyClickChar(c, Qt.NoModifier, -1);
        ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
      } else if (name === "reopen") {
        view.cancelField();
        view.openAdd();
      } else if (name === "menu") {
        ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.RightButton, Qt.NoModifier, -1);
      }
      wait.waitFor(function() { return shell.held("add") && (name !== "menu" || menu.opened); }, 5000, function(held) {
        if (!check(held, name + ": the reply is held during the interaction")) return;
        shell.release("add");
        wait.waitFor(function() { return !view.addBusy && !Plugin.TodoStore.busy; }, 15000, function(answered) {
          if (!check(answered, name + ": Todoist answered")) return;
          if (name === "menu") {
            if (!check(!menu.opened && !view.fieldOpen && view.cursor.byKeys && view.cursor.index === view.addStop, "confirmation closes the input menu and returns keyboard focus to Add")) return;
            shell.submitRepliesChecked = true;
            return;
          }
          var error = name === "warning" || name === "refusal";
          var expected = name === "append" ? "Bread" : name === "refusal" ? "Milk" : "";
          if (!check(view.fieldOpen && view.fieldFocused && view.field.text === expected && (name !== "append" || view.field.cursorPosition === 4) && shell.find(view, "addErrorStrip").visible === error, name + ": the draft, focus and error strip after the reply")) return;
          runCase(i + 1);
        });
      });
    }
    runCase(0);
  }
  // The bar buttons, both monitors'.
  function barButtons() {
    return [one, two].map(function(panel) { return panel.children.find(function(item) { return item.objectName === "todoistButton"; }); });
  }
  readonly property string unseenText: "Todoist: your last task may not have been added. Open the panel to see why."
  // "" when no bar button shows the unseen add (its mark or its tooltip);
  // else which do.
  function unseenShown() {
    var buttons = shell.barButtons();
    return [one, two].map(function(panel, i) {
      return panel.barContent.addMark.visible || buttons[i].tooltipText === shell.unseenText ? "bar " + (i + 1) + " (" + buttons[i].tooltipText + ")" : "";
    }).filter(function(text) { return text !== ""; }).join(", ");
  }
  // The add mark lies on the button, which kept `widths`: "" or what is off.
  function markPlacement(widths) {
    var buttons = shell.barButtons();
    return [one, two].map(function(panel, i) {
      var mark = panel.barContent.addMark;
      var at = mark.mapToItem(buttons[i], 0, 0);
      var off = [];
      if (!mark.visible) off.push("no mark");
      if (buttons[i].tooltipText !== shell.unseenText) off.push("tooltip " + JSON.stringify(buttons[i].tooltipText));
      if (Math.abs(buttons[i].width - widths[i]) > 0.5) off.push("width " + buttons[i].width + ", was " + widths[i]);
      if (at.x < 0 || at.y < 0 || at.x + mark.width > buttons[i].width + 0.5 || at.y + mark.height > buttons[i].height + 0.5) off.push("the mark at " + at.x + "," + at.y + " off the " + buttons[i].width + "x" + buttons[i].height + " button");
      return off.length ? "bar " + (i + 1) + ": " + off.join(", ") : "";
    }).filter(function(text) { return text !== ""; }).join("; ");
  }
  // A failed add after "Close panel": the draft and why
  // wait in the closed popup, and every bar button says so (a mark on the
  // icon, the tooltip), in a horizontal and a vertical bar, at the width
  // it had. The mark goes only once a view shows the field with why: not
  // on Settings (a right-click), and a failure that comes while a popup
  // shows Settings marks the bars too. The other monitor's popup opens
  // with the draft and why. Then the first popup is open again, its field
  // open, and done().
  function unseenAdd(view, done) {
    var store = Plugin.TodoStore;
    var widths = shell.barButtons().map(function(button) { return button.width; });
    var other = null;
    var reason = "Todoist answered HTTP 400.";
    // The parts in order, last first: each ends by starting the next.
    var dropped = function() {
      // Esc drops the draft and why; closed, nothing comes back.
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      two.close();
      wait.waitFor(function() { return !two.popup.visible; }, 5000, function(ok) {
        if (!check(ok && store.addDraft === "" && store.addError === "" && shell.unseenShown() === "", "dropped: no draft, no mark (" + shell.unseenShown() + ")")) return;
        one.open();
        wait.waitFor(function() { return one.opened && view.active; }, 10000, function(ok2) {
          if (!check(ok2, "the first popup again")) return;
          // A reason nobody has seen (its draft set aside by a search) is
          // not dropped by the search's typing, by Esc on the query or by
          // a view change; and the mark never outlives its reason.
          view.startSearch();
          view.searchDraft = "Kept";
          store.addDraft = "Kept";
          store.addError = reason;
          store.addUnseen = true;
          ev.keyClickChar("q", Qt.NoModifier, -1);
          if (!check(view.searching && store.addError === reason && store.addUnseen, "typing in search keeps an unseen reason (" + JSON.stringify([store.addError, store.addUnseen]) + ")")) return;
          ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
          if (!check(view.searching && view.field.text === "" && store.addError === reason && store.addUnseen, "Esc on the query keeps it too (" + JSON.stringify([store.addError, store.addUnseen]) + ")")) return;
          view.setView("inbox");
          if (!check(store.addError === reason, "a view change keeps an unseen reason (" + JSON.stringify(store.addError) + ")")) return;
          store.addError = "";
          if (!check(!store.addUnseen, "no reason left: no mark")) return;
          store.addDraft = "";
          view.setView("today");
          // The draft the view change brought back to the field goes too.
          view.field.text = "";
          view.fieldOpen = false;
          view.focusList();
          // No draft set aside (a search from an empty field): the search's
          // typing ends an earlier add's reason, as typing always did.
          view.startSearch();
          store.addError = reason;
          store.addUnseen = true;
          ev.keyClickChar("q", Qt.NoModifier, -1);
          if (!check(view.searching && view.searchDraft === "" && store.addError === "" && !store.addUnseen, "a search with no draft set aside: typing ends the reason and the mark (" + JSON.stringify([store.addError, store.addUnseen]) + ")")) return;
          view.leaveSearch();
          view.openAdd();
          done();
        });
      });
    };
    var refusedOnSettings = function() {
      // Refused while that popup shows Settings, then closed from there:
      // never seen, so the bars say so until it opens on the list.
      ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      other.settingsRequested();
      wait.waitFor(function() { return !store.addPending && !store.busy; }, 15000, function(ok) {
        if (!check(ok && other.editingSettings && store.addError === reason && shell.markPlacement(widths) === "", "refused while Settings shows: the mark (" + shell.markPlacement(widths) + ")")) return;
        two.close();
        wait.waitFor(function() { return !two.popup.visible; }, 5000, function(ok2) {
          if (!check(ok2 && store.addDraft === "Water plants" && shell.markPlacement(widths) === "", "closed from Settings: the mark stays (" + JSON.stringify([store.addDraft, store.addError]) + "; " + shell.markPlacement(widths) + ")")) return;
          two.open();
          wait.waitFor(function() { return two.opened && other.active && other.fieldFocused && shell.find(other, "addErrorStrip").visible; }, 10000, function(ok3) {
            if (!check(ok3 && shell.unseenShown() === "", "opened on the list with the draft and why: the mark goes (" + shell.unseenShown() + ")")) return;
            dropped();
          });
        });
      });
    };
    var otherMonitor = function() {
      two.open();
      wait.waitFor(function() { var v = two.popup.bodyItem; return two.opened && v && v.active && v.fieldFocused; }, 10000, function(ok) {
        other = two.popup.bodyItem;
        var line = other ? shell.find(other, "addErrorText") : null;
        if (!check(ok && other.field.text === "Water plants" && shell.find(other, "addErrorStrip").visible && line.text === reason, "the other monitor's popup shows the draft and why (" + JSON.stringify([other && other.field.text, line && line.text]) + ")")) return;
        // Refused: red, and Enter sends it again (the footer says Retry).
        if (!check(store.addErrorKind === "refused" && shell.addErrorLayout(other, reason, Kit.FoamyPalette.error) === "", "a refused add: red at the field (" + store.addErrorKind + "; " + shell.addErrorLayout(other, reason, Kit.FoamyPalette.error) + ")")) return;
        if (!check(JSON.stringify(shell.footerHints(other)) === JSON.stringify(["↵ Retry", "⇧↵ Add, keep typing", "Esc Cancel"]), "a refused add: Enter retries (" + JSON.stringify(shell.footerHints(other)) + ")")) return;
        if (!check(shell.unseenShown() === "", "shown: the mark and the tooltip text are gone: " + shell.unseenShown())) return;
        // Sent again from there, the field kept open: refused again,
        // seen in the open popup, so no bar shows it.
        ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
        wait.waitFor(function() { return !store.addPending && !store.busy && two.opened; }, 15000, function(ok2) {
          if (!check(ok2 && store.addError === reason && store.addDraft !== "" && shell.unseenShown() === "", "refused with the popup open: no mark (" + JSON.stringify([store.addError, store.addDraft]) + "; " + shell.unseenShown() + ")")) return;
          refusedOnSettings();
        });
      });
    };
    var rightClick = function() {
      // A right-click opens the popup on Settings: the draft and why are
      // out of sight, so the mark stays; back to the list (the field with
      // why), it goes.
      var first = shell.barButtons()[0];
      ev.mouseClick(first, first.width / 2, first.height / 2, Qt.RightButton, Qt.NoModifier, -1);
      wait.waitFor(function() { return one.opened && view.active && view.editingSettings; }, 10000, function(ok) {
        if (!check(ok, "a right-click opened Settings")) return;
        // The draft's field opens a call later (prepare).
        shell.afterFrame(frameProbe, function() {
          if (!check(view.fieldOpen && shell.markPlacement(widths) === "", "on Settings the mark stays: " + shell.markPlacement(widths))) return;
          view.settingsClosed();
          wait.waitFor(function() { return !view.editingSettings && shell.find(view, "addErrorStrip").visible; }, 10000, function(ok2) {
            if (!check(ok2 && view.field.text === "Water plants" && shell.unseenShown() === "", "back to the list, the draft and why shown: the mark goes (" + shell.unseenShown() + ")")) return;
            one.close();
            wait.waitFor(function() { return !one.popup.visible; }, 5000, function(ok3) {
              if (!check(ok3 && store.addDraft === "Water plants" && store.addError === reason && shell.unseenShown() === "", "closed again: seen, no mark (" + shell.unseenShown() + ")")) return;
              otherMonitor();
            });
          });
        });
      });
    };
    shell.put("slow-add", "");
    shell.put("reply-add.json", JSON.stringify({ ok: false, code: "HTTP", error: "Todoist answered HTTP %1.\u001f400" }));
    view.openAdd();
    wait.waitFor(function() { return view.fieldFocused; }, 10000, function(ok) {
      if (!check(ok, "the field for an add that fails after closing")) return;
      for (var c of "Water plants") ev.keyClickChar(c, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(!one.opened && store.addPending, "Enter sent it and closed the panel")) return;
      wait.waitFor(function() { return !store.addPending && !store.busy; }, 15000, function(ok2) {
        if (!check(ok2 && store.addDraft === "Water plants" && store.addError === reason, "refused: the draft and why wait (" + JSON.stringify([store.addDraft, store.addError]) + ")")) return;
        var off = shell.markPlacement(widths);
        if (!check(off === "", "a horizontal bar shows the unseen add: " + off)) return;
        bar.position = "left";
        shell.afterFrame(frameProbe, function() {
          var upright = shell.barButtons().map(function(button) { return button.width; });
          var offUpright = shell.markPlacement(upright);
          bar.position = "top";
          if (!check(offUpright === "", "a vertical bar shows it too: " + offUpright)) return;
          shell.afterFrame(frameProbe, function() {
            if (!check(shell.markPlacement(widths) === "", "the horizontal bar again: " + shell.markPlacement(widths))) return;
            rightClick();
          });
        });
      });
    });
  }
  property bool unseenChecked: false
  property bool signedOutAddChecked: false
  // A right-click on the empty add field opens its menu, which takes the
  // keys. That isn't the end of the edit: the field stays open, the menu's
  // Paste lands in it (the stand-in clipboard reads "folder"), and Esc
  // clears it with the keys still in the field. The menu again, and a
  // click on the Inbox tab beside it: the menu and the empty field close,
  // the view switches, + doesn't get the cursor. Then the field opens
  // again, with the keys, and done().
  function emptyFieldMenu(view, done) {
    var field = view.field;
    var editor = field.editorItem;
    var menu = editor.Controls.ContextMenu.menu;
    var adds = shell.calls("add").length;
    // Grown all the way, so the click lands on the drawn field.
    wait.waitFor(function() { return view.band.fieldProgress === 1; }, 5000, function(grown) {
      if (!check(grown && view.adding && field.text === "", "the empty add field is open")) return;
      shell.afterFrame(field, function() {
        ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.RightButton, Qt.NoModifier, -1);
        wait.waitFor(function() { return menu.opened; }, 5000, function(opened) {
          if (!check(opened && !field.inputActiveFocus && view.adding && field.visible, "the empty add field stays open while its menu has the keys (" + JSON.stringify([opened, field.inputActiveFocus, view.fieldOpen]) + ")")) return;
          var paste = null;
          for (var i = 0; i < menu.count; i++)
            if (menu.itemAt(i) && menu.itemAt(i).text === "Paste") paste = menu.itemAt(i);
          if (!check(paste && paste.enabled, "the add field's menu has Paste")) return;
          ev.mouseClick(paste, paste.width / 2, paste.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
          wait.waitFor(function() { return !menu.visible && !field.pasteRunning && field.text !== ""; }, 10000, function(pasted) {
            if (!check(pasted && field.text === "folder" && view.adding && view.fieldFocused && shell.calls("add").length === adds, "the menu's Paste landed in the open add field, nothing added (" + JSON.stringify([field.text, field.pasteError, view.fieldOpen, view.fieldFocused]) + ")")) return;
            ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
            if (!check(field.text === "" && view.adding && view.fieldFocused, "Esc cleared the paste, the empty field keeps the keys")) return;
            ev.mouseClick(editor, editor.width / 2, editor.height / 2, Qt.RightButton, Qt.NoModifier, -1);
            wait.waitFor(function() { return menu.opened; }, 5000, function(again) {
              if (!check(again && !field.inputActiveFocus && view.adding && view.view === "today", "the menu is open again over the empty field, in Today")) return;
              var tab = shell.find(shell.find(view, "viewSwitch"), "foamyTab0");
              // Beside the menu: its left edge, in the tab's coordinates.
              var x = Math.min(tab.width / 2, menu.contentItem.mapToItem(tab, 0, 0).x - 4);
              if (!check(x > 0, "the Inbox tab shows beside the menu (" + x + ")")) return;
              ev.mouseClick(tab, x, tab.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
              wait.waitFor(function() { return !menu.visible && !view.fieldOpen && view.view === "inbox"; }, 5000, function(left) {
                if (!check(left && !view.fieldFocused && view.cursor.index !== view.addStop, "a click on a tab beside the open menu closed the menu and the empty field and switched the view (" + JSON.stringify([menu.visible, view.fieldOpen, view.view, view.fieldFocused, view.cursor.index]) + ")")) return;
                view.openAdd();
                wait.waitFor(function() { return view.fieldFocused && view.band.fieldProgress === 1; }, 5000, function(reopened) {
                  if (!check(reopened, "the add field open again, with the keys")) return;
                  done();
                });
              });
            });
          });
        });
      });
    });
  }
"""

GATES = r"""
    case 13: return [function() { return view.fieldFocused; }, 10000, "the field opened in Upcoming"];
    case 15: return [function() { return shell.submitRepliesChecked && !view.addBusy && !store.busy; }, 30000, "the adds from the field"];
    case 17: return [function() { var opened = shell.ipcPanel && shell.ipcPanel.popup.bodyItem; return opened && opened.active && opened.fieldFocused; }, 10000, "the popup opened by IPC add"];
    case 31: return [function() { return view && view.active; }, 10000, "the popup for autocomplete"];
    case 32: return [function() { return view.fieldFocused && view.band.fieldProgress === 1; }, 10000, "the add field for autocomplete, grown"];
    case 33: return [function() { return shell.calls("add").length === shell.callsBefore + 1 && !view.addBusy && !store.busy; }, 15000, "the add after autocomplete"];
    case 34: return [function() { return view.fieldFocused; }, 10000, "the add field for sections and people"];
    case 41: return [function() { return view.fieldFocused; }, 10000, "the empty field, to click away from"];
    case 42: return [function() { return shell.clickedAway && view.view === "inbox" && view.fieldFocused; }, 10000, "the empty field again, in the Inbox"];
    case 43: return [function() { return view.fieldFocused; }, 10000, "the field for search and drafts"];
    case 44: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active && v.fieldFocused; }, 10000, "the reopened popup with the draft"];
    case 45: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active; }, 10000, "the reopened popup after Esc"];
    case 46: return [function() { return view.fieldFocused; }, 10000, "the field for a draft before search"];
    case 49: return [function() { return shell.headingsChecked && view.fieldFocused; }, 15000, "the headings checked, the field for an add that ends after closing"];
    case 50: return [function() { return !view.addBusy && !one.opened; }, 15000, "the add's reply, the popup closed"];
    case 51: return [function() { return one.opened && view.active; }, 10000, "the reopened popup"];
    case 52: return [function() { return shell.unseenChecked && view.fieldFocused; }, 15000, "the unseen failed add checked, the field for an add edited after submitting"];
    case 53: return [function() { return !view.addBusy && !one.opened; }, 15000, "the second add's reply"];
    case 54: return [function() { return one.opened && view.active && view.fieldFocused; }, 10000, "the reopened popup with the edit"];
    case 55: return [function() { return !view.addBusy && !store.busy && shell.calls("sync").length > shell.callsBefore; }, 15000, "an add with an unknown outcome, then a sync"];
    case 56: return [function() { return Kit.FoamyI18n.language === "no" && view.fieldFocused; }, 10000, "Norwegian"];
    case 57: return [function() { return !view.addBusy && !store.busy && shell.calls("sync").length > shell.callsBefore; }, 15000, "the helper reported an unknown outcome, then the panel synced"];
    case 58: return [function() { return shell.othersChecked && store.othersTasks === "hide" && Kit.FoamyI18n.language === "en" && one.opened && view && view.active; }, 10000, "the setting shown, then back to hide"];
    case 59: return [function() { return view.fieldFocused; }, 10000, "the field for an add across two monitors"];
    case 60: return [function() { var v = two.popup.bodyItem; return two.opened && v && v.active && (shell.restoreCase.startsWith("settings") ? v.editingSettings && v.settingsPage.backTarget.activeFocus : v.fieldFocused) && shell.held("add"); }, 10000, "the other monitor's popup with the draft, the add held"];
    case 61: return [function() { var v = two.popup.bodyItem; return !store.busy && !v.addBusy && shell.calls("add").length > shell.callsBefore; }, 15000, "the add from the first monitor answered"];
    case 62: return [function() { return !store.busy; }, 15000, "the sync of the poll after midnight"];
    case 63: return [function() { return !store.busy && shell.calls("sync").length > shell.callsBefore; }, 15000, "a sync reply after another midnight"];
    case 65: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active && v.pref("afterAdd") === "keep"; }, 10000, "the popup with Keep the field open"];
    case 66: return [function() { return view.fieldFocused && view.band.fieldProgress === 1; }, 10000, "the add field (keep)"];
    case 67: return [function() { return shell.calls("add").length === shell.callsBefore + 1 && !view.addBusy && !store.busy; }, 15000, "the add with Enter (keep)"];
    case 68: return [function() { return shell.calls("add").length === shell.callsBefore + 6 && !store.addPending && !store.busy; }, 20000, "the add with Shift+Enter (keep)"];
"""

STEPS = r"""
    case 13:
      if (!check(view.fieldFocused && view.field.placeholderText === "Add a task for Thursday 19 November…", "Upcoming adds for tomorrow (" + view.field.placeholderText + ")")) return;
      ev.keyClick(Qt.Key_2, Qt.AltModifier, -1);
      break;
    case 14:
      if (!check(view.view === "today" && view.fieldFocused, "Alt+2 while typing shows Today and keeps the caret (" + view.view + ")")) return;
      // A paste the band's field refuses: the line under the band says why.
      shell.refusedPaste("the band's field", view.field, function() { return shell.find(view, "errorLine"); }, null, function() {
        shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
        var edits = [
          { sent: "fold", expected: "folder", caret: 5 },
          { sent: "folder", expected: "folder", caret: 5 },
          { sent: "a", append: "another task", removeFirst: true, expected: "another task", caret: 0 },
          { sent: "folders", append: "s for John", expected: "folders for John", caret: 6 },
          { sent: "fold", append: "ers for John", retype: "f", expected: "folders for John", caret: 1 }
        ];
        var failures = [];
        function exerciseEdit(index) {
          if (index === edits.length) {
            if (check(!failures.length, "held replies preserve replacement drafts and carets: " + JSON.stringify(failures)))
              shell.defaultSubmitReplies(view);
            return;
          }
          var edit = edits[index];
          view.openAdd();
          view.field.selectAll();
          for (var key of edit.sent) ev.keyClickChar(key, Qt.NoModifier, -1);
          shell.hold("add");
          ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
          for (var c of (edit.append || "")) ev.keyClickChar(c, Qt.NoModifier, -1);
          if (edit.retype) {
            view.field.select(0, edit.retype.length);
            ev.keyClickChar(edit.retype, Qt.NoModifier, -1);
          } else if (edit.removeFirst) {
            ev.keyClick(Qt.Key_Home, Qt.NoModifier, -1);
            ev.keyClick(Qt.Key_Delete, Qt.NoModifier, -1);
          } else {
            view.field.select(0, edit.sent.length);
            ev.keyClick(Qt.Key_V, Qt.ControlModifier, -1);
          }
          wait.waitFor(function() { return !view.field.pasteRunning; }, 5000, function(edited) {
            if (!check(edited && view.field.text === edit.expected && view.addBusy, "the replacement lands before the reply: " + edit.sent)) return;
            view.field.cursorPosition = edit.caret;
            shell.release("add");
            wait.waitFor(function() { return !view.addBusy && !store.busy; }, 15000, function(added) {
              if (!check(added, "the held add finished")) return;
              if (!view.fieldFocused || view.field.text !== edit.expected || view.field.cursorPosition !== edit.caret)
                failures.push({ sent: edit.sent, expected: edit.expected, actual: view.field.text, caret: view.field.cursorPosition });
              exerciseEdit(index + 1);
            });
          });
        }
        exerciseEdit(0);
      });
      break;
    case 15:
      if (!check(one.opened && !view.fieldOpen && view.cursor.index === view.addStop && store.addDraft === "", "the default closes only the input and returns keyboard focus to Add")) return;
      // Exercise the existing close-panel preference in the subsequent scenarios.
      one.prefs.save("afterAdd", "close");
      view.openAdd();
      // With text, leaving the field keeps it open.
      ev.keyClickChar("x", Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      break;
    case 16:
      if (!check(view.fieldOpen && !view.fieldFocused && view.field.text === "x", "a field with text stays open when it loses the keys")) return;
      view.field.text = "";
      view.closeField();
      // Search: "/" from the list opens the slot as a search field.
      view.cursor.index = view.firstRowStop;
      view.focusList();
      var viewRows = JSON.stringify(view.rows.map(function(row) { return row.key; }));
      var listBefore = view.listHeight;
      view.cursor.emitTextKey(view, "/");
      // Nothing typed yet: the view stays, its tab selected, the card as tall.
      if (!check(view.searching && !view.searchActive && JSON.stringify(view.rows.map(function(row) { return row.key; })) === viewRows && shell.find(view, "viewSwitch").value === view.view && view.listHeight === listBefore, "search opened: the view's rows and tab stay")) return;
      for (var c of "parcel") ev.keyClickChar(c, Qt.NoModifier, -1);
      if (!check(view.searching && view.fieldOpen && view.query === "parcel", "typing searches in the slot (" + view.query + ")")) return;
      var found = view.rows.map(function(row) { return row.kind === "task" ? row.id : row.title; });
      if (!check(JSON.stringify(found) === JSON.stringify(["Inbox", "t9"]), "search finds the parcel, grouped by project (" + JSON.stringify(found) + ")")) return;
      // The results: no tab selected, their count, the match bold in the
      // title, and a card never shorter than when search started.
      var parcelRow = shell.builtRows(view).find(function(r) { return r.entry.id === "t9"; });
      var parcelRuns = shell.find(parcelRow, "taskTextRuns");
      var boldRuns = parcelRuns.children.filter(function(run) { return run.text !== undefined && run.font.weight === Font.DemiBold; }).map(function(run) { return run.text; });
      var searchCount = shell.find(view, "searchCount");
      if (!check(shell.find(view, "viewSwitch").value === "" && searchCount.visible && searchCount.text === "1 task" && parcelRuns.visible && !shell.find(parcelRow, "taskText").visible && JSON.stringify(boldRuns) === JSON.stringify(["parcel"]) && view.listHeight === listBefore, "results: the count, the match bold, the card as tall (" + JSON.stringify([searchCount.text, boldRuns, view.listHeight, listBefore]) + ")")) return;
      // No match: why, and the query as a new task.
      for (var z of "zz") ev.keyClickChar(z, Qt.NoModifier, -1);
      var stateText = shell.find(view, "stateText");
      var addQuery = shell.find(view, "stateButton");
      if (!check(view.rows.length === 0 && stateText.text === "No open task matches “parcelzz”" && addQuery.visible && addQuery.text === "Add as a task" && view.listHeight === listBefore, "no match: why, Add as a task (" + JSON.stringify([stateText.text, addQuery.text]) + ")")) return;
      // The column places the new button at its next polish: now, for the click.
      shell.find(view, "stateBox").forceLayout();
      ev.mouseClick(addQuery, addQuery.width / 2, addQuery.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!view.searching && view.adding && view.fieldFocused && view.field.text === "parcelzz" && view.field.cursorPosition === 8, "Add as a task: the query in the add field (" + JSON.stringify(view.field.text) + ")")) return;
      view.field.text = "";
      view.closeField();
      // Esc from Quick Add sets byKeys (the accent border on +), even when
      // opened after pointer hover; the field's × clears byKeys.
      var addBtn = shell.find(view.band, "addAction");
      var searchBtn = shell.find(view.band, "searchAction");
      view.cursor.hover(view.firstRowStop);
      view.cursor.emitTextKey(view, "a");
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.fieldOpen && view.cursor.index === view.addStop && view.cursor.byKeys && addBtn.border.width === 1, "Esc from Quick Add sets the keys' cursor border on + (" + JSON.stringify([view.cursor.index, view.cursor.byKeys, addBtn.border.width]) + ")")) return;
      view.activate(true);
      for (var ca of "Milk") ev.keyClickChar(ca, Qt.NoModifier, -1);
      var addCloseBtn = shell.find(view, "fieldClose");
      ev.mouseClick(addCloseBtn, addCloseBtn.width / 2, addCloseBtn.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!view.fieldOpen && !view.cursor.byKeys && addBtn.border.width === 0, "Quick Add's × clears the keys' cursor border (" + JSON.stringify([view.cursor.index, view.cursor.byKeys, addBtn.border.width]) + ")")) return;
      // The field's × leaves search without the keys' cursor border.
      view.goTo(view.searchStop);
      view.activate(true);
      for (var c2 of "parcel") ev.keyClickChar(c2, Qt.NoModifier, -1);
      var searchClose = shell.find(view, "fieldClose");
      if (!check(searchClose.tooltipText === "Close search", "search's × says so (" + searchClose.tooltipText + ")")) return;
      ev.mouseClick(searchClose, searchClose.width / 2, searchClose.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!view.searching && !view.fieldOpen && !view.cursor.byKeys && searchBtn.border.width === 0 && view.query === "" && JSON.stringify(view.rows.map(function(row) { return row.key; })) === viewRows, "the field's × left search without the keys' cursor border (" + JSON.stringify([view.cursor.byKeys, searchBtn.border.width]) + ")")) return;
      view.cursor.hover(view.firstRowStop);
      view.focusList();
      view.cursor.emitTextKey(view, "/");
      for (var c3 of "parcel") ev.keyClickChar(c3, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(view.searching && view.field.text === "", "Esc with text clears it")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.searching && !view.fieldOpen && view.cursor.index === view.searchStop && view.cursor.byKeys && searchBtn.border.width === 1 && one.opened, "Esc when empty leaves search, the keys' cursor border on Search (" + JSON.stringify([view.cursor.index, view.cursor.byKeys, searchBtn.border.width]) + ")")) return;
      // A long list: Small grows past the old 13 rows, up to the popup's
      // cap (70% of the screen); the rows fade out at an edge where the
      // list continues.
      var longList = shell.snapshot();
      for (var li = 0; li < 40; li++)
        longList.tasks.push(Fixtures.task("l" + li, "Long " + li, "home", { due: Fixtures.due(shell.today), child_order: 200 + li }));
      store.snapshot = longList;
      var smallList = view.list;
      var fadeTop = shell.find(view, "listFadeTop");
      var fadeBottom = shell.find(view, "listFadeBottom");
      if (!check(view.listHeight > Kit.FoamyStyle.rowHeight * 13 && one.popup.contentHeight <= Math.round(one.popup.screenH * 0.7) && fadeBottom.visible && !fadeTop.visible, "a long list: taller than 13 rows, under the cap, a fade at the bottom (" + JSON.stringify([view.listHeight, one.popup.contentHeight, one.popup.screenH]) + ")")) return;
      // Twice: the first pass builds the last rows, which corrects the
      // list's estimated height.
      smallList.positionViewAtEnd();
      smallList.forceLayout();
      smallList.positionViewAtEnd();
      if (!check(fadeTop.visible && !fadeBottom.visible, "scrolled to the end: the fade at the top only (" + JSON.stringify([smallList.contentY, smallList.contentHeight, smallList.height, smallList.originY, smallList.atYEnd]) + ")")) return;
      smallList.positionViewAtBeginning();
      store.snapshot = shell.snapshot();
      // Moving without typing. The cursor row shows Tomorrow and the menu
      // of days in its time's place (not on a repeating task).
      view.setView("today");
      // A new rows array rebuilds the delegates: lay them out, then look.
      var rowOf = function(id) { view.list.forceLayout(); return shell.builtRows(view).find(function(r) { return r.entry.id === id; }); };
      view.goTo(view.stopOf("t4"));
      var t4Row = rowOf("t4");
      var tomorrowAction = shell.find(t4Row, "tomorrowAction");
      if (!check(shell.find(t4Row, "rowActions").visible && tomorrowAction.visible && !shell.find(t4Row, "taskTime").visible, "the cursor row: Tomorrow and the date menu in the time's place")) return;
      view.goTo(view.stopOf("t3"));
      var t3Row = rowOf("t3");
      if (!check(shell.find(t3Row, "rowActions").visible && shell.find(t3Row, "tomorrowAction").visible && shell.find(t3Row, "dateAction").visible, "a repeating task: Tomorrow and the date picker, for this occurrence")) return;
      view.goTo(view.stopOf("t4"));
      ev.mouseClick(tomorrowAction, tomorrowAction.width / 2, tomorrowAction.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      t4Row = rowOf("t4");
      if (!check(store.moves.t4 === Model.addDays(shell.today, 1) && shell.find(t4Row, "taskDate").text === "Tomorrow 14:00" && shell.find(t4Row, "undo").visible && !shell.find(t4Row, "rowActions").visible, "Tomorrow: the row says Tomorrow 14:00, with Undo (" + JSON.stringify([store.moves, shell.find(t4Row, "taskDate").text, shell.find(t4Row, "undo").visible, shell.find(t4Row, "rowActions").visible, t4Row.entry.id]) + ")")) return;
      var t4Undo = shell.find(t4Row, "undo");
      ev.mouseClick(t4Undo, t4Undo.width / 2, t4Undo.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      t4Row = rowOf("t4");
      if (!check(Object.keys(store.moves).length === 0 && !store.pending && shell.find(t4Row, "rowActions").visible && !shell.find(t4Row, "undo").visible, "Undo: the move is gone, nothing waits, the actions are back")) return;
      // The date picker (a click on the row's calendar): in the card, its
      // picks move the task; d opens it from the keys, the caret in its
      // field; words there go to Todoist as the task's due string.
      view.goTo(view.stopOf("t4"));
      var dateAction = shell.find(t4Row, "dateAction");
      ev.mouseClick(dateAction, dateAction.width / 2, dateAction.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      var dayMenu = view.dateMenuItem;
      var dayTexts = dayMenu.menu.entries.map(function(e) { return e.text; });
      if (!check(dayMenu.opened && dayMenu.menu.overlayItem.parent !== one.popup.cardItem && dayMenu.menu.overlayItem.parent.parent === null && JSON.stringify(dayTexts) === JSON.stringify(["Today", "Tomorrow", "This weekend", "Next week", "No date"]) && view.blocked, "the date picker: a popover in the panel's window, Today, Tomorrow, This weekend, Next week, No date (" + JSON.stringify(dayTexts) + ")")) return;
      dayMenu.menu.activate(dayMenu.menu.entries.findIndex(function(e) { return e.text === "No date"; }));
      t4Row = rowOf("t4");
      if (!check(!dayMenu.opened && store.moves.t4 === "" && shell.find(t4Row, "taskDate").text === "No date", "No date: the row says so, undoable")) return;
      store.undo("t4");
      view.focusList();
      view.cursor.emitTextKey(view, "d");
      if (!check(dayMenu.opened && dayMenu.field.inputActiveFocus && dayMenu.menu.currentIndex === -1, "d opens the picker from the keys, the caret in its field")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.cursor.emitTextKey(view, "d");
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(), { results: { t4: "ok" } })));
      for (var w1 of "fri") ev.keyClickChar(w1, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      var wordsJob = [store.current].concat(store.queue).find(function(job) { return !!job && !!job.extra && job.extra.update === "t4"; });
      // (What it sent is checked in the next step, once the helper ran.)
      if (!check(!dayMenu.opened && !!wordsJob && !Model.has(store.editorSaves, wordsJob.extra.request) && store.error === "", "words in the picker: a save of t4, its failure for the error line (" + JSON.stringify(wordsJob) + ")")) return;
      // T on an Overdue row: as the heading's Move to today; elsewhere nothing.
      view.goTo(view.stopOf("t4"));
      view.cursor.emitTextKey(view, "T", Qt.ShiftModifier);
      if (!check(Object.keys(store.moves).length === 0, "T on a row due today does nothing (" + JSON.stringify(store.moves) + ")")) return;
      view.goTo(view.stopOf("t2"));
      view.cursor.emitTextKey(view, "T");
      if (!check(Object.keys(store.moves).length === 0, "T without Shift (Caps Lock) does nothing (" + JSON.stringify(store.moves) + ")")) return;
      ev.keyClickChar("T", Qt.ShiftModifier, -1);
      if (!check(store.moves.t1 === shell.today && store.moves.t2 === shell.today && Object.keys(store.moves).length === 2, "Shift+T on an Overdue row: both overdue tasks (" + JSON.stringify(store.moves) + ")")) return;
      store.undo("t1");
      store.undo("t2");
      // A moved row still stands under Overdue: T there moves the others.
      store.moveToTomorrow("t2");
      ev.keyClickChar("T", Qt.ShiftModifier, -1);
      if (!check(store.moves.t1 === shell.today && store.moves.t2 === Model.addDays(shell.today, 1) && Object.keys(store.moves).length === 2, "Shift+T on a moved row under Overdue: the other overdue task (" + JSON.stringify(store.moves) + ")")) return;
      store.undo("t1");
      store.undo("t2");
      // Overdue's Move to today: its tasks, each with Undo.
      var moveAll = shell.find(view, "moveAllToToday");
      if (!check(moveAll.visible, "Today's Overdue heading offers Move to today")) return;
      ev.mouseClick(moveAll, moveAll.width / 2, moveAll.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(store.moves.t1 === shell.today && store.moves.t2 === shell.today && Object.keys(store.moves).length === 2, "Move to today: both overdue tasks (" + JSON.stringify(store.moves) + ")")) return;
      store.move("t4", Model.addDays(shell.today, 1));
      // The undo window ends: one apply call, the time kept.
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(), { results: { t1: "ok", t2: "ok", t4: "ok" } })));
      store.flushCompletions();
      var moveJob = [store.current].concat(store.queue).find(function(job) { return !!job && job.command === "apply" && !job.extra.update; });
      var moveInput = moveJob ? JSON.parse(moveJob.input) : null;
      var t4Raw = shell.snapshot().tasks.find(function(t) { return t.id === "t4"; }).due.date;
      if (!check(moveInput && JSON.stringify(moveInput.commands) === JSON.stringify([{ op: "due", id: "t1", date: shell.today }, { op: "due", id: "t2", date: shell.today }, { op: "due", id: "t4", date: Model.addDays(shell.today, 1) + t4Raw.slice(10) }]) && t4Raw.length > 10, "the moves go in one call; t4 keeps its time (" + (moveJob ? moveJob.input : "none") + ")")) return;
      // IPC add: the popup opens with the field open and focused.
      one.close();
      shell.afterClose(function() {
        // One handler per shell: the leading monitor's instance.
        var handler = one.data.concat(two.data).find(function(item) { return item.target === "foamy.todoist" && item.enabled && typeof item.add === "function"; });
        shell.ipcPanel = one.data.indexOf(handler) >= 0 ? one : two;
        handler.add();
      });
      break;
    case 17:
      var wordsSent = shell.calls("apply").map(function(call) { return JSON.parse(call.slice("apply ".length)).commands; }).filter(function(commands) { return commands.length === 1 && commands[0].id === "t4" && commands[0].op === "update" && !commands[0].due_lang; });
      if (!check(JSON.stringify(wordsSent) === JSON.stringify([[{ op: "update", id: "t4", due_string: "fri" }]]), "the picker's words went as t4's due string (" + JSON.stringify(wordsSent) + ")")) return;
      var ipcView = shell.ipcPanel.popup.bodyItem;
      var ipcHandler = shell.ipcPanel.data.find(function(item) { return item.target === "foamy.todoist" && item.enabled && typeof item.add === "function"; });
      if (!check(shell.ipcPanel.opened && ipcView.fieldOpen && ipcView.fieldFocused && !ipcView.searching, "IPC add opened the field, focused")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!ipcView.fieldOpen, "Esc closed it")) return;
      // IPC add while already open on Settings (with a dropdown open), with
      // dateMenu open, or on Small's task page (with its menu open) exits
      // Settings, closes open menus/overlays and focuses Quick Add.
      ipcView.settingsRequested();
      var ipcDropdown = shell.find(ipcView.settingsPage, "panelWidth");
      ipcDropdown.open();
      if (!check(ipcView.editingSettings && ipcDropdown.popupOpen, "Settings and a dropdown are open before IPC add")) return;
      ipcHandler.add();
      if (!check(!ipcView.editingSettings && !ipcDropdown.popupOpen && ipcView.band.visible && ipcView.fieldOpen && ipcView.fieldFocused && !ipcView.searching, "IPC add exits Settings, closes its dropdown and focuses Quick Add (" + JSON.stringify([ipcView.editingSettings, ipcDropdown.popupOpen, ipcView.fieldOpen, ipcView.fieldFocused]) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ipcView.goTo(ipcView.stopOf("t4"));
      ipcView.cursor.emitTextKey(ipcView, "d");
      if (!check(ipcView.dateMenuItem.opened && store.holdingUndo, "dateMenu is open before IPC add")) return;
      ipcHandler.add();
      if (!check(!ipcView.dateMenuItem.opened && !store.holdingUndo && ipcView.fieldOpen && ipcView.fieldFocused, "IPC add closes dateMenu and focuses Quick Add (" + JSON.stringify([ipcView.dateMenuItem.opened, store.holdingUndo, ipcView.fieldOpen, ipcView.fieldFocused]) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ipcView.openTask("t4", false);
      ipcView.editor.openPriorityMenu(false);
      if (!check(ipcView.pageShown && ipcView.editor.menu.opened && store.holdingUndo, "the task page and its menu are open before IPC add")) return;
      ipcHandler.add();
      if (!check(!ipcView.pageShown && !ipcView.editor.menu.opened && !store.holdingUndo && ipcView.band.visible && ipcView.fieldOpen && ipcView.fieldFocused, "IPC add closes the task page and its menu and focuses Quick Add (" + JSON.stringify([ipcView.pageShown, ipcView.editor.menu.opened, ipcView.fieldOpen, ipcView.fieldFocused]) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      // The field's ×: the text and the field go at once, nothing is kept.
      ipcView.openAdd();
      for (var cx of "Milk") ev.keyClickChar(cx, Qt.NoModifier, -1);
      var fieldClose = shell.find(ipcView, "fieldClose");
      if (!check(fieldClose.visible && fieldClose.tooltipText === "Cancel", "the add field has its × (" + fieldClose.tooltipText + ")")) return;
      ev.mouseClick(fieldClose, fieldClose.width / 2, fieldClose.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!ipcView.fieldOpen && ipcView.field.text === "" && Plugin.TodoStore.addDraft === "" && !ipcView.field.inputActiveFocus, "the × closed the field, its text gone (" + JSON.stringify([ipcView.fieldOpen, ipcView.field.text]) + ")")) return;
      shell.ipcPanel.close();
      one.open();
      // A sync that fails keeps the data and says why.
      shell.put("reply-sync.json", JSON.stringify({ ok: false, code: "NETWORK", error: "Can't reach Todoist. Check your connection." }));
      shell.callsBefore = shell.calls("sync").length;
      store.sync();
      break;
    case 31:
      view.openAdd();
      break;
    case 32:
      var list = shell.find(view, "suggestions");
      var shown = function() { return list.visible ? view.suggest.items.map(function(item) { return item.name; }) : []; };
      shell.callsBefore = shell.calls("add").length;
      ev.keyClickChar("#", Qt.NoModifier, -1);
      if (!check(list.visible && JSON.stringify(shown()) === JSON.stringify(["Home", "Inbox", "Launch", "Reading list", "Work"]), "# lists the projects (" + JSON.stringify(shown()) + ")")) return;
      if (!check(shell.find(list, "suggestion-Home").hasCursor, "the first one is highlighted")) return;
      ev.keyClickChar("o", Qt.NoModifier, -1);
      if (!check(JSON.stringify(shown()) === JSON.stringify(["Home", "Inbox", "Work"]), "typing narrows it (" + JSON.stringify(shown()) + ")")) return;
      // ↓ then Enter: inserted, not added.
      ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.field.text === "#Inbox " && view.field.cursorPosition === 7 && !list.visible && view.fieldFocused && !view.addBusy, "↓ Enter inserts #Inbox (" + JSON.stringify(view.field.text) + ")")) return;
      // @: the labels; Tab inserts, and doesn't switch panels.
      for (var ch of "@of") ev.keyClickChar(ch, Qt.NoModifier, -1);
      if (!check(JSON.stringify(shown()) === JSON.stringify(["office"]), "@ lists the labels (" + JSON.stringify(shown()) + ")")) return;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(view.field.text === "#Inbox @office " && one.opened && view.fieldFocused, "Tab inserts @office (" + JSON.stringify(view.field.text) + ")")) return;
      // Esc closes only the list; the next Esc clears as before.
      for (var h of "#Ho") ev.keyClickChar(h, Qt.NoModifier, -1);
      if (!check(list.visible, "#Ho shows the list")) return;
      // While it shows, the footer says what its keys do.
      var listHints = function() { return shell.footerHints(view); };
      if (!check(JSON.stringify(listHints()) === JSON.stringify(["↑↓ Choose", "↵ Tab Insert", "Esc Close list"]), "the footer: the list's keys, Enter and Tab as one hint (" + JSON.stringify(listHints()) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!list.visible && view.field.text === "#Inbox @office #Ho" && view.fieldOpen && view.fieldFocused, "Esc closed only the list")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(view.field.text === "" && view.fieldOpen, "the next Esc cleared the text")) return;
      // No match: no list.
      for (var z of "#zzz") ev.keyClickChar(z, Qt.NoModifier, -1);
      if (!check(!list.visible, "no match, no list")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      // A click inserts; the field keeps the keys.
      for (var l of "#La") ev.keyClickChar(l, Qt.NoModifier, -1);
      var row = shell.find(list, "suggestion-Launch");
      ev.mouseClick(row, row.width / 2, row.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(view.field.text === "#Launch " && view.fieldFocused && !list.visible, "a click inserts #Launch (" + JSON.stringify(view.field.text) + ")")) return;
      // A project typed in full (another case): the list shows it, the
      // footer says Enter adds, and Enter adds (Shift: and the field stays).
      for (var hm of "x #home") ev.keyClickChar(hm, Qt.NoModifier, -1);
      if (!check(list.visible && shell.find(list, "suggestion-Home").hasCursor && JSON.stringify(listHints()) === JSON.stringify(["↑↓ Choose", "↵ Add, close panel", "Tab Insert", "Esc Close list"]), "#home typed in full: Home highlighted, the footer says Enter adds (" + JSON.stringify(listHints()) + ")")) return;
      ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      if (!check(view.field.text === "#Launch x #home" && view.addBusy, "Shift+Enter added it as typed (" + JSON.stringify(view.field.text) + ")")) return;
      break;
    case 33:
      if (!check(JSON.parse(shell.calls("add").pop().slice("add ".length)).text === "#Launch x #home", "Enter on a project typed in full added the text")) return;
      // Search never suggests.
      view.startSearch();
      ev.keyClickChar("#", Qt.NoModifier, -1);
      if (!check(view.searching && !shell.find(view, "suggestions").visible, "no list in search")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.openAdd();
      break;
    case 34:
      // /: the sections of the #project before it.
      var list = shell.find(view, "suggestions");
      for (var a of "#Work /re") ev.keyClickChar(a, Qt.NoModifier, -1);
      if (!check(list.visible && JSON.stringify(view.suggest.items.map(function(i) { return i.name; })) === JSON.stringify(["Review"]), "/ lists Work's sections")) return;
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.field.text === "#Work /Review " && !view.addBusy, "Enter inserts /Review (" + JSON.stringify(view.field.text) + ")")) return;
      // +: the people of a shared #project, the email beside the name.
      view.field.text = "";
      for (var b of "#Launch +b") ev.keyClickChar(b, Qt.NoModifier, -1);
      var bo = shell.find(list, "suggestion-Bo Ek");
      if (!check(list.visible && bo && shell.find(bo, "suggestionDetail").text === "bo@example.com", "+ lists Launch's people with their email")) return;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(view.field.text === "#Launch +Bo\\ Ek ", "Tab inserts +Bo\\ Ek (" + JSON.stringify(view.field.text) + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      // The footer's Todoist button: a cursor stop; Enter opens the view in the browser.
      var button = shell.find(view, "openTodoist");
      // The keys on the footer's refresh button: its border.
      view.goTo(view.refreshStop);
      if (!check(view.footer.refreshButton.hasCursor && view.footer.refreshButton.border.width === 1, "the keys on refresh draw its border (" + view.footer.refreshButton.border.width + ")")) return;
      view.cursor.index = view.openStop;
      if (!check(button.visible && button.hasCursor && button.label === "Todoist", "the footer button has the cursor")) return;
      shell.expectedUrl = Model.webUrl(view.view, view.projectId);
      view.returnRequested();
      view.activateRequested(Qt.NoModifier);
      break;
    case 41:
      // The empty field's own right-click menu keeps it open; a click on a
      // tab beside the open menu closes both. Then a click on a tab while
      // the empty field has the keys: it closes, the view switches, and +
      // doesn't get the cursor.
      view.setView("today");
      shell.emptyFieldMenu(view, function() {
        view.setView("today");
        var tab = shell.find(shell.find(view, "viewSwitch"), "foamyTab0");
        ev.mouseClick(tab, tab.width / 2, tab.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
        if (!check(view.view === "inbox" && !view.fieldOpen && !view.fieldFocused && view.cursor.index !== view.addStop, "a tab click closed the empty field (" + view.view + ", " + view.fieldOpen + ", cursor " + view.cursor.index + ")")) return;
        view.openAdd();
        shell.clickedAway = true;
      });
      break;
    case 42:
      // A click on a ring: the field closes too.
      var ring = shell.find(shell.builtRows(view)[0], "ring");
      shell.ringTask = shell.builtRows(view)[0].entry.id;
      ev.mouseClick(ring, ring.width / 2, ring.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      if (!check(!view.fieldOpen && !view.fieldFocused && store.struck[shell.ringTask] === true, "a ring click closed the empty field")) return;
      store.undo(shell.ringTask);
      view.openAdd();
      break;
    case 43:
      // A view switch leaves search: the query never becomes a draft.
      view.closeField();
      view.startSearch();
      for (var q of "par") ev.keyClickChar(q, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_2, Qt.AltModifier, -1);
      if (!check(view.view === "today" && !view.searching && view.query === "" && view.field.text === "", "Alt+2 left search, no draft (" + JSON.stringify(view.field.text) + ")")) return;
      // A real draft stays across a view switch.
      view.openAdd();
      for (var d of "Draft") ev.keyClickChar(d, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_1, Qt.AltModifier, -1);
      if (!check(view.view === "inbox" && view.fieldOpen && view.field.text === "Draft", "the add draft stays across Alt+1")) return;
      // A suggestion that would make the task too long isn't put in.
      var long = "x".repeat(494) + " #Wo";
      view.field.text = long;
      view.field.cursorPosition = long.length;
      view.field.textEdited();
      if (!check(shell.find(view, "suggestions").visible, "the list shows near the limit")) return;
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.field.text === long && view.addError === "The task is too long for this suggestion" && !view.addBusy, "too long: not inserted, said so (" + view.addError + ")")) return;
      // The list closes so the reason at the field can be seen: red (no
      // add went out), and Enter is no retry.
      if (!check(!shell.find(view, "suggestions").visible && shell.addErrorLayout(view, view.addError, Kit.FoamyPalette.error) === "" && shell.footerHints(view)[0] === "↵ Add, close panel", "the reason at the field (" + shell.addErrorLayout(view, view.addError, Kit.FoamyPalette.error) + "; " + JSON.stringify(shell.footerHints(view)) + ")")) return;
      // Tab with text: nothing happens; the text stays.
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.field.text = "Keep me";
      view.field.cursorPosition = 7;
      shell.switches = 0;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Backtab, Qt.ShiftModifier, -1);
      if (!check(shell.switches === 0 && view.field.text === "Keep me" && view.fieldFocused && one.opened, "Tab with text did nothing (" + shell.switches + ")")) return;
      // The draft outlives the popup: reopened, the field has it, with the keys.
      one.close();
      shell.afterClose(function() {
        // Typed, never sent: the bar shows nothing.
        if (!check(shell.unseenShown() === "", "a draft never sent marks no bar: " + shell.unseenShown())) return;
        one.open();
      });
      break;
    case 44:
      var back = one.popup.bodyItem;
      if (!check(back.fieldOpen && back.field.text === "Keep me" && back.field.cursorPosition === 7, "the draft is back (" + JSON.stringify(back.field.text) + ")")) return;
      // Esc clears it; then it's gone for good.
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(back.field.text === "", "Esc cleared the draft")) return;
      // Tab in the empty field switches panels.
      shell.switches = 0;
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(shell.switches === 1, "Tab in an empty field switches panels (" + shell.switches + ")")) return;
      one.close();
      shell.afterClose(function() { one.open(); });
      break;
    case 45:
      var again = one.popup.bodyItem;
      if (!check(!again.fieldOpen && again.field.text === "", "no draft after Esc cleared it")) return;
      again.openAdd();
      break;
    case 46:
      // A draft started before a search comes back when the search ends:
      // Esc on the empty search, a view switch, a click on a tab. (The
      // band's buttons are inert while its field is open.)
      var leaves = [
        function() { ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1); ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1); },
        function() { ev.keyClick(Qt.Key_2, Qt.AltModifier, -1); },
        function() { var tab = shell.find(shell.find(view, "viewSwitch"), "foamyTab0"); ev.mouseClick(tab, tab.width / 2, tab.height / 2, Qt.LeftButton, Qt.NoModifier, -1); },
      ];
      for (var k of "Keep") ev.keyClickChar(k, Qt.NoModifier, -1);
      for (var n = 0; n < leaves.length; n++) {
        view.startSearch();
        if (!check(view.searching && view.field.text === "", "search " + n + " starts empty")) return;
        ev.keyClickChar("x", Qt.NoModifier, -1);
        leaves[n]();
        if (!check(!view.searching && view.fieldOpen && view.fieldFocused && view.field.text === "Keep" && view.field.cursorPosition === 4, "leave " + n + ": the draft is back (" + JSON.stringify(view.field.text) + ", " + view.fieldOpen + ", " + view.fieldFocused + ")")) return;
      }
      // Without a draft, leaving search goes back to the Add row.
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      view.startSearch();
      ev.keyClickChar("z", Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.searching && !view.fieldOpen && view.field.text === "" && view.cursor.index === view.searchStop && view.band.buttonsActive, "no draft: the field closes, the cursor on Search")) return;
      // The Inbox has one-line rows; Today then reuses them for two-line ones.
      view.setView("inbox");
      break;
    case 49:
      // Enter ("Close panel"): sent, the field and the panel close.
      for (var m of "Milk soon") ev.keyClickChar(m, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.addBusy && !one.opened && !view.fieldOpen && store.addDraft === "Milk soon", "Enter sent it and closed the panel, the text the draft meanwhile (" + one.opened + ", " + JSON.stringify(store.addDraft) + ")")) return;
      break;
    case 50:
      if (!check(store.addDraft === "", "the added text isn't a draft (" + JSON.stringify(store.addDraft) + ")")) return;
      if (!check(shell.unseenShown() === "", "an add that worked marks no bar: " + shell.unseenShown())) return;
      one.open();
      break;
    case 51:
      if (!check(!view.fieldOpen && view.field.text === "", "reopened without a draft (" + JSON.stringify(view.field.text) + ")")) return;
      shell.unseenAdd(view, function() {
        // The next steps' add answers after the popup closed.
        shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
        shell.put("slow-add", "1.5");
        shell.unseenChecked = true;
      });
      break;
    case 52:
      // Typed on after submitting: once added, what was typed after the
      // sent text stays the draft (as in the field), without its space.
      for (var e of "Eggs") ev.keyClickChar(e, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      for (var h of " and ham") ev.keyClickChar(h, Qt.NoModifier, -1);
      one.close();
      break;
    case 53:
      if (!check(store.addDraft === "and ham", "what was typed after the added text stays the draft (" + JSON.stringify(store.addDraft) + ")")) return;
      // Added, with typing after it: not a failed add.
      if (!check(shell.unseenShown() === "", "the draft after an add that worked marks no bar: " + shell.unseenShown())) return;
      one.open();
      break;
    case 54:
      if (!check(view.field.text === "and ham", "the typed-after text is back (" + JSON.stringify(view.field.text) + ")")) return;
      // Quick Add sent, no answer: the task may exist. Say so, keep the text, sync.
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      shell.put("slow-add", "");
      shell.callsBefore = shell.calls("sync").length;
      var workingCommand = store.helperCommand;
      store.helperCommand = function(args) { return args[0] === "add" ? ["/nonexistent/foamy-wrapper"] : workingCommand(args); };
      for (var b of "Call Bob") ev.keyClickChar(b, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      launchWait.waitFor(function() { return !view.addBusy && store.addErrorKind === "refused"; }, 10000, function(ok) {
        if (!check(ok && !store.busy && shell.calls("sync").length === shell.callsBefore, "an add that never started is refused without a refresh")) return;
        store.helperCommand = workingCommand;
        shell.put("exit-add", "124");
        ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      });
      break;
    case 55:
      if (!check(Plugin.TodoStore.addErrorKind === "unknown", "no answer: the task may exist (" + Plugin.TodoStore.addErrorKind + ")")) return;
      if (!check(view.field.text === "Call Bob" && view.fieldOpen, "the text is kept")) return;
      // Enter would add it again: no Retry.
      if (!check(shell.footerHints(view)[0] === "↵ Add, close panel", "no Retry when the task may exist (" + JSON.stringify(shell.footerHints(view)) + ")")) return;
      // Failed with the popup open: seen, so the bar shows nothing.
      if (!check(shell.unseenShown() === "", "a failure the open popup shows marks no bar: " + shell.unseenShown())) return;
      // The whole message shows at the field, wrapped, in the warning tone.
      if (!check(shell.addErrorLayout(view, shell.unknownText, Kit.FoamyPalette.warning, 2) === "", "the add error at standard width: " + shell.addErrorLayout(view, shell.unknownText, Kit.FoamyPalette.warning, 2))) return;
      shell.put("exit-add", "");
      shell.put("reply-add.json", JSON.stringify({ ok: false, code: "UNKNOWN_OUTCOME", error: shell.unknownText }));
      shell.pickLanguage("no");
      break;
    case 56:
      // The same in Norwegian (a longer text): sent again, as the field still holds it.
      shell.callsBefore = shell.calls("sync").length;
      ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
      break;
    case 57:
      // Small's band line starts with the day, capitalised as the rows' dates.
      var bandLine = view.band.meta;
      if (!check(view.view === "today" && /^Ons\. /.test(bandLine), "Norwegian: the band's line starts with a capital (" + bandLine + ")")) return;
      var norwegian = Kit.FoamyI18n.t(shell.unknownText);
      if (!check(norwegian !== shell.unknownText, "a Norwegian text (" + norwegian + ")")) return;
      if (!check(shell.addErrorLayout(view, norwegian, Kit.FoamyPalette.warning, 2) === "", "the add error in Norwegian: " + shell.addErrorLayout(view, norwegian, Kit.FoamyPalette.warning, 2))) return;
      view.field.selectAll();
      for (var k of "Buy #home") ev.keyClickChar(k, Qt.NoModifier, -1);
      var hints = shell.find(view, "keyHints");
      hints.forceLayout();
      if (!check(view.suggestTyped && hints.width <= view.footer.width - 2 * view.footer.horizontalPadding, "all four Norwegian suggestion hints fit the Small footer (" + hints.width + ")")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      shell.pickLanguage("en");
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      // Tasks assigned to others: hidden by default, shown by the setting at
      // once (no sync), in the rows and the bar number.
      view.setView("today");
      var assigned = shell.snapshot();
      assigned.tasks = assigned.tasks.map(function(task) { return task.id === "t3" ? Object.assign({}, task, { responsible_uid: "7" }) : task; });
      store.snapshot = assigned;
      var count = one.barContent.countLabel;
      var hiddenCount = Number(count.text);
      if (!check(store.othersTasks === "hide" && !view.rows.some(function(row) { return row.id === "t3"; }), "hidden by default")) return;
      shell.callsBefore = shell.calls("sync").length;
      one.prefs.save("othersTasks", "show");
      wait.waitFor(function() { return store.othersTasks === "show"; }, 5000, function(ok) {
        if (!check(ok, "the setting was saved")) return;
        if (!check(view.rows.some(function(row) { return row.id === "t3"; }) && Number(count.text) === hiddenCount + 1, "shown: the row and one more in the bar (" + count.text + " vs " + hiddenCount + ")")) return;
        if (!check(shell.calls("sync").length === shell.callsBefore && !store.busy, "no sync for it")) return;
        one.prefs.save("othersTasks", "hide");
        shell.othersChecked = true;
      });
      break;
    case 58:
      if (shell.restoreCase === "unchanged" && !check(!view.rows.some(function(row) { return row.id === "t3"; }), "hidden again")) return;
      if (shell.restoreCase === "settings" && !check(!view.fieldOpen && view.field.text === "", "opening after Search keeps both completed tasks out of Quick Add (" + view.field.text + ")")) return;
      // An add in flight is the shell's, not the popup's: sent on one
      // monitor, the popup closed, the other monitor's popup opened before
      // the reply shows the text as being added (no second add on Enter),
      // and drops it once added. The add is held until then.
      shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
      shell.hold("add");
      shell.callsBefore = shell.calls("add").length;
      view.openAdd();
      break;
    case 59:
      one.prefs.save("afterAdd", shell.restoreCase.startsWith("settings") ? "close" : "closeInput");
      view.field.selectAll();
      for (var k of "Buy milk") ev.keyClickChar(k, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (shell.restoreCase.startsWith("settings")) {
        if (!check(!one.opened && store.addPending, "Close panel leaves the add pending")) return;
        var secondButton = shell.barButtons()[1];
        shell.afterClose(function() {
          ev.mouseClick(secondButton, secondButton.width / 2, secondButton.height / 2, Qt.RightButton, Qt.NoModifier, -1);
        });
      } else {
        if (!check(view.addBusy && one.opened && view.fieldOpen, "Close input waits for the add on the first monitor")) return;
        one.close();
        two.open();
      }
      break;
    case 60:
      var other = two.popup.bodyItem;
      if (!check(other.field.text === "Buy milk", "the other popup has the text (" + JSON.stringify(other.field.text) + ")")) return;
      if (shell.restoreCase === "settingsIdle") {
        shell.release("add");
        break;
      }
      if (shell.restoreCase === "settings") {
        ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
        if (!check(!other.editingSettings && other.fieldOpen, "Back from Settings restores the pending draft")) return;
        other.field.focusInput();
        ev.keyClick(Qt.Key_End, Qt.NoModifier, -1);
      }
      if (!check(other.addBusy && shell.find(other, "addSpinner").visible, "the restored field shows the pending add")) return;
      if (shell.restoreCase === "replace") other.field.selectAll();
      if (shell.restoreCase !== "unchanged") {
        for (var k13 of (shell.restoreCase === "replace" ? "Buy bread" : " and eggs")) ev.keyClickChar(k13, Qt.NoModifier, -1);
      }
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      shell.release("add");
      break;
    case 61:
      var second = two.popup.bodyItem;
      if (!check(shell.calls("add").length === shell.callsBefore + 1, "Enter on the other monitor added nothing more (" + JSON.stringify(shell.calls("add")) + ")")) return;
      if (shell.restoreCase !== "replace" && !check(store.addDraft === "", "the confirmed text leaves the parked draft")) return;
      if (shell.restoreCase === "settingsIdle") {
        if (!check(second.editingSettings && second.settingsPage.backTarget.activeFocus, "confirmation leaves the keys in Settings")) return;
        ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
        if (!check(!second.editingSettings && !second.fieldOpen && second.band.buttonsActive, "Back shows the task list after Settings received the confirmation")) return;
      } else {
        var expectedDraft = {unchanged: "", append: "and eggs", replace: "Buy bread", settings: "and eggs"}[shell.restoreCase];
        if (!check(two.opened && second.fieldOpen && second.fieldFocused && second.field.text === expectedDraft, "the restored input keeps its focus and next draft after confirmation (" + shell.restoreCase + ": " + second.field.text + ")")) return;
      }
      if (shell.restoreCase === "replace") {
        // Finish the replacement, then close from Search. Reopening must not
        // bring back the completed task once parked by the first monitor.
        ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
        shell.step = 58;
        shell.restoreCase = "settings";
        wait.waitFor(function() { return !store.busy && !second.fieldOpen; }, 10000, function(added) {
          if (!check(added && shell.calls("add").length === shell.callsBefore + 2, "the replacement task was confirmed")) return;
          second.startSearch();
          two.close();
          one.open();
        });
        break;
      }
      if (shell.restoreCase !== "settingsIdle") {
        two.close();
        one.open();
        shell.restoreCase = {unchanged: "append", append: "replace", settings: "settingsIdle"}[shell.restoreCase];
        shell.step = 58;
        break;
      }
      two.close();
      // A suspend across midnight: the clock moves on, the midnight timer
      // hasn't fired. The poll's next tick finds the new day.
      var barCount = one.barContent.countLabel;
      if (!check(store.today === shell.today && barCount.visible && Number(barCount.text) === 6, "6 left on the 18th (" + barCount.text + ")")) return;
      shell.clock.at = new Date(2026, 10, 19, 0, 30, 0);
      if (!check(store.today === shell.today, "no timer has fired")) return;
      store.poll.triggered();
      if (!check(store.today === "2026-11-19" && Number(barCount.text) === 8, "the poll tick: the 19th, 8 left (" + store.today + ", " + barCount.text + ")")) return;
      break;
    case 62:
      // Another midnight; a sync reply arrives (no poll tick).
      shell.clock.at = new Date(2026, 10, 21, 0, 30, 0);
      shell.callsBefore = shell.calls("sync").length;
      store.sync();
      break;
    case 63:
      var later = one.barContent.countLabel;
      if (!check(store.today === "2026-11-21" && Number(later.text) === 9, "the sync reply: the 21st, 9 left (" + store.today + ", " + later.text + ")")) return;
      shell.clock.at = new Date(2026, 10, 18, 12, 0, 0);
      store.updateToday();
      one.close();
      break;
    case 64:
      // Enter and Shift+Enter with "Keep the field open".
      shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
      one.prefs.save("afterAdd", "keep");
      wait.waitFor(function() { return one.prefs.value("afterAdd") === "keep"; }, 5000, function(ok) {
        if (check(ok, "afterAdd saved")) one.open();
      });
      break;
    case 65:
      view.openAdd();
      break;
    case 66:
      shell.callsBefore = shell.calls("add").length;
      for (var k1 of "Keep one") ev.keyClickChar(k1, Qt.NoModifier, -1);
      if (!check(JSON.stringify(shell.footerHints(view)) === JSON.stringify(["↵ Add, keep typing", "⇧↵ Add, close panel", "Esc Cancel"]), "the keys follow the setting (" + JSON.stringify(shell.footerHints(view)) + ")")) return;
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(one.opened && view.fieldOpen && view.addBusy, "Enter (keep): sent, the panel stays")) return;
      // The next task typed before Todoist answers (the field takes keys
      // while the add is on its way; Enter waits for it).
      for (var k3 of "Next") ev.keyClickChar(k3, Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      if (!check(view.field.text === "Keep oneNext" && view.addBusy && store.pendingAddText === "Keep one", "typed on while busy, Enter sent nothing more (" + JSON.stringify([view.field.text, store.pendingAddText]) + ")")) return;
      break;
    case 67:
      if (!check(one.opened && view.fieldOpen && view.fieldFocused && view.field.text === "Next" && view.field.cursorPosition === 4, "the sent text left the field, the next task stays, the caret at its end (" + JSON.stringify([view.field.text, view.field.cursorPosition]) + ")")) return;
      // Typed on, then search before Todoist answers: the put-aside draft
      // loses the sent text and the spaces after it, and comes back so.
      view.field.selectAll();
      for (var k5 of "Third") ev.keyClickChar(k5, Qt.NoModifier, -1);
      // The reply held until the search's edits below are done.
      shell.hold("add");
      ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
      for (var k6 of "  Fourth") ev.keyClickChar(k6, Qt.NoModifier, -1);
      // A click away from the field (it stays open with its text), then /.
      view.leaveField();
      view.cursor.emitTextKey(view, "/");
      if (!check(view.searching && view.searchDraft === "Third  Fourth" && view.addBusy, "Search put the draft aside while the add is on its way (" + JSON.stringify(view.searchDraft) + ")")) return;
      // A query typed and cleared with Esc: the draft set aside is still
      // "typed after" the text on its way.
      view.field.focusInput();
      ev.keyClickChar("z", Qt.NoModifier, -1);
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(view.searching && view.field.text === "" && view.searchDraft === "Third  Fourth" && view.addBusy && store.sentKept, "Esc cleared the query, the draft still typed after the sent text (" + JSON.stringify([view.field.text, view.searchDraft, store.sentKept]) + ")")) return;
      shell.release("add");
      wait.waitFor(function() { return !view.addBusy && !store.busy; }, 15000, function(added) {
        if (!check(added && shell.calls("add").length === shell.callsBefore + 2 && view.searchDraft === "Fourth", "added: the put-aside draft without the sent text (" + JSON.stringify(view.searchDraft) + ")")) return;
        ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
        if (!check(!view.searching && view.field.text === "Fourth" && view.field.cursorPosition === 6 && view.fieldFocused, "Esc: the draft back in the field (" + JSON.stringify(view.field.text) + ")")) return;
        // A draft typed afresh that starts like the sent text isn't
        // "typed after it": it stays whole. The caret keeps its place
        // in text typed after the sent one.
        view.field.selectAll();
        for (var k7 of "Buy milk") ev.keyClickChar(k7, Qt.NoModifier, -1);
        // Held: each synthetic key runs the event loop, so a quick reply
        // could come while the next text is typed.
        shell.hold("add");
        ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
        view.field.selectAll();
        for (var k8 of "Buy milkshakes") ev.keyClickChar(k8, Qt.NoModifier, -1);
        if (!check(view.addBusy && store.pendingAddText === "Buy milk", "a draft typed afresh while the add is on its way")) return;
        shell.release("add");
        wait.waitFor(function() { return !view.addBusy && !store.busy; }, 15000, function(afresh) {
          if (!check(afresh && view.field.text === "Buy milkshakes", "a draft typed afresh stays whole (" + JSON.stringify(view.field.text) + ")")) return;
          view.field.selectAll();
          for (var k9 of "Fifth") ev.keyClickChar(k9, Qt.NoModifier, -1);
          ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
          for (var k10 of " Sixth") ev.keyClickChar(k10, Qt.NoModifier, -1);
          ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
          ev.keyClick(Qt.Key_Left, Qt.NoModifier, -1);
          wait.waitFor(function() { return !view.addBusy && !store.busy; }, 15000, function(kept) {
            if (!check(kept && view.field.text === "Sixth" && view.field.cursorPosition === 3, "the caret keeps its place in what stays (" + JSON.stringify([view.field.text, view.field.cursorPosition]) + ")")) return;
            // Typed afresh, then the popup closed before the reply: the
            // draft (the store's, not the field's) stays whole too.
            view.field.selectAll();
            for (var k11 of "Buy milk") ev.keyClickChar(k11, Qt.NoModifier, -1);
            ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
            view.field.selectAll();
            for (var k12 of "Buy milkshakes") ev.keyClickChar(k12, Qt.NoModifier, -1);
            one.close();
            if (!check(view.addBusy && store.addDraft === "Buy milkshakes", "closed with a draft typed afresh while the add is on its way (" + JSON.stringify(store.addDraft) + ")")) return;
            wait.waitFor(function() { return !view.addBusy && !store.busy; }, 15000, function(closedAfresh) {
              if (!check(closedAfresh && store.addDraft === "Buy milkshakes", "added after closing: the draft typed afresh stays whole (" + JSON.stringify(store.addDraft) + ")")) return;
              one.open();
              wait.waitFor(function() { return one.opened && view.active && view.fieldFocused; }, 10000, function(reopened) {
                if (!check(reopened && view.field.text === "Buy milkshakes", "reopened: the whole draft is back (" + JSON.stringify(view.field.text) + ")")) return;
                view.field.selectAll();
                for (var k2 of "Close two") ev.keyClickChar(k2, Qt.NoModifier, -1);
                ev.keyClick(Qt.Key_Return, Qt.ShiftModifier, -1);
                check(!one.opened && store.addDraft === "Close two", "Shift+Enter (keep): sent, the panel closes");
              });
            });
          });
        });
      });
      break;
    case 68:
      if (!check(store.addDraft === "" && store.addError === "", "added: no draft left (" + JSON.stringify(store.addDraft) + ")")) return;
      one.prefs.save("afterAdd", "close");
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t4", description: "Check the tests\nthen merge", truncated: false } }));
      wait.waitFor(function() { return one.prefs.value("afterAdd") === "close"; }, 5000, function(ok) {
        if (check(ok, "afterAdd back")) one.open();
      });
      break;
"""
