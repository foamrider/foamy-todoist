"""Browse the task list, open tasks in Todoist and read the bar and row labels."""

MEMBERS = r"""
  property string expectedUrl: ""
  // The repeating task whose Repeat chip's × the list flow sends.
  property var ruleTask: null
  // The date the list flow's Time dialog sends for t4 at 07:00.
  property string t4Timed: ""
  // The visible items under `item` whose text has Todoist's markup in it.
  function markupTexts(item) {
    var found = [];
    var walk = function(at) {
      if (!at.visible) return;
      if (typeof at.text === "string" && at.textFormat !== undefined && (at.text.indexOf("<b>") >= 0 || at.text.indexOf("<i>") >= 0)) found.push(at);
      for (var child of at.children) walk(child);
    };
    walk(item);
    return found;
  }
  // Two colours that show the same (computed tints differ below 8 bits,
  // which Qt.colorEqual tells apart).
  function sameColor(a, b) { return String(a) === String(b); }
  // The contrast of a check mark on its ring's fill (the ring's colour
  // over the popup's background).
  function checkContrast(ringMark, mark) {
    var P = Kit.FoamyPalette;
    return P.contrastRatio(mark.color, Qt.tint(P.background, ringMark.color));
  }
  // A ring's look: "" when its border is `width` px and its fill `fill`
  // (alpha); else what it is.
  function ringIs(ringMark, width, fill) {
    return Math.abs(ringMark.border.width - width) < 0.01 && Math.abs(ringMark.color.a - fill) < 0.01 ? "" : "border " + ringMark.border.width + ", fill " + ringMark.color.a.toFixed(2);
  }
  // A list row's ring tells the priority apart by more than its hue: p1 2 px
  // filled .40, p2 and p3 1.5 px .12, p4 1 px empty. Completed, the ring is
  // filled with its colour and each check reads on it (4.5:1). "" or what
  // is off.
  function ringLooks() {
    var looks = [[4, "error", 2, 0.4], [3, "warning", 1.5, 0.12], [2, "accent", 1.5, 0.12], [1, "muted", 1, 0]];
    var off = [];
    for (var look of looks) {
      probeRow.entry = shell.probeEntry({ priority: look[0], priorityRole: look[1] });
      var ring = shell.find(probeRow, "ringMark");
      var at = shell.ringIs(ring, look[2], look[3]);
      if (at !== "") off.push("p" + (5 - look[0]) + ": " + at);
      probeRow.entry = shell.probeEntry({ priority: look[0], priorityRole: look[1], struck: true });
      var mark = shell.find(probeRow, "ringCheck");
      var done = shell.find(probeRow, "ringMark");
      var ratio = shell.checkContrast(done, mark);
      if (!mark.visible || ratio < 4.5) off.push("p" + (5 - look[0]) + " completed: the check " + (mark.visible ? ratio.toFixed(2) + ":1" : "hidden"));
      if (done.color.a < 0.995 || !shell.sameColor(Qt.rgba(done.color.r, done.color.g, done.color.b, 1), done.border.color)) off.push("p" + (5 - look[0]) + " completed: the fill " + done.color + ", the ring " + done.border.color);
    }
    probeRow.entry = shell.probeEntry({});
    return off.join("; ");
  }
  // A heading too long for its row ends with "…" beside its count, its
  // whole text on hover; a short one shows whole, no tooltip. Today's
  // Overdue heading's Move to today names its key on hover. Then done().
  function headingLooks(view, done) {
    var long = "A section with a name much too long to fit beside its count in this row";
    probeRow.entry = { kind: "header", key: "header:long", title: long, count: 12, projectRole: "accent" };
    var title = shell.find(probeRow, "headerTitle");
    var count = shell.find(probeRow, "headerCountInline");
    var tip = shell.tipOf(title, "headerTitleTip");
    // The Row lays its parts out by the next frame.
    shell.afterFrame(probeRow, function() {
    var countEnd = count.mapToItem(probeRow, 0, 0).x + count.width;
    if (!check(title.truncated && title.text === long && count.visible && count.text === "12" && count.mapToItem(probeRow, 0, 0).x >= title.mapToItem(probeRow, 0, 0).x + title.width && countEnd <= probeRow.width - probeRow.contentInset + 0.5, "a long heading elides before its count (" + JSON.stringify([title.truncated, title.width, count.x, countEnd, probeRow.width]) + ")")) return;
    // The count reads (4.5:1 on the list).
    var ratio = Kit.FoamyPalette.contrastRatio(count.color, Kit.FoamyPalette.background);
    if (!check(ratio >= 4.5, "a heading's count reads: " + ratio.toFixed(2) + ":1")) return;
    ev.mouseMove(title, title.width / 2, title.height / 2, -1, Qt.NoButton, Qt.NoModifier);
    wait.waitFor(function() { return tip.visible; }, 5000, function(shown) {
      if (!check(shown && tip.text === long, "hover on the cut heading shows it whole (" + tip.text + ")")) return;
      ev.mouseMove(frameProbe, 1, 1, -1, Qt.NoButton, Qt.NoModifier);
      probeRow.entry = { kind: "header", key: "header:short", title: "Review", count: 2, projectRole: "accent" };
      ev.mouseMove(title, title.width / 2, title.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      if (!check(!title.truncated && title.width === title.implicitWidth && !tip.visible, "a short heading shows whole, no tooltip (" + JSON.stringify([title.truncated, title.width, title.implicitWidth, tip.visible]) + ")")) return;
      ev.mouseMove(frameProbe, 1, 1, -1, Qt.NoButton, Qt.NoModifier);
      // A heading that just fits beside its mark and its count (as laid
      // out) shows whole.
      var line = title.parent;
      var headerMark = shell.find(probeRow, "headerMark");
      var fits = "Planning the next quarter with the whole team and everyone else involved in it";
      var n = fits.length;
      var room = function() { return line.width - headerMark.width - count.width - 2 * line.spacing - 1; };
      for (; n > 1; n--) {
        probeRow.entry = { kind: "header", key: "header:fit", title: fits.slice(0, n), count: 12, projectRole: "accent" };
        if (title.implicitWidth <= room()) break;
      }
      shell.afterFrame(probeRow, function() {
      if (!check(headerMark.visible && title.implicitWidth > room() - 2 * headerMark.width && !title.truncated && title.width === title.implicitWidth, "a heading that fits shows whole (" + JSON.stringify([title.text, title.truncated, title.width, title.implicitWidth, room()]) + ")")) return;
      // A 200-character name: its tooltip wraps within the row, with
      // spaces and without.
      var tipFits = function(name, then) {
        probeRow.entry = { kind: "header", key: "header:" + name.length + name.charAt(1), title: name, count: 3, projectRole: "accent" };
        ev.mouseMove(title, title.width / 2, title.height / 2, -1, Qt.NoButton, Qt.NoModifier);
        wait.waitFor(function() { return tip.visible && tip.contentItem && tip.width > 0; }, 5000, function(shown) {
          var text = tip.contentItem;
          var off = !shown ? "no tooltip" : tip.text !== name ? "its text " + tip.text : tip.width > probeRow.width + 0.5 ? tip.width + " wide" : text.contentWidth > text.width - text.leftPadding - text.rightPadding + 0.5 ? "its text " + text.contentWidth + " wide in " + text.width : text.lineCount < 2 ? "one line" : "";
          ev.mouseMove(frameProbe, 1, 1, -1, Qt.NoButton, Qt.NoModifier);
          if (!check(off === "", "a " + name.length + "-character heading's tooltip fits the " + probeRow.width + " px row (" + off + ")")) return;
          then();
        });
      };
      var words = Array(41).join("Name ").slice(0, 200);
      tipFits(words, function() {
      tipFits(Array(201).join("x"), function() {
      probeRow.entry = shell.probeEntry({});
      var overdue = view.list.contentItem.children.find(function(r) { return r.hasOwnProperty("entry") && r.visible && r.entry && r.entry.kind === "header" && r.entry.moveAll === true; });
      if (!check(!!overdue, "Today shows the Overdue heading")) return;
      var move = shell.find(overdue, "moveAllToToday");
      var moveTip = shell.tipOf(move, "moveAllTip");
      if (!check(move.visible && !moveTip.visible, "Move to today shows, no tooltip yet")) return;
      // It names Shift+T only where the key would act: the cursor on a
      // task under Overdue.
      var overdueTask = view.rows.find(function(r) { return r.kind === "task" && view.overdueRow(r); });
      var todayTask = view.rows.find(function(r) { return r.kind === "task" && !view.overdueRow(r); });
      if (!check(!!overdueTask && !!todayTask, "Today has an overdue task and one for today")) return;
      view.cursor.index = -1;
      ev.mouseMove(move, move.width / 2, move.height / 2, -1, Qt.NoButton, Qt.NoModifier);
      wait.waitFor(function() { return moveTip.visible; }, 5000, function(hovered) {
        if (!check(hovered && moveTip.text === "Move to today", "no cursor: Move to today names no key (" + moveTip.text + ")")) return;
        view.cursor.index = view.stopOf(todayTask.id);
        if (!check(view.cursor.index >= 0 && moveTip.text === "Move to today", "the cursor on a task for today: no key (" + moveTip.text + ")")) return;
        view.cursor.index = view.stopOf(overdueTask.id);
        if (!check(view.cursor.index >= 0 && moveTip.text === "Move to today (T)", "the cursor on an overdue task: Move to today names its key (" + moveTip.text + ")")) return;
        view.cursor.index = -1;
        ev.mouseMove(view.band, 10, 10, -1, Qt.NoButton, Qt.NoModifier);
        done();
      });
      });
      });
      });
    });
    });
  }
  property bool headingsChecked: false
"""

GATES = r"""
    // Reopened, the list first builds the rows of its closed height; the
    // rest come when the popup's own window lays it out, which can be
    // after the frames advance() waits for (another window's).
    case 4: return [function() { return view && view.active && shell.builtRows(view).length >= 6; }, 10000, "the reopened popup built its today rows"];
    case 5: return [function() { return view.fieldFocused && view.band.fieldProgress === 1; }, 10000, "the field has the keys, grown"];
    case 6: return [function() { return view.fieldFocused; }, 10000, "a opened the field"];
    case 9: return [function() { return shell.calls("apply").length === 1 && !store.busy && Object.keys(store.sending).length === 0; }, 15000, "the completion was sent when the undo window ended"];
    case 10: return [function() { return shell.calls("apply").length >= 2 && !store.busy; }, 15000, "the move to tomorrow was sent"];
    case 11: return [function() { return shell.calls("apply").length >= 3 && !store.busy; }, 15000, "the Repeat chip's change was sent"];
    case 12: return [function() { return view.view === "upcoming" && view.list.count > 0 && shell.calls("apply").length >= 5 && !store.busy; }, 15000, "Upcoming shown, the chips' changes sent"];
    case 35: return [function() { return shell.opened().length === 1 && !store.launchRunning; }, 15000, "the footer opened Todoist"];
    case 36: return [function() { return shell.opened().length === 2 && !store.launchRunning; }, 15000, "Ctrl+O opened a task with the open command"];
    case 37: return [function() { return shell.opened().length === 3 && !store.launchRunning; }, 15000, "Open in Todoist with the command, the link appended"];
    case 38: return [function() { return store.launchError !== "" && !store.launchRunning; }, 15000, "a launch that failed"];
    case 39: return [function() { return store.launchError === "" && shell.opened().length === 5 && !store.launchRunning; }, 15000, "the next launch worked"];
    case 40: return [function() { return store.openCommand === "" && one.wide === false && view && view.active && !view.wide && shell.calls("apply").length === shell.callsBefore + 1 && !store.busy; }, 10000, "the standard popup again, the completion sent"];
    case 48: return [function() { return view.view === "today" && shell.builtRows(view).length >= 4; }, 10000, "Today again, on reused rows"];
    case 115: return [function() { return store.error === "" && store.loaded && !store.busy; }, 15000, "a good sync again"];
    case 116: return [function() { return one.prefs.value("barCount") === "today"; }, 10000, "the bar count back on"];
    case 117: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active && shell.builtRows(v).some(function(r) { return r.entry.id === "t3"; }); }, 10000, "the popup with marked-up task text"];
    case 118: return [function() { var v = one.popup.bodyItem; return v && v.editor.visible && v.editor.taskId === "t3" && store.description.state === "ready" && store.description.id === "t3"; }, 10000, "the marked-up task on its page"];
"""

STEPS = r"""
    case 4:
      // Reopened: no field, no cursor; the band has +, Search and ⋯ (Settings in it).
      if (!check(!view.fieldFocused && !view.fieldOpen && view.cursor.index === -1 && !view.blocked, "nothing has the cursor on open (" + view.cursor.index + ")")) return;
      if (!check(shell.highlighted(view).length === 0, "no row highlight on open")) return;
      var actions = view.band.shownTrailing.map(function(item) { return item.objectName; });
      if (!check(JSON.stringify(actions) === JSON.stringify(["addAction", "searchAction"]) && view.band.settingsInMenu && view.band.menuButton.visible, "the band: +, Search, ⋯ (" + JSON.stringify(actions) + ", Settings in the menu " + view.band.settingsInMenu + ")")) return;
      var plus = shell.find(view.band, "addAction");
      // The icon-only + is named for a screen reader by its tooltip.
      if (!check(plus.Accessible.name === "Add a task", "+ is named Add a task (" + plus.Accessible.name + ")")) return;
      // Small: the tab names the view; the line starts with the date.
      if (!check(view.band.meta === "Wed 18 Nov · 6 left · 2 overdue", "the band's meta (" + view.band.meta + ")")) return;
      // Rows: the ring and the time on the title's line; an overdue date
      // with its warning mark and as a date (not a weekday); the deadline on
      // the line; the hash in the muted tone; today's times by tone.
      var rowById = function(id) { return shell.builtRows(view).find(function(r) { return r.entry.id === id; }); };
      var lateRow = rowById("t1");
      var ringOf = function(r) { var m = shell.find(r, "ringMark"); return m.mapToItem(r, 0, m.height / 2).y; };
      var titleOf = function(r) { var t = shell.find(r, "taskText"); return t.mapToItem(r, 0, t.height / 2).y; };
      if (!check(shell.find(lateRow, "taskDetail").visible && Math.abs(ringOf(lateRow) - titleOf(lateRow)) <= 1, "a two-line row: the ring on the title's line (" + JSON.stringify([ringOf(lateRow), titleOf(lateRow)]) + ")")) return;
      if (!check(shell.find(lateRow, "taskLateMark").visible && shell.find(lateRow, "taskDate").text === "Mon 16 Nov" && shell.find(lateRow, "taskDeadlineText").text === "Saturday", "overdue: the mark and the date; the deadline's day (" + JSON.stringify([shell.find(lateRow, "taskDate").text, shell.find(lateRow, "taskDeadlineText").text]) + ")")) return;
      var timed = rowById("t4");
      var timeTone = timed.entry.dueMinutes <= view.nowMinutes ? "late" : view.nextTimedId === "t4" ? "next" : "later";
      var timeLabel = shell.find(timed, "taskTime");
      if (!check(timed.timeTone === timeTone && Math.abs(timeLabel.mapToItem(timed, 0, timeLabel.height / 2).y - titleOf(timed)) <= 1, "14:00: its tone (" + timed.timeTone + ") and on the title's line")) return;
      // One number, as in foamy-zendesk: left today, in the bar's urgent colour.
      var count = one.barContent.countLabel;
      if (!check(count.visible && count.text === "6" && Qt.colorEqual(count.color, bar.urgent) && count.font.family === button.fontFamily, "the bar: 6 in the urgent colour (" + count.text + ", " + count.color + ", " + count.font.family + ")")) return;
      var texts = one.barContent.children.filter(function(item) { return item.visible && item.hasOwnProperty("text"); });
      if (!check(texts.length === 1, "no separate overdue number in the bar (" + texts.length + ")")) return;
      if (!check(button.tooltipText === "Todoist: 6 left today, 2 overdue", "the tooltip (" + button.tooltipText + ")")) return;
      // Nothing left today: the bar shows the mark alone, no "0".
      var full = store.snapshot;
      store.snapshot = Object.assign({}, full, { tasks: [] });
      if (!check(store.counts.today === 0 && one.barContent.countLabel.visible === false, "no count in the bar when nothing is left")) return;
      var emptyTabs = shell.find(view, "viewSwitch").model;
      if (!check(emptyTabs[0].count === -1 && emptyTabs[1].count === -1, "no 0 in the tabs either (" + emptyTabs[0].count + ", " + emptyTabs[1].count + ")")) return;
      store.snapshot = full;
      if (!check(one.barContent.countLabel.visible && one.barContent.countLabel.text === "6", "the count is back")) return;
      // A vertical bar has no room for the number: the mark alone.
      bar.position = "left";
      if (!check(!one.barContent.countLabel.visible, "no number on a vertical bar")) return;
      bar.position = "top";
      if (!check(one.barContent.countLabel.visible, "the number again on a horizontal bar")) return;
      var tabs = shell.find(view, "viewSwitch");
      if (!check(tabs.model[0].count === 4 && tabs.model[1].count === 6 && tabs.model[1].countUrgent === true, "the tabs' counts")) return;
      // ↓ from nothing: the first row; ↑: the tabs; ←, Enter: Inbox.
      view.moveRequested(0, 1);
      if (!check(view.cursor.index === view.firstRowStop && shell.highlighted(view).length === 1, "↓ lands on the first row (" + view.cursor.index + ")")) return;
      view.moveRequested(0, -1);
      if (!check(view.cursor.index === view.switchStop && tabs.hasCursor, "↑ from the first row reaches the tabs (" + view.cursor.index + ")")) return;
      view.moveRequested(-1, 0);
      view.returnRequested();
      view.activateRequested(Qt.NoModifier);
      if (!check(view.view === "inbox", "← and Enter on the tabs show Inbox (" + view.view + ")")) return;
      view.moveRequested(1, 0);
      view.activateRequested(Qt.NoModifier);
      if (!check(view.view === "today", "→ and Space show Today again (" + view.view + ")")) return;
      // ↑ from the tabs: ⋯, Search, +; Enter on +: the band field opens.
      view.moveRequested(0, -1);
      if (!check(view.cursor.index === view.menuStop && view.band.menuButton.hasCursor, "↑ from the tabs: ⋯ (" + view.cursor.index + ")")) return;
      if (!check(view.band.menuButton.border.width === 1, "the keys on ⋯ draw its border (" + view.band.menuButton.border.width + ")")) return;
      view.moveRequested(0, -1);
      view.moveRequested(0, -1);
      if (!check(view.cursor.index === view.addStop && plus.hasCursor, "then Search, then + (" + view.cursor.index + ")")) return;
      view.returnRequested();
      view.activateRequested(Qt.NoModifier);
      break;
    case 5:
      if (!check(view.fieldOpen && view.band.fieldOpen && view.blocked && !view.band.buttonsActive, "Enter opened the band field, with the keys; the buttons are inert")) return;
      if (!check(view.field.placeholderText === "Add a task for today…", "the placeholder says where it goes (" + view.field.placeholderText + ")")) return;
      if (!check(view.field.font.pixelSize === Kit.FoamyStyle.font.title, "the field's text is the band title's size (" + view.field.font.pixelSize + ")")) return;
      // Empty, Enter does nothing: the footer shows Quick Add's forms, each
      // token in the colour the field gives it; no keys.
      var legend = shell.find(view, "addLegend");
      var legendTexts = [0, 1, 2, 3].map(function(i) { return shell.find(legend, "addLegend" + i).label; });
      var legendColours = [0, 1, 2].map(function(i) { return shell.find(shell.find(legend, "addLegend" + i), "legendToken").color; });
      if (!check(legend.visible && !shell.find(view, "keyHints").visible && JSON.stringify(legendTexts) === JSON.stringify(["# project", "@ label", "p1 priority", "tomorrow 9am"]), "the empty field: the legend (" + JSON.stringify(legendTexts) + ")")) return;
      // As drawn (8 bits a channel): a tint's float parts aren't kept exactly.
      if (!check(String(legendColours[0]) === String(view.tokenColors.project) && String(legendColours[1]) === String(view.tokenColors.label) && String(legendColours[2]) === String(view.tokenColors.priority), "the legend's tokens in the field's colours (" + legendColours + " vs " + [view.tokenColors.project, view.tokenColors.label, view.tokenColors.priority] + ")")) return;
      // Typing: the keys, labels with a capital; caps 20 px, Enter and
      // Shift as icon strokes in the text colour.
      ev.keyClickChar("B", Qt.NoModifier, -1);
      if (!check(!legend.visible && JSON.stringify(shell.footerHints(view)) === JSON.stringify(["↵ Add, close input", "⇧↵ Add, keep typing", "Esc Cancel"]) && !shell.find(view, "openTodoist").visible && !view.footer.refreshButton.visible, "the footer's keys while adding (" + JSON.stringify(shell.footerHints(view)) + ")")) return;
      var shiftCap = shell.find(shell.find(view, "keyHint1"), "keyIcon").parent.parent.parent;
      var capIcons = shiftCap.children[0].children.filter(function(part) { return part.drawn; }).map(function(part) { return part.children[0]; });
      if (!check(shiftCap.height === Kit.FoamyStyle.actionSize - Kit.FoamyStyle.gap && capIcons.length === 2 && capIcons[0].name === "arrow-big-up" && capIcons[1].name === "corner-down-left" && capIcons.every(function(icon) { return icon.visible && Qt.colorEqual(icon.color, Kit.FoamyPalette.text); }), "⇧↵ as two icons in the text colour on a 20 px cap (" + JSON.stringify([shiftCap.height, capIcons.map(function(icon) { return icon.name; })]) + ")")) return;
      // Spaces alone still add nothing: the legend.
      ev.keyClick(Qt.Key_Backspace, Qt.NoModifier, -1);
      ev.keyClickChar(" ", Qt.NoModifier, -1);
      if (!check(legend.visible && !shell.find(view, "keyHints").visible, "a field of spaces: the legend")) return;
      ev.keyClick(Qt.Key_Backspace, Qt.NoModifier, -1);
      // Quick Add tokens in colour (dates not).
      for (var ch of "Buy #Home p1 tomorrow") ev.keyClickChar(ch, Qt.NoModifier, -1);
      var runs = view.field.runs;
      if (!check(view.field.runsShown && runs.length === 5 && runs[4].text === " tomorrow" && runs[4].color === undefined && runs[1].text === "#Home" && Qt.colorEqual(runs[1].color, view.tokenColors.project) && runs[3].text === "p1" && Qt.colorEqual(runs[3].color, view.tokenColors.priority) && runs[2].color === undefined, "the tokens are coloured (" + JSON.stringify(runs.map(function(r) { return r.text; })) + ")")) return;
      if (!check(shell.find(view, "suggestions").visible === false, "no list after a finished word")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(view.field.text === "" && view.fieldOpen && view.fieldFocused, "Esc with text clears it, the field stays")) return;
      ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
      if (!check(!view.fieldOpen && view.cursor.index === view.addStop && shell.find(view.band, "addAction").hasCursor && !view.blocked && one.opened && view.band.buttonsActive, "Esc when empty closes the field, the cursor on +")) return;
      // a: the field again, from anywhere.
      view.cursor.index = view.firstRowStop + 1;
      view.cursor.emitTextKey(view, "a");
      break;
    case 6:
      if (!check(view.fieldOpen && view.fieldFocused, "a opened the field")) return;
      // ↓ from an empty field: it closes (blur), the first row has the cursor.
      ev.keyClick(Qt.Key_Down, Qt.NoModifier, -1);
      if (!check(!view.fieldFocused && !view.fieldOpen && view.cursor.index === view.firstRowStop, "↓ closed the empty field and moved to the first row (" + view.cursor.index + ")")) return;
      var lit = shell.highlighted(view);
      if (!check(lit.length === 1 && lit[0].entry.id === "t1", "the first row has the cursor")) return;
      if (!check(!view.blocked, "the catcher has the keys again")) return;
      // Space: complete, the row stays struck with Undo.
      view.activateRequested(Qt.NoModifier);
      break;
    case 7:
      if (!check(store.struck.t1 === true && shell.highlighted(view)[0].struck && shell.find(shell.highlighted(view)[0], "undo").visible, "t1 is struck, with Undo")) return;
      // Space again: undone, nothing was sent.
      view.activateRequested(Qt.NoModifier);
      break;
    case 8:
      if (!check(!store.struck.t1 && shell.calls("apply").length === 0, "undo cancelled the completion; nothing sent")) return;
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(["t1"]), { results: { t1: "ok" } })));
      view.activateRequested(Qt.NoModifier);
      break;
    case 9:
      // One apply call with the close, after the undo window.
      var sent = shell.calls("apply")[0];
      var input = JSON.parse(sent.slice("apply ".length));
      if (!check(JSON.stringify(input) === JSON.stringify({ commands: [{ op: "close", id: "t1" }], expected_account: "1" }), "the apply call closes t1 (" + sent + ")")) return;
      if (!check(!view.rows.some(function(row) { return row.id === "t1"; }) && store.counts.today === 5, "t1 left the list and the count")) return;
      if (!check(view.cursor.index === view.firstRowStop && shell.highlighted(view)[0].entry.id === "t2", "the cursor moved to the next row")) return;
      // A recurring task: d opens the picker with its rule in words, its
      // picks and days there to move this occurrence; t moves it to
      // tomorrow, keeping its rule (checked when sent). Another one moves
      // to tomorrow too: it stays in place, shows Tomorrow and Undo, and
      // both go when the undo window ends.
      view.cursor.index = view.firstRowStop + 1;
      if (!check(shell.highlighted(view)[0].entry.recurring, "the second row is recurring")) return;
      var repeatTask = store.model.byId[shell.highlighted(view)[0].entry.id];
      view.cursor.emitTextKey(view, "d");
      var repeatPicker = view.dateMenuItem;
      if (!check(repeatPicker.opened && repeatPicker.field.text === repeatTask.dueString && repeatTask.dueString !== "" && repeatPicker.menu.entries.every(function(e) { return e.enabled !== false; }) && repeatPicker.grid.enabled, "d on a repeating task: its rule in the field, its picks and days there (" + JSON.stringify([repeatPicker.field.text, repeatTask.dueString]) + ")")) return;
      // Its next dates have a dashed ring: the weekdays after it ("every weekday").
      var ringed = ["2026-11-19", "2026-11-20", "2026-11-21", "2026-11-23"].map(function(key) { return Model.has(repeatPicker.ringedKeys, key); });
      if (!check(repeatTask.dueString === "every weekday at 9:30" && JSON.stringify(ringed) === JSON.stringify([true, true, false, true]), "the rule's next dates ringed, not the weekend (" + JSON.stringify([repeatTask.dueString, ringed]) + ")")) return;
      repeatPicker.close();
      view.cursor.emitTextKey(view, "t");
      if (!check(store.moves[repeatTask.id] === Model.addDays(shell.today, 1) && store.error === "", "t on a repeating task: this occurrence to tomorrow (" + JSON.stringify(store.moves) + ")")) return;
      shell.ruleTask = repeatTask;
      view.cursor.index = view.firstRowStop;
      view.cursor.emitTextKey(view, "t");
      var movedRow = shell.highlighted(view)[0];
      if (!check(movedRow.entry.id === "t2" && movedRow.moved && store.moves.t2 === Model.addDays(shell.today, 1) && shell.find(movedRow, "taskDate").text === "Tomorrow" && shell.find(movedRow, "undo").visible && shell.calls("apply").length === 1, "t: the row stays, says Tomorrow, with Undo; nothing sent yet")) return;
      break;
    case 10:
      var moves = shell.calls("apply");
      var due = JSON.parse(moves[1].slice("apply ".length));
      var occurrence = { op: "due", id: shell.ruleTask.id, date: Model.addDays(shell.today, 1) + shell.ruleTask.dueDate.slice(10), keep_rule: true };
      if (!check(moves.length === 2 && JSON.stringify(due) === JSON.stringify({ commands: [occurrence, { op: "due", id: "t2", date: Model.addDays(shell.today, 1) }], expected_account: "1" }), "t moved the recurring task's occurrence with its rule, and t2, to tomorrow (" + JSON.stringify(moves) + ")")) return;
      // The repeating task's picker: a dimmed Time chip and its rule in the
      // Repeat chip, whose × keeps the task without the rule on the day the
      // picker shows: a waiting move's (t), which it replaces.
      view.cursor.index = view.firstRowStop + 1;
      var ruleTask = store.model.byId[shell.highlighted(view)[0].entry.id];
      view.cursor.emitTextKey(view, "t");
      view.cursor.emitTextKey(view, "d");
      var rulePicker = view.dateMenuItem;
      var chipTexts = rulePicker.chips.map(function(chip) { return chip.key + ":" + chip.text + (chip.enabled === false ? " dimmed" : ""); });
      if (!check(JSON.stringify(chipTexts) === JSON.stringify(["time:" + ruleTask.due.time + " dimmed", "repeat:" + ruleTask.dueString]), "a repeating task's chips: Time dimmed, its rule (" + JSON.stringify(chipTexts) + ")")) return;
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(["t1"]), { results: { [ruleTask.id]: "ok" } })));
      shell.ruleTask = ruleTask;
      // The Time chip's save refuses a repeating task (a date would drop its rule).
      if (!check(store.saveTime(ruleTask.id, rulePicker.day, "10:00") === -1 && !store.savingTask(ruleTask.id) && Model.has(store.moves, ruleTask.id), "a time for a repeating task is refused, nothing queued")) return;
      var repeatChip = shell.findAll(rulePicker.menu.panel, "foamyDatePickerChip")[1];
      var stop = shell.find(repeatChip, "foamyDatePickerChipRemove");
      stop.clicked();
      if (!check(!rulePicker.opened && !Model.has(store.moves, ruleTask.id), "the Repeat chip's × closes the picker and takes the waiting move's place")) return;
      break;
    case 11:
      var stopped = JSON.parse(shell.calls("apply")[2].slice("apply ".length));
      if (!check(JSON.stringify(stopped) === JSON.stringify({ commands: [{ op: "due", id: shell.ruleTask.id, date: Model.addDays(shell.today, 1) + shell.ruleTask.dueDate.slice(10) }], expected_account: "1" }) && !Model.has(store.moveErrors, shell.ruleTask.id), "the × sent the waiting move's day at the task's time, without the rule (" + JSON.stringify(stopped) + ")")) return;
      // A one-off task's chips: its time, and Repeat. With a move waiting
      // (to tomorrow), the Time chip's dialog sends tomorrow at the typed
      // time; while that is on its way the chips wait; then the Repeat
      // menu's presets are English rules from the new day and time.
      var tomorrow = Model.addDays(shell.today, 1);
      store.move("t4", tomorrow);
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshotWith({ t4: { due: Fixtures.due(tomorrow + "T07:00:00", false, "tomorrow 07:00") } }, ["t1"]), { results: { t4: "ok" } })));
      shell.t4Timed = tomorrow + "T07:00:00";
      view.openDateMenu("t4", view.band, false);
      var oneOff = view.dateMenuItem;
      var oneOffChips = oneOff.chips.map(function(chip) { return chip.key + ":" + chip.text + (chip.removeTooltip ? " ×" : ""); });
      if (!check(oneOff.day === tomorrow && JSON.stringify(oneOffChips) === JSON.stringify(["time:14:00 ×", "repeat:Repeat"]), "a one-off task's chips: its time, Repeat; the picker on the waiting move's day (" + JSON.stringify([oneOff.day, oneOffChips]) + ")")) return;
      var timeChip = shell.findAll(oneOff.menu.panel, "foamyDatePickerChip")[0];
      timeChip.activate();
      var timeDialog = oneOff._timeDialog;
      var timeInput = shell.find(timeDialog.panel, "timeInput");
      if (!check(timeDialog.opened && oneOff.opened && timeInput.inputActiveFocus && timeInput.text === "14:00", "the Time chip opens its dialog over the picker, the time in it")) return;
      timeInput.text = "25";
      shell.find(timeDialog.panel, "timeUpdate").clicked();
      if (!check(timeDialog.opened && shell.find(timeDialog.panel, "timeError").text === "Enter a time as HH:MM.", "a time that isn't one: why, the dialog open")) return;
      // Tab closes the dialog (it would pass the keys on, behind it).
      ev.keyClick(Qt.Key_Tab, Qt.NoModifier, -1);
      if (!check(!timeDialog.opened && oneOff.opened, "Tab closes the time dialog, the picker stays")) return;
      timeChip.activate();
      timeInput.text = "7";
      shell.find(timeDialog.panel, "timeUpdate").clicked();
      if (!check(!timeDialog.opened && !oneOff.opened && !Model.has(store.moves, "t4"), "Update closes the dialog and the picker, the move in the change")) return;
      view.openDateMenu("t4", view.band, false);
      if (!check(oneOff.chips.every(function(chip) { return chip.enabled === false; }), "while the change is on its way, the chips wait")) return;
      oneOff.close();
      wait.waitFor(function() { return shell.calls("apply").length >= 4 && !store.savingTask("t4") && store.model.byId.t4.due.time === "07:00"; }, 15000, function(settled) {
        if (!check(settled, "the time change settled (" + JSON.stringify(store.model.byId.t4.due) + ")")) return;
        // A date fixed to a time zone: no presets (local words would make
        // it floating), Custom… only.
        var timed = store.snapshot;
        store.snapshot = shell.snapshotWith({ t4: { due: Fixtures.due(tomorrow + "T06:00:00Z") } }, ["t1"]);
        view.openDateMenu("t4", view.band, false);
        shell.findAll(oneOff.menu.panel, "foamyDatePickerChip")[1].activate();
        var repeatMenu = oneOff._repeatMenu;
        var fixedPresets = repeatMenu.entries.map(function(e) { return e.text; });
        if (!check(repeatMenu.opened && JSON.stringify(fixedPresets) === JSON.stringify(["Custom…"]), "a fixed-zone date: Custom… only (" + JSON.stringify(fixedPresets) + ")")) return;
        repeatMenu.close();
        oneOff.close();
        store.snapshot = timed;
        // Todoist refuses the preset: why, on the list's line and under the
        // task's date; the reply brings the fixture's t4 back for the steps after.
        shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(["t1"]), { results: { t4: { code: "HTTP", error: "Todoist answered HTTP %1.\u001f500" } } })));
        view.openDateMenu("t4", view.band, false);
        shell.findAll(oneOff.menu.panel, "foamyDatePickerChip")[1].activate();
        var presets = repeatMenu.entries.map(function(e) { return e.text; });
        if (!check(repeatMenu.opened && JSON.stringify(presets) === JSON.stringify(["Every day", "Every week on Thursday", "Every weekday (Mon–Fri)", "Every month on day 19", "Every year on 19 November", "Custom…"]), "the Repeat menu: Todoist's presets for the day, Custom…, no Remove (" + JSON.stringify(presets) + ")")) return;
        repeatMenu.activate(0);
        if (!check(!repeatMenu.opened && !oneOff.opened, "a preset closes the menu and the picker")) return;
        // Alt+2 from the list and from the field: Today.
        view.setView("inbox");
        view.cursor.emitTextKey(view, "2", Qt.AltModifier);
        if (!check(view.view === "today", "Alt+2 in the list shows Today (" + view.view + ")")) return;
        view.setView("upcoming");
      });
      break;
    case 12:
      var chipCalls = shell.calls("apply").slice(3, 5).map(function(call) { return JSON.parse(call.slice("apply ".length)).commands; });
      if (!check(JSON.stringify(chipCalls) === JSON.stringify([[{ op: "due", id: "t4", date: shell.t4Timed }], [{ op: "update", id: "t4", due_string: "every day at 07:00 starting 19 nov 2026", due_lang: "en" }]]), "the Time dialog sent the waiting move's day at 07:00; Every day an English rule from the new day and time (" + JSON.stringify(chipCalls) + ")")) return;
      if (!check(store.error === "Todoist answered HTTP 500." && store.moveErrors.t4 === store.error, "a refused chip change: why, on the line and for the task's date (" + JSON.stringify([store.error, store.moveErrors]) + ")")) return;
      // Upcoming, Wednesday 18 November: days to the end of the week, then
      // next week, later in November, December, January 2027.
      if (!check(view.band.meta === "3 tasks in the next 7 days", "the band's meta (" + view.band.meta + ")")) return;
      var heads = view.rows.filter(function(row) { return row.kind === "header"; });
      var built = function(key) { return view.list.contentItem.children.find(function(item) { return item.hasOwnProperty("entry") && item.visible && item.entry && item.entry.key === key; }); };
      var text = function(item, name) { var found = shell.find(item, name); return found && found.visible ? found.text : ""; };
      // The count stands beside its word, or after a date range at the end.
      var shown = function(head) { var item = built(head.key); return item ? [text(item, "headerTitle"), text(item, "headerSub"), text(item, "headerCount") + text(item, "headerCountInline"), shell.find(item, "headerDivider").visible] : null; };
      var countBeside = function(head) { var item = built(head.key); return !!item && !shell.find(item, "headerCount").visible && shell.find(item, "headerCountInline").visible && shell.find(item, "headerCountInline").mapToItem(item, 0, 0).x < item.width / 2; };
      var sunday = view.weekStart === 0;
      var expected = [
        ["Tomorrow", "Thursday 19 November", "", false],
        ["Saturday", "21 November", "", false],
        ["Next week", sunday ? "22–28 Nov" : "23–29 Nov", "1", true],
        ["Later in November", "", "1", true],
        ["December", "", "1", true],
        ["January 2027", "", "1", true],
      ];
      for (var k = 0; k < heads.length; k++) {
        view.list.positionViewAtIndex(view.rows.indexOf(heads[k]), ListView.Contain);
        view.list.forceLayout();
        if (!check(JSON.stringify(shown(heads[k])) === JSON.stringify(expected[k]), "heading " + k + " (" + JSON.stringify(shown(heads[k])) + ")")) return;
        if (expected[k][2] !== "" && !check(countBeside(heads[k]) === (expected[k][1] === ""), "heading " + k + ": the count beside its word unless a date range follows")) return;
      }
      // Trailing: weekday next week; weekday and date later; the time in mono.
      var trailOf = function(id) {
        view.list.positionViewAtIndex(view.rows.findIndex(function(row) { return row.id === id; }), ListView.Contain);
        view.list.forceLayout();
        var item = built("task:" + id);
        return [text(item, "taskTrailDay"), text(item, "taskTime")];
      };
      if (!check(JSON.stringify(trailOf("t13")) === JSON.stringify(["Fri", ""]) && JSON.stringify(trailOf("u2")) === JSON.stringify(["Mon 7", "10:30"]) && JSON.stringify(trailOf("t10")) === JSON.stringify(["", "10:00"]), "trailing day and time (" + JSON.stringify([trailOf("t13"), trailOf("u2"), trailOf("t10")]) + ")")) return;
      // The add date: the day group the cursor was last in, else tomorrow.
      var stopOf = function(id) { return view.stopOfRow[view.rows.findIndex(function(row) { return row.id === id; })]; };
      view.cursor.index = stopOf("t12");
      if (!check(view.addDay === "2026-11-21", "a Saturday task: add for Saturday (" + view.addDay + ")")) return;
      view.goTo(view.addStop);
      if (!check(view.addDay === "2026-11-21", "the add row keeps that day")) return;
      view.cursor.index = stopOf("t13");
      if (!check(view.addDay === "2026-11-19", "a next-week task: add for tomorrow (" + view.addDay + ")")) return;
      // The add field takes the cursor and keeps the day (it used to reset to tomorrow).
      view.cursor.index = stopOf("t12");
      view.openAdd();
      if (!check(view.adding && view.cursor.index === -1 && view.addDay === "2026-11-21" && view.field.placeholderText === "Add a task for Saturday 21 November…", "the add field keeps Saturday (" + view.field.placeholderText + ")")) return;
      view.closeField();
      view.clearSelection();
      if (!check(view.addDay === "2026-11-19", "the selection cleared: tomorrow (" + view.addDay + ")")) return;
      view.list.positionViewAtBeginning();
      view.openAdd();
      break;
    case 35:
      if (!check(JSON.stringify(shell.opened()[0]) === JSON.stringify(["xdg-open", shell.expectedUrl]), "the default opens the link with xdg-open (" + JSON.stringify(shell.opened()) + ")")) return;
      // A command: {url} replaced, used for Ctrl+O on a task.
      one.prefs.save("openCommand", "todoist-open --app {url} --flag");
      wait.waitFor(function() { return store.openCommand === "todoist-open --app {url} --flag"; }, 5000, function(ok) {
        if (!check(ok, "the open command was saved")) return;
        view.focusList();
        view.cursor.index = view.firstRowStop;
        shell.expectedUrl = Model.webUrl("task", view.cursorRow().id);
        ev.keyClick(Qt.Key_O, Qt.ControlModifier, -1);
      });
      break;
    case 36:
      if (!check(JSON.stringify(shell.opened()[1]) === JSON.stringify(["todoist-open", "--app", shell.expectedUrl, "--flag"]), "{url} replaced (" + JSON.stringify(shell.opened()) + ")")) return;
      // Without {url}: appended; Open in Todoist in the menu uses it too.
      one.prefs.save("openCommand", "todoist-open --new");
      wait.waitFor(function() { return store.openCommand === "todoist-open --new"; }, 5000, function(ok) {
        if (!check(ok, "the second command was saved")) return;
        shell.expectedUrl = Model.webUrl(view.view, view.projectId);
        var item = Array.prototype.find.call(view.band.menuItems, function(i) { return i.objectName === "openInTodoist"; });
        item.triggered();
      });
      break;
    case 37:
      if (!check(JSON.stringify(shell.opened()[2]) === JSON.stringify(["todoist-open", "--new", shell.expectedUrl]), "the link appended (" + JSON.stringify(shell.opened()) + ")")) return;
      // A launch that fails shows in the footer.
      shell.put("open-fail", "3");
      var footerButton = shell.find(view, "openTodoist");
      ev.mouseClick(footerButton, footerButton.width / 2, footerButton.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      break;
    case 38:
      if (!check(view.footer.status === "Can't open Todoist" && view.footer.statusError, "the footer says the launch failed (" + view.footer.status + ")")) return;
      shell.put("open-fail", "");
      var again = shell.find(view, "openTodoist");
      ev.mouseClick(again, again.width / 2, again.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      break;
    case 39:
      if (!check(!view.footer.statusError && view.footer.status.indexOf("Updated") === 0, "the next success clears it (" + view.footer.status + ")")) return;
      // One IPC target per shell (the leading bar's): it offers toggle, add
      // and refresh, the calls a keybinding or another tool makes.
      var targets = one.data.concat(two.data).filter(function(item) { return item.target === "foamy.todoist" && item.enabled; });
      var target = targets[0];
      if (!check(targets.length === 1 && typeof target.toggle === "function" && typeof target.add === "function" && typeof target.refresh === "function", "one IPC target with toggle, add and refresh (" + targets.length + " enabled)")) return;
      // Wide: ← on a row goes to the rail, → from the rail back to the rows.
      view.goTo(view.firstRowStop);
      view.moveRequested(-1, 0);
      if (!check(view.cursor.index === view.railStop, "← on a row goes to the rail (wide)")) return;
      view.moveRequested(1, 0);
      if (!check(view.cursor.index === view.firstRowStop, "→ from the rail goes to the rows (wide)")) return;
      one.prefs.save("openCommand", "");
      one.prefs.save("panelWidth", "standard");
      // A task completed, then the popup closed inside the undo window:
      // the completion goes at once, not when the window would have ended.
      view.goTo(view.firstRowStop);
      shell.ringTask = view.cursorRow().id;
      var closeResults = {};
      closeResults[shell.ringTask] = "ok";
      shell.put("reply-apply.json", JSON.stringify(Object.assign(shell.snapshot(), { results: closeResults })));
      shell.callsBefore = shell.calls("apply").length;
      view.activateRequested(Qt.NoModifier);
      if (!check(store.struck[shell.ringTask] === true && store.undoWindow.running, "Space struck " + shell.ringTask + ", its undo window runs")) return;
      one.close();
      if (!check(!store.undoWindow.running && store.sending[shell.ringTask] === true && Object.keys(store.struck).length === 0, "closing sent the completion at once (" + JSON.stringify([store.undoWindow.running, store.sending, store.struck]) + ")")) return;
      shell.afterClose(function() { one.open(); });
      break;
    case 40:
      var closeSent = JSON.parse(shell.calls("apply")[shell.callsBefore].slice("apply ".length));
      if (!check(JSON.stringify(closeSent) === JSON.stringify({ commands: [{ op: "close", id: shell.ringTask }], expected_account: "1" }), "the close sent on closing (" + JSON.stringify(closeSent) + ")")) return;
      // Small: ← and → on a row do nothing.
      view.goTo(view.firstRowStop);
      view.moveRequested(1, 0);
      view.moveRequested(-1, 0);
      if (!check(view.cursor.index === view.firstRowStop, "← → on a row stay (small)")) return;
      view.openAdd();
      break;
    case 47:
      var oneLine = shell.builtRows(view).find(function(r) { return r.entry.id === "t7"; });
      if (!check(oneLine && !oneLine.entry.detail, "t7 is a one-line row in the Inbox")) return;
      view.setView("today");
      break;
    case 48:
      // A row that had no detail line shows one when its next task has only a project.
      probeRow.entry = shell.probeEntry({ showProject: true, projectName: "Gjøremål", projectRole: "success", detail: true });
      if (!check(shell.find(probeRow, "taskDetail").visible && shell.find(probeRow, "taskProject").visible && shell.find(probeRow, "taskProject").text === "Gjøremål", "a row reused for a project-only task shows the project")) return;
      probeRow.entry = shell.probeEntry({ recurring: true, detail: true });
      if (!check(shell.find(probeRow, "taskDetail").visible && shell.find(probeRow, "taskRepeat").visible, "and the repeat icon alone")) return;
      if (!check(shell.ringLooks() === "", "the rings by priority: " + shell.ringLooks())) return;
      // Today shows the project of a task in another project, also on a reused row.
      for (var r of shell.builtRows(view)) {
        var project = shell.find(r, "taskProject");
        if (!check(r.entry.showProject && shell.find(r, "taskDetail").visible && project.visible && project.text === r.entry.projectName && project.text !== "", "Today: " + r.entry.id + " shows its project (" + project.text + ", detail " + shell.find(r, "taskDetail").visible + ")")) return;
      }
      shell.headingLooks(view, function() {
        // An add whose reply comes after the popup closed leaves no draft.
        shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
        shell.put("slow-add", "1.5");
        view.openAdd();
        shell.headingsChecked = true;
      });
      break;
    case 115:
      // Icon only: no number in the bar, the tooltip keeps the counts.
      one.prefs.save("barCount", "none");
      wait.waitFor(function() { return one.prefs.value("barCount") === "none"; }, 10000, function(ok) {
        if (!check(ok && !one.barContent.countLabel.visible && button.tooltipText.indexOf("left today") > 0, "Icon only hides the number, the tooltip keeps the counts (" + button.tooltipText + ")")) return;
        one.prefs.save("barCount", "today");
      });
      break;
    case 116:
      // Todoist text is shown as plain text: markup in a title, a project,
      // section or label name, or a description (anyone in a shared project
      // can write one) is never rendered.
      if (!check(one.barContent.countLabel.visible, "the number is back with the setting")) return;
      var marked = shell.snapshotWith({ t3: { content: "<b>Bold</b> <img src=\"file:///nonexistent.png\"> **stand-up**", labels: ["<i>tag</i>"] } });
      marked.projects = marked.projects.map(function(p) { return p.id === "work" ? Object.assign({}, p, { name: "<i>Work</i>" }) : p; });
      marked.sections = marked.sections.map(function(section) { return section.id === "s-ops" ? Object.assign({}, section, { name: "<b>Ops</b>" }) : section; });
      marked.labels = marked.labels.concat([{ id: "l-marked", name: "<i>tag</i>", color: "teal", item_order: 5 }]);
      store.snapshot = marked;
      shell.put("reply-task.json", JSON.stringify({ ok: true, task: { id: "t3", description: "<b>Agenda</b> first", truncated: false } }));
      one.open();
      break;
    case 117:
      var listMarkup = shell.markupTexts(view);
      var listRich = listMarkup.filter(function(item) { return item.textFormat !== Text.PlainText; });
      if (!check(listMarkup.length >= 5 && listRich.length === 0, "Todoist text is plain text in the list (" + listMarkup.length + " found; " + JSON.stringify(listRich.map(function(item) { return [item.objectName, item.textFormat, item.text]; })) + ")")) return;
      view.openTask("t3", false);
      break;
    case 118:
      // The task's page shows the same text again: the rendered title and
      // the fields, the project and section (once: the band's place), the
      // label and the description.
      var pageMarkup = shell.markupTexts(view.editor);
      var pageRich = pageMarkup.filter(function(item) { return item.textFormat !== Text.PlainText; });
      if (!check(pageMarkup.length >= 5 && pageRich.length === 0, "Todoist text is plain text on the task's page (" + pageMarkup.length + " found; " + JSON.stringify(pageMarkup.map(function(item) { return [item.objectName, item.textFormat, item.text]; })) + ")")) return;
      view.closeTask();
      store.snapshot = shell.snapshot();
      one.prefs.save("panelWidth", "wide");
      one.open();
      break;
"""
