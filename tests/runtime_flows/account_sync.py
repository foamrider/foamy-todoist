"""Sign-in, account changes, request limits, polling and sync recovery."""

MEMBERS = r"""
  property int queuedAdds: 0
  readonly property string capText: "Too many changes are waiting. Try again in a moment."
  // The settings page's sections as drawn, top to bottom: their titles.
  function settingsSections(page) {
    var names = ["accountSection", "panelSection", "openCommandSection", "barSection", "refreshSection", "signedInSection"];
    return names.map(function(name) { return shell.find(page, name); }).filter(function(section) { return section && section.visible; }).sort(function(a, b) {
      return a.mapToItem(page, 0, 0).y - b.mapToItem(page, 0, 0).y;
    }).map(function(section) { return section.title; });
  }
"""

GATES = r"""
    case 0: return [function() { return store.account === "signed_out" && !store.busy; }, 15000, "the first status"];
    case 1: return [function() { return one.popup.bodyItem !== null; }, 10000, "the popup opened"];
    case 2: return [function() { return store.signedIn && store.syncing && shell.held("sync"); }, 15000, "signed in, the first sync held"];
    case 3: return [function() { return store.loaded && !store.busy; }, 15000, "the first sync"];
    case 18: return [function() { return store.error !== "" && !store.busy; }, 15000, "the failed sync"];
    case 23: return [function() { return view && !view.addBusy && store.retryUntil > Date.now(); }, 15000, "the rate-limited add"];
    case 24: return [function() { return !store.busy && !view.addBusy && Object.keys(store.sending).length === 0; }, 5000, "the jobs refused while rate limited settled"];
    case 25: return [function() { return store.account === "signed_out" && !store.busy && !view.addBusy; }, 20000, "signed out with a full queue"];
    case 26: return [function() { return !store.tokenBusy && store.tokenError !== ""; }, 15000, "the refused token"];
    case 27: return [function() { return store.signedIn && store.loaded && !store.busy; }, 15000, "signed in again"];
    case 28: return [function() { return shell.calls("add").length >= 1 && !view.addBusy && !store.busy; }, 15000, "an add after signing in again"];
    case 29: return [function() { return one === null && two === null && !store.polling && shell.held("sync"); }, 15000, "the bars gone, the sync held"];
    case 30: return [function() { return one !== null && two !== null && Kit.FoamyShared.memberCount("todoist") === 2; }, 10000, "the bar is back"];
    case 101: return [function() { return one.prefs.value("openOn") === "today" && !store.busy && store.signedIn && store.loaded; }, 15000, "Open on: Today again, signed in and idle, before a held sync"];
    case 102: return [function() { return store.current !== null && store.current.command === "sync" && shell.held("sync"); }, 15000, "the sync is held"];
    case 103: return [function() { return store.current !== null && store.current.command === "token-clear" && shell.held("token-clear"); }, 15000, "the old sync's reply came, the sign-out is held"];
    case 104: return [function() { return store.account === "signed_out" && !store.busy; }, 15000, "signed out"];
    case 105: return [function() { return store.signedIn && store.loaded && !store.busy; }, 15000, "signed in again after the sign-out"];
    case 106: return [function() { return shell.signedOutAddChecked && store.account === "signed_out" && !store.busy && !one.popup.visible; }, 20000, "a SIGNED_OUT reply signed out"];
    case 107: return [function() { var v = one.popup.bodyItem; return one.opened && v && v.active; }, 10000, "the popup while signed out elsewhere"];
    case 108: return [function() { return store.account === "error" && !store.busy && shell.calls("status").length === shell.callsBefore + 2; }, 15000, "Retry checked the account again, which refused the stored value"];
    case 109: return [function() { return store.account === "signed_out" && !store.busy && !store.tokenBusy; }, 15000, "signed out from the account error"];
    case 110: return [function() { return store.signedIn && store.current !== null && store.current.command === "sync" && shell.held("sync"); }, 15000, "a token stored with a warning, its sync held"];
    case 111: return [function() { return store.signedIn && store.loaded && !store.busy; }, 15000, "signed in again after the SIGNED_OUT reply"];
    case 112: return [function() { return !store.tokenBusy && store.tokenError !== "" && store.signedIn && store.loaded && !store.busy; }, 15000, "a sign-out the keyring refused"];
    case 113: return [function() { return store.error === "Todoist didn't answer in time." && !store.busy; }, 15000, "a sync that timed out"];
    case 114: return [function() { return store.error === "The Todoist helper failed." && !store.busy; }, 15000, "a sync with a reply that isn't JSON"];
"""

STEPS = r"""
    case 0:
      // Signed out: the bar is the icon alone.
      if (!check(Kit.FoamyShared.memberCount("todoist") === 2, "two monitor instances share the store")) return;
      if (!check(!one.barContent.countLabel.visible && button.tooltipText === "Todoist: not signed in", "no count while signed out (" + button.tooltipText + ")")) return;
      if (!check(!store.polling, "nothing polls while signed out")) return;
      // Todoist sends a fixed-zone due date in UTC with six fraction
      // digits: the panel's own JavaScript engine (not node's) must read it,
      // in local time.
      var utc = Model.dueOf({ date: "2026-11-18T23:30:00.000000Z" });
      var utcAt = new Date(Date.UTC(2026, 10, 18, 23, 30));
      // In a zone at UTC+0 a date read as local time looks right too.
      if (!check(utcAt.getTimezoneOffset() !== 0, "the run's time zone is not UTC (TZ " + Quickshell.env("TZ") + ")")) return;
      if (!check(utc !== null && utc.day === Model.dayKey(utcAt) && utc.minutes === utcAt.getHours() * 60 + utcAt.getMinutes(), "Qt's engine reads Todoist's UTC due dates (" + JSON.stringify(utc) + ")")) return;
      one.open();
      break;
    case 1:
      if (!check(shell.find(view, "stateText").text === "Add your Todoist API token in Settings", "signed out: the line (" + shell.find(view, "stateText").text + ")")) return;
      var open = shell.find(view, "stateButton");
      if (!check(open.visible && open.text === "Open settings", "signed out: Open settings")) return;
      // The keys on the (primary) button: its keys' border, which a primary
      // has none of otherwise.
      view.goTo(view.firstRowStop);
      if (!check(open.hasCursor && open.border.color.a > 0.99, "signed out: the keys on Open settings draw its border (" + open.border.color + ")")) return;
      if (!check(!view.field.visible && !view.footer.visible, "no field or footer while signed out")) return;
      if (!check(!view.band.menuButton.visible, "signed out: no ⋯ menu (nothing to open in Todoist)")) return;
      // The gear in its place is the same stop: Enter opens Settings.
      view.goTo(view.menuStop);
      if (!check(view.band.settingsButton.hasCursor && view.band.settingsButton.border.width === 1, "signed out: the keys on the gear draw its border (" + view.band.settingsButton.border.width + ")")) return;
      view.activate(false);
      if (!check(view.editingSettings, "signed out: Enter on the gear opens Settings")) return;
      view.settingsClosed();
      if (!check(!view.editingSettings, "Back from Settings")) return;
      one.close();
      shell.put("reply-status.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user }));
      shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
      shell.hold("sync");
      store.check();
      break;
    case 2:
      // The first sync answers once the popup has opened (the view asks
      // for a refresh as it turns active), so the open comes during it.
      one.open();
      wait.waitFor(function() { var v = one.popup.bodyItem; return v && v.active; }, 10000, function(opened) {
        if (!check(opened && store.syncing && shell.held("sync"), "the popup opened during the first sync")) return;
        shell.release("sync");
      });
      break;
    case 3:
      // The first sync was still running when the popup opened.
      if (!check(shell.calls("sync").length === 1, "one sync after signing in (" + JSON.stringify(shell.calls()) + ")")) return;
      one.close();
      shell.afterClose(function() { one.open(); });
      break;
    case 18:
      var line = shell.find(view, "errorLine");
      if (!check(line.visible && line.text === "Can't reach Todoist. Check your connection.", "the error line says what failed (" + line.text + ")")) return;
      if (!check(store.loaded && view.rows.length > 0 && view.footer.status.indexOf("Updated") === 0, "the cached tasks stay, with the old Updated time (" + view.footer.status + ")")) return;
      if (!check(store.failures === 1, "one failure counted")) return;
      if (!shell.footerCentred(view, "small")) return;
      one.prefs.save("panelWidth", "wide");
      break;
    case 23:
      if (!check(view.addError === "Todoist is limiting requests. Try again in 60 seconds.", "the add says so (" + view.addError + ")")) return;
      // Until then no sync, add or change starts a helper.
      shell.callsBefore = shell.calls().length;
      store.sync();
      view.submit(true);
      store.complete("t4");
      store.flushCompletions();
      break;
    case 24:
      if (!check(shell.calls().length === shell.callsBefore, "nothing ran while rate limited (" + JSON.stringify(shell.calls().slice(shell.callsBefore)) + ")")) return;
      if (!check(view.addError.indexOf("Todoist is limiting requests.") === 0 && view.field.text === "Rate me", "the second add failed at once, text kept (" + view.addError + ")")) return;
      var back = view.rows.find(function(r) { return r.id === "t4"; });
      if (!check(back && !back.struck && store.error.indexOf("Todoist is limiting requests.") === 0, "the completion came back, with the error line (" + store.error + ")")) return;
      // A move to tomorrow refused while rate limited says why too.
      store.error = "";
      store.moveToTomorrow("t6");
      store.flushCompletions();
      store.next();
      if (!check(store.queue.length === 0 && store.error.indexOf("Todoist is limiting requests.") === 0, "a refused move to tomorrow says why (" + store.error + ")")) return;
      store.error = "";
      store.retryUntil = 0;
      // A full queue, a repeated t, then sign-out: every add settles. The
      // sync is one of the queued jobs: sign-out drops it before it starts.
      shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
      shell.put("reply-token-clear.json", JSON.stringify({ ok: true, state: "signed_out", user: null }));
      shell.settled = [];
      shell.callsBefore = shell.calls("add").length;
      store.sync();
      store.moveToTomorrow("t6");
      store.moveToTomorrow("t6");
      store.flushCompletions();
      view.field.text = "Queued";
      view.submit(true);
      for (var i = 0; i < 25; i++) store.add("Task " + i, "", "");
      var dues = store.queue.filter(function(job) { return job.command === "apply" && job.input.indexOf('"id":"t6"') >= 0; });
      if (!check(dues.length === 1, "a repeated t queued one change (" + dues.length + ")")) return;
      if (!check(store.queue.length === 20, "the queue holds 20 jobs (" + store.queue.length + ")")) return;
      shell.queuedAdds = store.queue.filter(function(job) { return job.command === "add"; }).length;
      store.signOut();
      break;
    case 25:
      var capped = shell.settled.filter(function(s) { return !s.ok && s.message === shell.capText; });
      var dropped = shell.settled.filter(function(s) { return !s.ok && s.message === ""; });
      if (!check(capped.length === 26 - shell.queuedAdds && dropped.length === shell.queuedAdds && shell.settled.length === 26, "every add settled: " + (26 - shell.queuedAdds) + " over the cap, " + shell.queuedAdds + " dropped at sign-out (" + capped.length + ", " + dropped.length + ", " + shell.settled.length + ")")) return;
      if (!check(shell.calls("add").length === shell.callsBefore && !view.fieldOpen && view.field.text === "" && store.addDraft === "", "none ran; signing out cleared the queued draft")) return;
      // The token form keeps a refused token for fixing; nothing keeps it in memory.
      view.settingsRequested();
      var page = view.settingsPage;
      // Signed out, in the order of the steps: where the token is, then the
      // field (it says what goes in it) with Save token beside it.
      var openTodoist = shell.find(page, "openTodoistSettings");
      var saveToken = shell.find(page, "saveTokenButton");
      var tokenTop = page.tokenField.mapToItem(page, 0, 0).y;
      if (!check(openTodoist.visible && openTodoist.mapToItem(page, 0, 0).y < tokenTop && Math.abs(saveToken.mapToItem(page, 0, 0).y + saveToken.height / 2 - (tokenTop + page.tokenField.height / 2)) <= 1 && page.tokenField.placeholderText === "Paste your API token" && shell.find(page, "accountSection").description !== "", "signed out: Open Todoist settings, then the field with Save token beside it")) return;
      // Signed out, the account's steps come first.
      if (!check(JSON.stringify(shell.settingsSections(page)) === JSON.stringify(["Account", "Panel", "Open command", "Bar", "Refresh"]), "signed out: the sections, Account first (" + JSON.stringify(shell.settingsSections(page)) + ")")) return;
      // Typed like a user: a masked field ignores an assigned text. Later,
      // so the settings page has already taken focus (its own callLater),
      // as it has by the time a user clicks the field.
      shell.put("reply-token-set.json", JSON.stringify({ ok: false, code: "INVALID_TOKEN", error: "Todoist didn't accept the API token." }));
      Qt.callLater(function() {
        page.tokenField.focusInput();
        for (var t of "wrong-token") ev.keyClickChar(t, Qt.NoModifier, -1);
        if (!check(page.tokenField.secretText === "wrong-token" && page.tokenField.text === "\u2022".repeat(11), "the token field shows dots only (" + page.tokenField.text.length + " dots, " + page.tokenField.secretText.length + " secret)")) return;
        page.saveToken();
      });
      break;
    case 26:
      if (!check(store.helperInput === "", "the token isn't kept after it was written (" + store.helperInput.length + " characters)")) return;
      if (!check(view.settingsPage.tokenField.secretText === "wrong-token", "a refused token stays in the field")) return;
      var tokenPage = view.settingsPage;
      // A paste the token field refuses: its line says why, in place of
      // the refused token's error.
      tokenPage.tokenField.focusInput();
      shell.refusedPaste("the token field", tokenPage.tokenField, function() { return shell.find(tokenPage, "tokenError"); }, null, function() {
        shell.put("reply-token-set.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user }));
        tokenPage.tokenField.clear();
        tokenPage.tokenField.focusInput();
        for (var r of "right-token") ev.keyClickChar(r, Qt.NoModifier, -1);
        tokenPage.saveToken();
      });
      break;
    case 27:
      if (!check(view.settingsPage.tokenField.secretText === "" && view.settingsPage.tokenField.text === "" && store.helperInput === "", "a stored token leaves the field and memory")) return;
      view.settingsClosed();
      view.openAdd();
      view.field.text = "After sign-in";
      view.submit(true);
      if (!check(view.addBusy, "an add runs again")) return;
      break;
    case 28:
      if (!check(view.field.text === "" && view.addError === "", "the add after signing in again worked (" + view.addError + ")")) return;
      // A reply after the last bar went: nothing restarts the poll. The
      // sync is held until the bars are gone.
      one.close();
      shell.hold("sync");
      store.sync();
      shell.panelsAlive = false;
      break;
    case 29:
      shell.release("sync");
      wait.waitFor(function() { return !store.busy; }, 15000, function(answered) {
        if (!check(answered, "the held sync answered after the bars went")) return;
        if (!check(!store.polling && !store.poll.running, "no poll without a bar (" + store.poll.running + ")")) return;
        shell.callsBefore = shell.calls().length;
        store.refreshIfStale(0);
        shell.panelsAlive = true;
      });
      break;
    case 30:
      if (!check(shell.calls().length === shell.callsBefore && !store.busy, "no refresh ran without a bar")) return;
      // Autocomplete: projects after #, labels after @.
      shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
      one.open();
      break;
    case 101:
      // A sync still running when the user signs out: its reply is for the
      // account that went and must show nothing (the sign-out waits behind it,
      // held until the step has looked).
      shell.hold("sync");
      shell.hold("token-clear");
      store.sync();
      break;
    case 102:
      shell.callsBefore = shell.calls("token-clear").length;
      store.signOut();
      shell.release("sync");
      break;
    case 103:
      if (!check(store.snapshot === null && !store.loaded && !one.barContent.countLabel.visible, "a sync reply from before sign-out shows nothing of the old account (" + JSON.stringify([store.loaded, one.barContent.countLabel.visible]) + ")")) return;
      shell.release("token-clear");
      break;
    case 104:
      if (!check(button.tooltipText === "Todoist: not signed in" && shell.calls("token-clear").length === shell.callsBefore + 1, "signed out: the bar says so, one token-clear (" + button.tooltipText + ")")) return;
      shell.put("reply-token-set.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user }));
      store.setToken("again");
      break;
    case 105:
      // Switching tokens purges queued mutations from the old session
      // (generation stamped at enqueue) and still syncs the new session.
      shell.put("reply-token-set.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user }));
      shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
      shell.hold("token-set");
      store.setToken("switched");
      wait.waitFor(function() { return shell.held("token-set"); }, 15000, function(heldToken) {
        if (!check(heldToken && store.signedIn, "token-set is held while still signed in")) return;
        two.open();
        var previousAccount = two.popup.bodyItem;
        previousAccount.openAdd();
        previousAccount.field.text = "Old session draft";
        previousAccount.startSearch();
        previousAccount.settingsRequested();
        if (!check(previousAccount.editingSettings && previousAccount.searchDraft === "Old session draft", "Settings opened with a draft parked in Search")) return;
        var staleReq = store.add("Pre-switch task", "", "");
        store.complete("t4");
        store.flushCompletions();
        var addsBeforeSwitch = shell.calls("add").length;
        var appliesBeforeSwitch = shell.calls("apply").length;
        var syncsBeforeSwitch = shell.calls("sync").length;
        shell.release("token-set");
        wait.waitFor(function() { return !store.busy && store.signedIn && store.loaded; }, 15000, function(switched) {
          if (!check(switched && staleReq > 0 && shell.calls("add").length === addsBeforeSwitch && shell.calls("apply").length === appliesBeforeSwitch && shell.calls("sync").length === syncsBeforeSwitch + 1, "token-set purged queued pre-switch mutations and synced the new session (" + JSON.stringify([switched, shell.calls("add").length - addsBeforeSwitch, shell.calls("apply").length - appliesBeforeSwitch, shell.calls("sync").length - syncsBeforeSwitch]) + ")")) return;
          two.close();
          // An in-flight add that fails with SIGNED_OUT transitions to
          // signed_out without setting addUnseen (no bar dot), and purges
          // queued non-token jobs behind it.
          one.open();
          wait.waitFor(function() { var v = one.popup.bodyItem; return one.opened && v && v.active; }, 10000, function(openedForAdd) {
            if (!check(openedForAdd, "opened before SIGNED_OUT add")) return;
            if (!check(!one.popup.bodyItem.fieldOpen && one.popup.bodyItem.field.text === "", "the new account opens without the previous account’s Quick Add draft")) return;
            var addView = one.popup.bodyItem;
            addView.openAdd();
            addView.field.text = "Signed out task";
            shell.put("reply-add.json", JSON.stringify({ ok: false, code: "SIGNED_OUT", error: "Not signed in to Todoist." }));
            shell.hold("add");
            addView.submit(true);
            wait.waitFor(function() { return shell.held("add"); }, 15000, function(heldAdd) {
              if (!check(heldAdd && store.addPending, "add is held before SIGNED_OUT")) return;
              store.complete("t4");
              store.flushCompletions();
              var appliesBeforeSignOut = shell.calls("apply").length;
              shell.release("add");
              wait.waitFor(function() { return store.account === "signed_out" && !store.busy; }, 15000, function(signedOutOnAdd) {
                if (!check(signedOutOnAdd && !store.addUnseen && shell.unseenShown() === "" && store.addError === "" && store.addDraft === "" && !store.addPending, "an add failing with SIGNED_OUT clears addUnseen and leaves no bar dot (" + JSON.stringify([signedOutOnAdd, store.addUnseen, shell.unseenShown(), store.addError, store.addDraft, store.addPending]) + ")")) return;
                if (!check(shell.calls("apply").length === appliesBeforeSignOut && store.queue.length === 0, "SIGNED_OUT purged queued mutations (" + JSON.stringify([shell.calls("apply").length - appliesBeforeSignOut, store.queue.length]) + ")")) return;
                one.close();
                shell.put("reply-add.json", JSON.stringify(Object.assign(shell.snapshot(), { added: "t1" })));
                wait.waitFor(function() { return !one.popup.visible; }, 5000, function(closedAfterAdd) {
                  if (!check(closedAfterAdd, "closed after SIGNED_OUT add")) return;
                  // And a sync failing with SIGNED_OUT after signing in again:
                  store.setToken("again");
                  wait.waitFor(function() { return store.signedIn && store.loaded && !store.busy; }, 15000, function(backIn) {
                    if (!check(backIn, "signed in before SIGNED_OUT sync")) return;
                    store.addUnseen = true;
                    shell.put("reply-sync.json", JSON.stringify({ ok: false, code: "SIGNED_OUT", error: "Not signed in to Todoist." }));
                    store.sync();
                    wait.waitFor(function() { return store.account === "signed_out" && !store.busy; }, 15000, function(signedOutOnSync) {
                      if (!check(signedOutOnSync && !store.addUnseen && shell.unseenShown() === "", "sync SIGNED_OUT clears addUnseen")) return;
                      shell.signedOutAddChecked = true;
                    });
                  });
                });
              });
            });
          });
        });
      });
      break;
    case 106:
      if (!check(!store.loaded && !one.barContent.countLabel.visible && button.tooltipText === "Todoist: not signed in", "SIGNED_OUT: no tasks, no count (" + button.tooltipText + ")")) return;
      one.open();
      break;
    case 107:
      if (!check(shell.find(view, "stateText").text === "Add your Todoist API token in Settings" && view.rows.length === 0, "SIGNED_OUT: the popup asks for a token, no rows (" + JSON.stringify([shell.find(view, "stateText").text, view.rows.length]) + ")")) return;
      // The keyring is locked: unlocking it can fix that, so the popup
      // offers Retry. Unlocked, it holds a value that another program
      // stored and that isn't a token: Retry checks again (step 108).
      shell.callsBefore = shell.calls("status").length;
      shell.put("reply-status.json", JSON.stringify({ ok: false, code: "KEYRING_LOCKED", error: "The keyring that holds the Todoist token is locked. Unlock it and try again." }));
      store.check();
      wait.waitFor(function() { return store.account === "error" && !store.busy; }, 15000, function(locked) {
        var retry = shell.find(view, "stateButton");
        if (!check(locked && shell.find(view, "stateText").text === "The keyring that holds the Todoist token is locked. Unlock it and try again." && retry.visible && retry.text === "Retry", "a locked keyring: the popup says so, with Retry (" + JSON.stringify([locked, shell.find(view, "stateText").text, retry.text]) + ")")) return;
        shell.put("reply-status.json", JSON.stringify({ ok: false, code: "INVALID_TOKEN", error: "Todoist didn't accept the API token." }));
        retry.clicked();
      });
      break;
    case 108:
      if (!check(shell.find(view, "stateText").text === "Todoist didn't accept the API token.", "a refused stored value: the popup says so (" + shell.find(view, "stateText").text + ")")) return;
      // Retry would get the same refusal: the popup's button opens
      // Settings, with the token form, the reason, and Sign out to remove
      // the stored value and the cache without a working token.
      var toSettings = shell.find(view, "stateButton");
      if (!check(toSettings.visible && toSettings.text === "Open settings", "a refused stored value: the popup offers Open settings, not Retry (" + toSettings.text + ")")) return;
      toSettings.clicked();
      var refusedPage = view.settingsPage;
      if (!check(view.editingSettings, "Open settings opened Settings")) return;
      if (!check(shell.find(refusedPage, "signedOutForm").visible && !shell.find(refusedPage, "signedInRow").visible && shell.find(refusedPage, "tokenError").text === "Todoist didn't accept the API token.", "a refused stored value: the token form and the reason (" + shell.find(refusedPage, "tokenError").text + ")")) return;
      var errorSignOut = shell.find(refusedPage, "errorSignOutButton");
      if (!check(errorSignOut && errorSignOut.visible && errorSignOut.text === "Sign out", "a refused stored value: Sign out is offered")) return;
      shell.put("reply-token-clear.json", JSON.stringify({ ok: true, state: "signed_out", user: null }));
      shell.callsBefore = shell.calls("token-clear").length;
      errorSignOut.clicked();
      break;
    case 109:
      if (!check(shell.calls("token-clear").length === shell.callsBefore + 1 && !shell.find(view.settingsPage, "errorSignOutButton").visible, "Sign out ran one token-clear and is gone once signed out")) return;
      // A token stored whose new cache couldn't be written: the warning
      // shows until a sync answers (held until the step has seen it).
      shell.put("reply-token-set.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user, warning: "Can't save the Todoist cache (%1).\u001fPermission denied (os error 13)" }));
      shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
      shell.hold("sync");
      store.setToken("again");
      break;
    case 110:
      if (!check(store.error === "Can't save the Todoist cache (Permission denied (os error 13)).", "token-set's warning shows (" + store.error + ")")) return;
      view.settingsClosed();
      // No tasks yet, so the list says why a sync failed. The held sync
      // finds the keyring locked: Retry. The next one is refused by
      // Todoist: Open settings, where Sign out and a new token are.
      shell.put("reply-sync.json", JSON.stringify({ ok: false, code: "KEYRING_LOCKED", error: "The keyring that holds the Todoist token is locked. Unlock it and try again." }));
      shell.release("sync");
      wait.waitFor(function() { return store.errorCode === "KEYRING_LOCKED" && !store.busy; }, 15000, function(locked) {
        var stateButton = shell.find(view, "stateButton");
        if (!check(locked && !store.loaded && shell.find(view, "stateText").text === "The keyring that holds the Todoist token is locked. Unlock it and try again." && stateButton.visible && stateButton.text === "Retry", "a sync that found the keyring locked: no tasks, why, Retry (" + JSON.stringify([locked, store.loaded, shell.find(view, "stateText").text, stateButton.text]) + ")")) return;
        shell.put("reply-sync.json", JSON.stringify({ ok: false, code: "INVALID_TOKEN", error: "Todoist didn't accept the API token." }));
        var syncs = shell.calls("sync").length;
        stateButton.clicked();
        wait.waitFor(function() { return shell.calls("sync").length === syncs + 1 && !store.busy; }, 15000, function(retried) {
          if (!check(retried && shell.find(view, "stateText").text === "Todoist didn't accept the API token." && stateButton.text === "Open settings", "Retry synced again; a token Todoist refused: why, with Open settings, not Retry (" + JSON.stringify([retried, shell.find(view, "stateText").text, stateButton.text]) + ")")) return;
          stateButton.clicked();
          if (!check(view.editingSettings && shell.find(view.settingsPage, "signedInRow").visible && shell.find(view.settingsPage, "signOutButton").visible, "Open settings opened Settings, signed in, with Sign out")) return;
          view.settingsClosed();
          shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
          shell.put("reply-status.json", JSON.stringify({ ok: true, state: "signed_in", user: shell.snapshot().user }));
          one.close();
          store.check();
        });
      });
      break;
    case 111:
      // Settings, signed in: Account last. Sign out asks first: one click,
      // Enter or Space only asks; Cancel, Esc and leaving the page put the
      // row back; the question's own Sign out signs out. The keyring
      // refuses it (locked): the token stays, so the user is still signed
      // in, with the reason under the row.
      shell.put("reply-token-clear.json", JSON.stringify({ ok: false, code: "KEYRING_LOCKED", error: "The keyring that holds the Todoist token is locked. Unlock it and try again." }));
      ev.mouseClick(button, button.width / 2, button.height / 2, Qt.LeftButton, Qt.NoModifier, -1);
      wait.waitFor(function() { var v = one.popup.bodyItem; return one.opened && v && v.active; }, 10000, function(opened) {
        if (!check(opened, "the popup opened for Settings")) return;
        var settingsView = one.popup.bodyItem;
        settingsView.settingsRequested();
        var page = settingsView.settingsPage;
        wait.waitFor(function() { return page.backTarget.activeFocus; }, 5000, function(shown) {
          if (!check(shown, "the settings page has the keys")) return;
          if (!check(JSON.stringify(shell.settingsSections(page)) === JSON.stringify(["Panel", "Open command", "Bar", "Refresh", "Account"]), "signed in: the sections, Account last (" + JSON.stringify(shell.settingsSections(page)) + ")")) return;
          var others = shell.find(page, "othersTasks");
          if (!check(others.description === "In Today, Upcoming, Week, the Inbox and the bar" && shell.find(page, "openCommand").field.Accessible.name === "Open command", "Tasks assigned to others says where; the command field keeps its name")) return;
          var clears = shell.calls("token-clear").length;
          var signOut = shell.find(page, "signOutButton");
          var shownOn = function(name) { var item = shell.find(page, name); return !!item && item.visible; };
          var asking = function() { return shownOn("signOutQuestion") && !shownOn("signedInRow"); };
          var unchanged = function() { return store.signedIn && shell.calls("token-clear").length === clears && !store.tokenBusy; };
          var click = function(name) { var item = shell.find(page, name); ev.mouseClick(item, item.width / 2, item.height / 2, Qt.LeftButton, Qt.NoModifier, -1); };
          // Each stage after a frame: a row that just showed is laid out then.
          var spot = null;
          var stages = [function() {
            spot = signOut.mapToItem(page, signOut.width / 2, signOut.height / 2);
            click("signOutButton");
          }, function() {
            // A double-click: its second click lands where the first did,
            // on Cancel, never on the Sign out that signs out.
            if (!check(asking() && unchanged(), "a click on Sign out asks")) return false;
            ev.mouseClick(page, spot.x, spot.y, Qt.LeftButton, Qt.NoModifier, -1);
            if (!check(unchanged() && !asking() && shownOn("signedInRow"), "a second click on the same spot cancels, it does not sign out (" + JSON.stringify([store.signedIn, store.tokenBusy, asking()]) + ")")) return false;
          }, function() {
            click("signOutButton");
          }, function() {
            if (!check(asking() && unchanged() && shell.find(page, "signOutAsk").text === "Sign out of Ada Lovelace?" && !shownOn("signOutUnsent"), "a click on Sign out only asks (" + JSON.stringify([asking(), unchanged()]) + ")")) return false;
            // A completion still in its undo window would be dropped: the question says so.
            store.complete("t4");
            if (!check(shownOn("signOutUnsent") && shell.find(page, "signOutUnsent").text === "Changes not sent to Todoist yet will be lost.", "unsent changes: the question says they will be lost")) return false;
            store.undo("t4");
          }, function() {
            click("cancelSignOut");
            if (!check(!asking() && shownOn("signedInRow") && unchanged(), "Cancel put the row back")) return false;
          }, function() {
            click("signOutButton");
          }, function() {
            shell.find(page, "cancelSignOut").forceActiveFocus();
            ev.keyClick(Qt.Key_Escape, Qt.NoModifier, -1);
            if (!check(!asking() && settingsView.editingSettings && unchanged(), "Esc put the row back, the page stays")) return false;
          }, function() {
            click("signOutButton");
          }, function() {
            if (!check(asking(), "asked again")) return false;
            settingsView.settingsClosed();
            settingsView.settingsRequested();
          }, function() {
            if (!check(!asking() && shownOn("signedInRow") && unchanged(), "leaving the page put the row back")) return false;
            // The keys: Enter asks (the keys on Cancel), Shift+Tab to the
            // question's Sign out before it, Enter signs out.
            signOut.forceActiveFocus(Qt.TabFocusReason);
            ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
            if (!check(asking() && unchanged() && shell.find(page, "cancelSignOut").activeFocus, "Enter on Sign out only asks, the keys on Cancel")) return false;
          }, function() {
            ev.keyClick(Qt.Key_Backtab, Qt.ShiftModifier, -1);
            var confirm = shell.find(page, "confirmSignOut");
            if (!check(confirm.activeFocus && confirm.kind === "destructive" && signOut.kind === "secondary", "Shift+Tab: the destructive Sign out")) return false;
            ev.keyClick(Qt.Key_Return, Qt.NoModifier, -1);
            check(store.tokenBusy && !asking() && signOut.activeFocus, "the second Sign out signs out; the row is back, with the keys");
          }];
          var go = function() {
            if (!stages.length) return;
            var stage = stages.shift();
            shell.afterFrame(page, function() { if (stage() !== false) go(); });
          };
          go();
        });
      });
      break;
    case 112:
      if (!check(store.tokenError === "The keyring that holds the Todoist token is locked. Unlock it and try again.", "a refused sign-out says why (" + store.tokenError + ")")) return;
      var refusedSignOut = shell.find(view.settingsPage, "signedInError");
      if (!check(view.editingSettings && refusedSignOut.visible && refusedSignOut.text === store.tokenError && shell.find(view.settingsPage, "signedInRow").visible, "the page says why, under the signed-in row (" + JSON.stringify([view.editingSettings, refusedSignOut.visible, refusedSignOut.text, shell.find(view.settingsPage, "signedInRow").visible, view.settingsPage.visible, one.opened]) + ")")) return;
      view.settingsClosed();
      one.close();
      // A sync that times out (exit 124, no reply) keeps the cached tasks.
      shell.put("exit-sync", "124");
      store.sync();
      break;
    case 113:
      if (!check(store.loaded && !!store.model.byId.t4 && store.failures >= 1, "a timed-out sync keeps the tasks (" + store.failures + " failures)")) return;
      // A reply that isn't JSON: the helper failed, the tasks stay.
      shell.put("exit-sync", "");
      shell.put("reply-sync.json", "not json");
      store.sync();
      break;
    case 114:
      if (!check(store.loaded && !!store.model.byId.t4, "a sync with a broken reply keeps the tasks")) return;
      shell.put("reply-sync.json", JSON.stringify(shell.snapshot()));
      store.sync();
      break;
"""
