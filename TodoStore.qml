pragma Singleton
import QtQuick
import Quickshell.Io
import "kit"
import "kit/FoamyNative.js" as FoamyNative
import "Model.js" as Model
import "Edit.js" as Edit

// Todoist for every bar instance: one helper process at a time, the last
// snapshot, the sign-in, completions waiting for their undo window, and the
// poll. A qmldir singleton is created once per shell (QML engine), so this
// runs once however many monitors draw the bar; it polls only while some
// bar instance is alive (FoamyShared scope "todoist").
//
// Helper jobs run in order. A sync asked for while another job is running
// or waiting is dropped: every reply but status and sign-out carries the
// snapshot. Sign-out and a new token bump `generation`, so a reply from a
// job that started before them is ignored.
QtObject {
  id: store

  readonly property string pluginDir: FoamyNative.localPath(Qt.resolvedUrl("."))
  // The bounded helper command; the runtime fixture supplies its own command.
  property var helperCommand: function (args) {
    return ["timeout", "--kill-after=2s", "30s"].concat(FoamyNative.command(store.pluginDir, "foamy-todoist-helper", args))
  }

  // ---- the sign-in --------------------------------------------------------------
  // checking (the first status), signed_out, signed_in, error (the keyring
  // can't be read: accountError says why), unavailable (no helper for this CPU).
  property string account: "checking"
  readonly property bool signedIn: account === "signed_in"
  onAccountChanged: if (account === "signed_out")
    addUnseen = false
  property var user: null
  property string accountError: ""
  // The helper's code for accountError ("" without one): the view offers
  // Settings instead of Retry for a stored value that isn't a token.
  property string accountErrorCode: ""
  // Why the last token-set or token-clear failed (shown in Settings).
  property string tokenError: ""
  property int generation: 0

  // ---- the data ------------------------------------------------------------------
  property var snapshot: null
  readonly property bool loaded: snapshot !== null
  // Until the first snapshot, a verified sign-in can already own Quick Add.
  readonly property string accountId: {
    const owner = loaded ? snapshot.user : user
    return owner && Model.validId(owner.id) ? owner.id : ""
  }
  // Indexed once per snapshot (Model.index); views and counts read this.
  property var model: Model.index(null)
  onSnapshotChanged: model = Model.index(snapshot)
  property double syncedAt: 0
  // Why the last sync, change or add failed ("" when it worked); the data
  // shown stays the last good one.
  property string error: ""
  property string errorCode: ""
  property int failures: 0
  // Not before this (ms), when Todoist said how long to wait (RATE_LIMITED).
  property double retryUntil: 0

  // The clock "today" comes from; tests replace it (Upcoming's groups
  // depend on the weekday).
  property var now: function () {
    return new Date()
  }
  // The user's local date. A timer that ran through a suspend fires late,
  // so the clock is also read on every snapshot reply, every poll tick and
  // every open (Quickshell has no resume signal).
  property string today: Model.dayKey(now())
  property Timer midnight: Timer {
    running: true
    interval: Model.msToMidnight(store.now())
    onTriggered: store.updateToday()
  }
  function updateToday() {
    var day = Model.dayKey(now())
    if (day !== today)
      today = day
    midnight.interval = Model.msToMidnight(now())
    midnight.restart()
  }

  // The bar's numbers and the switch's counts, without completions that left the list.
  readonly property var counts: Model.counts(model, today, {
    hidden: sending,
    hideOthers: hideOthers
  })
  // "Tasks assigned to others" (pushed by the panels): "hide" leaves them out
  // of Today, Upcoming, the Inbox and these counts.
  property string othersTasks: "hide"
  readonly property bool hideOthers: othersTasks !== "show"

  // ---- settings (pushed by the panels) -------------------------------------------
  property int refreshSeconds: 300
  // The view of the last open, for "Open on: Last view" (this shell session only).
  property string lastView: "today"
  property string lastProject: ""
  // What was being typed in the add field when the popup closed, for the
  // next open (this shell session only, never on disk).
  property string addDraft: ""

  // ---- completions and moves -------------------------------------------------------
  // What the panel is doing to a task, one operation per task at a time:
  // An insertion-ordered Map from task ID to {state, day}:
  //   "struck"       completed in the panel, still undoable
  //   "move"         moved to `day` ("" for no date), still undoable
  //   "sending"      the completion was sent: hidden until the reply says
  //   "moveSent"     the move was sent: shown at `day` until the reply
  //   "unconfirmed"  the apply call had no conclusive answer: Todoist may
  //                  have completed the task or changed its date. It shows, but
  //                  can't be completed or moved again until a fresh
  //                  snapshot says what happened.
  // Completing a moved task drops its move; nothing else changes a task's
  // operation until it settles. Struck and moved tasks are sent together
  // once no completion or move was added for `undoMs`, or when the popup
  // closes. A typed date on its way (an editor save) and a failed move's
  // reason (moveErrors) are not operations: either can stand beside one.
  readonly property int undoMs: 4000
  property var operations: new Map()
  // The views the rows and the editor read ({id: true}; moves {id: day}).
  readonly property var operationViews: Model.operationViews(operations)
  readonly property var struck: operationViews.struck
  readonly property var sending: operationViews.sending
  readonly property var unconfirmed: operationViews.unconfirmed
  readonly property var moves: operationViews.moves
  readonly property var movesSent: operationViews.movesSent
  readonly property int struckCount: Object.keys(struck).length
  // Why a task's last move failed ({id: message}), for its editor (in Small
  // the list's error line is out of sight); a new move of it clears it.
  property var moveErrors: Model.dict()
  // What the rows show: the sent moves and the waiting ones.
  readonly property var shownMoves: operationViews.shownMoves
  readonly property bool pending: struckCount > 0 || Object.keys(moves).length > 0
  property Timer undoWindow: Timer {
    interval: store.undoMs
    onTriggered: store.flushCompletions()
  }
  // A task's operation state, "" for none.
  function operationState(id) {
    var op = operations.get(id)
    return op ? op.state : ""
  }
  // Keep insertion order even for numeric IDs. A new state takes its
  // place at the end; changing a waiting move's day keeps its place.
  function changeOperations(changes) {
    if (!changes.size)
      return
    var next = new Map(operations)
    changes.forEach(function (op, id) {
      var old = next.get(id)
      if (!op || (old && old.state !== op.state))
        next.delete(id)
      if (op)
        next.set(id, op)
    })
    operations = next
  }
  // A reply settles only the tasks it sent that are still in that state.
  function settleOperations(ids, from, to) {
    var changes = new Map()
    ids.forEach(function (id) {
      if (store.operationState(id) === from)
        changes.set(id, to)
    })
    changeOperations(changes)
  }
  function endOperations(states) {
    var changes = new Map()
    operations.forEach(function (op, id) {
      if (states.indexOf(op.state) >= 0)
        changes.set(id, null)
    })
    changeOperations(changes)
  }
  // No operation, or a move still in its undo window: a completion or a
  // new move may take its place.
  function canChange(id) {
    var state = operationState(id)
    return state === "" || state === "move"
  }
  function complete(id) {
    if (!signedIn || !Model.validId(id) || !canChange(id))
      return
    // Completed instead of moved.
    changeOperations(new Map().set(id, {
      state: "struck"
    }))
    settleWindow()
  }
  // A row's Undo: its completion or its move.
  function undo(id) {
    var state = operationState(id)
    if (state === "move")
      return undoMove(id)
    if (state !== "struck")
      return
    settleOperations([id], "struck", null)
    if (!pending)
      undoWindow.stop()
  }
  // Only a move still in its undo window: a sent one waits for its reply.
  function undoMove(id) {
    settleOperations([id], "move", null)
    if (!pending)
      undoWindow.stop()
  }
  // Space: completes; again (or on a moved row) undoes, as the row's Undo.
  function toggleComplete(id) {
    var state = operationState(id)
    if (state === "struck" || state === "move")
      undo(id)
    else
      complete(id)
  }
  // Whether an editor save of task `id` is waiting or running.
  function savingTask(id) {
    return [current].concat(queue).some(function (job) {
      return !!job && job.extra.update === id
    })
  }
  // The completions and moves whose undo window ended (or the popup
  // closed), in one apply call per 100.
  function flushCompletions() {
    if (holdingUndo)
      return
    undoWindow.stop()
    var closing = []
    var moving = []
    var changes = new Map()
    // A task that left the snapshot meanwhile has nothing to move. One
    // whose typed date is still on its way waits for it (its move is built
    // from the date Todoist then has, so the typed time isn't lost).
    var held = false
    operations.forEach(function (op, id) {
      if (op.state === "struck") {
        closing.push({
          op: "close",
          id: id
        })
        changes.set(id, {
          state: "sending"
        })
      } else if (op.state === "move") {
        if (store.savingTask(id))
          held = true
        else if (store.model.byId[id]) {
          const task = store.model.byId[id]
          const command = {
            op: "due",
            id: id,
            date: Model.movedDate(task, op.day)
          }
          // A repeating task moves one occurrence: the helper sends its
          // rule and language along, from its cache.
          if (op.day !== "" && task.due && task.due.recurring)
            command.keep_rule = true
          moving.push(command)
          changes.set(id, {
            state: "moveSent",
            day: op.day
          })
        } else
          changes.set(id, null)
      }
    })
    changeOperations(changes)
    if (held)
      undoWindow.restart()
    var commands = closing.concat(moving)
    // At most 100 changes per helper call.
    for (let i = 0; i < commands.length; i += 100) {
      const batch = commands.slice(i, i + 100)
      enqueue("apply", {
        commands: batch
      }, {
        closing: batch.filter(function (command) {
          return command.op === "close"
        }).map(function (command) {
          return command.id
        }),
        moving: batch.filter(function (command) {
          return command.op === "due"
        }).map(function (command) {
          return command.id
        })
      })
    }
  }
  // A move to `day` ("" for no date), undoable like a completion: the row
  // shows its new day at once, the change goes when the undo window ends.
  // The time stays (Model.movedDate); a repeating task keeps its rule (this
  // occurrence moves). Returns whether the move was taken.
  // Whether a task can take a move now (not completed, sending, unknown,
  // or moving already).
  function canMove(id) {
    return signedIn && !!model.byId[id] && canChange(id)
  }
  function move(id, day) {
    var task = model.byId[id]
    if (!canMove(id))
      return false
    var changes = new Map()
    placeMove(changes, task, day)
    changeOperations(changes)
    settleWindow()
    return true
  }
  // Several tasks to one day (Overdue's Move to today), published once.
  function moveAll(ids, day) {
    var changes = new Map()
    ids.forEach(function (id) {
      var task = model.byId[id]
      if (task && store.canChange(id))
        placeMove(changes, task, day)
    })
    changeOperations(changes)
    settleWindow()
  }
  // Into `changes` (changeOperations): the move of `task` to `day`.
  function placeMove(changes, task, day) {
    var id = task.id
    clearMoveError(id)
    // Back to where it was: nothing to send, unless a typed date is still on
    // its way (then Todoist's date will change, and this pick must follow).
    if (day === (task.due ? task.due.day : "") && !savingTask(id))
      changes.set(id, null)
    else
      changes.set(id, {
        state: "move",
        day: day
      })
  }
  function settleWindow() {
    if (pending && !holdingUndo)
      undoWindow.restart()
    else if (!pending)
      undoWindow.stop()
  }
  // While a menu of days is open the undo window waits, so a pick there
  // still changes a waiting move (it can't once the move is sent).
  property var undoHolders: []
  readonly property bool holdingUndo: undoHolders.length > 0
  function holdUndo(owner, on) {
    if ((undoHolders.indexOf(owner) >= 0) === on)
      return
    if (on) {
      undoHolders = undoHolders.concat([owner])
      undoWindow.stop()
    } else {
      undoHolders = undoHolders.filter(function (item) {
        return item !== owner
      })
      if (!holdingUndo)
        settleWindow()
    }
  }
  function clearMoveError(id) {
    if (!Model.has(moveErrors, id))
      return
    var next = Object.assign(Model.dict(), moveErrors)
    delete next[id]
    moveErrors = next
  }
  function noteMoveErrors(ids, message) {
    if (message === "" || !ids.length)
      return
    var next = Object.assign(Model.dict(), moveErrors)
    ids.forEach(function (id) {
      next[id] = message
    })
    moveErrors = next
  }
  // `t`: due tomorrow.
  function moveToTomorrow(id) {
    return move(id, Model.addDays(today, 1))
  }
  // Ctrl+←/→ in the Week view: a day earlier or later than where the card
  // stands, never before today.
  function shiftDue(id, delta) {
    var task = model.byId[id]
    var day = Model.shiftedDay(task, delta, today, Model.has(moves, id) ? moves[id] : "")
    return day !== "" && move(id, day)
  }

  // ---- editing (the task editor) ---------------------------------------------------
  // One field's save is one apply job with one `update` command (Edit.js
  // builds its fields), so two saves of a task never share a batch. The
  // editor that sent a save owns it (`editorSaves`) until it closes: then
  // a failure has nowhere to show and goes to the error line instead.
  property int saveRequests: 0
  property var editorSaves: ({})
  signal taskSaved(int request, string id, bool ok, string message)
  function saveTask(id, fields) {
    if (!signedIn || !Model.validId(id) || !model.byId[id] || !fields)
      return -1
    var request = ++saveRequests
    var owned = Object.assign({}, editorSaves)
    owned[request] = true
    editorSaves = owned
    enqueue("apply", Edit.request(id, fields), {
      update: id,
      request: request,
      description: typeof fields.description === "string" ? fields.description : null
    })
    return request
  }
  // The date picker's Time and Repeat chips: the task's date as Todoist's
  // `due` date (a time set or removed; a repeating task's date without its
  // rule), or a rule from the Repeat menu (English words, `due_lang` "en").
  // A save like saveTask's, not an editor's: its failure is the task's move
  // error (under its date).
  // The Time chip: the task on `day` (the day the picker shows, a waiting
  // move's) at `time` ("HH:MM", "" none).
  function saveTime(id, day, time) {
    var task = model.byId[id]
    // A repeating task's time is in its rule: a date would drop the rule.
    if (!task || (task.due && task.due.recurring) || !Model.validDate(day))
      return -1
    return saveDue(id, Model.timedDate(task, day, time))
  }
  // The Repeat chip's × and Remove: the task on `day` (as saveTime), its
  // time kept, no longer repeating. On its own day its date goes back as it
  // is (a fixed-zone instant unchanged).
  function stopRepeating(id, day) {
    var task = model.byId[id]
    if (!task || !Model.validDate(day))
      return -1
    return saveDue(id, task.due && day === task.due.day ? task.dueDate : Model.movedDate(task, day))
  }
  function saveDue(id, date) {
    if (typeof date !== "string")
      return -1
    return saveDate(id, {
      op: "due",
      id: id,
      date: date
    })
  }
  function saveRule(id, rule) {
    if (typeof rule !== "string" || rule === "")
      return -1
    return saveDate(id, {
      op: "update",
      id: id,
      due_string: rule,
      due_lang: "en"
    })
  }
  function saveDate(id, command) {
    if (!signedIn || !Model.validId(id) || !model.byId[id])
      return -1
    clearMoveError(id)
    undoMove(id)
    var request = ++saveRequests
    enqueue("apply", {
      commands: [command]
    }, {
      update: id,
      request: request,
      description: null,
      due: true
    })
    return request
  }
  // The editor closed: its saves still in flight report to the error line.
  function releaseSaves(requests) {
    var owned = Object.assign({}, editorSaves)
    requests.forEach(function (request) {
      delete owned[request]
    })
    editorSaves = owned
  }
  // An edit the editor couldn't send as it let its task go: the error
  // line says why, as for a save that fails after the editor closed.
  function editRefused(message) {
    if (message !== "")
      error = message
  }
  function saveDone(job, ok, message) {
    var request = job.extra.request
    var owned = Model.has(editorSaves, request)
    if (owned) {
      let rest = Object.assign({}, editorSaves)
      delete rest[request]
      editorSaves = rest
    } else if (!ok && message !== "") {
      // A chip's change: under the task's date in the editor, and on the
      // list's line, where the picker was.
      if (job.extra.due)
        noteMoveErrors([job.extra.update], message)
      error = message
    }
    // A saved description is the one the editor compares with from now on.
    if (ok && job.extra.description !== null && description.id === job.extra.update)
      description = Object.assign({}, description, {
        text: job.extra.description
      })
    taskSaved(request, job.extra.update, ok, message)
  }

  // The open editor's description (not in the snapshot): one at a time,
  // {id, state: "" | "loading" | "ready" | "error", text, truncated,
  // error}. A reply for another request (another task, a closed editor) is
  // ignored.
  property var description: ({
      id: "",
      state: "",
      text: "",
      truncated: false,
      error: ""
    })
  property int descriptionRequest: 0
  function loadDescription(id) {
    if (!signedIn || !Model.validId(id))
      return
    var request = ++descriptionRequest
    // Previews: the sample descriptions, no helper.
    if (fixtures) {
      description = {
        id: id,
        state: "ready",
        text: Model.has(fixtureDescriptions, id) ? fixtureDescriptions[id] : "",
        truncated: false,
        error: ""
      }
      return
    }
    // Only the newest read waits: one queued for an earlier selection goes.
    queue = queue.filter(function (job) {
      return job.command !== "task"
    })
    description = {
      id: id,
      state: "loading",
      text: "",
      truncated: false,
      error: ""
    }
    enqueue("task", {
      id: id
    }, {
      describe: id,
      request: request
    })
  }
  function dropDescription() {
    descriptionRequest++
    queue = queue.filter(function (job) {
      return job.command !== "task"
    })
    description = {
      id: "",
      state: "",
      text: "",
      truncated: false,
      error: ""
    }
  }
  function describeDone(job, reply, ok, code) {
    if (!ok && reply && reply.code === "SIGNED_OUT") {
      failed(reply, code)
      return
    }
    if (job.extra.request !== descriptionRequest || description.id !== job.extra.describe)
      return
    var task = ok && reply.task && typeof reply.task === "object" ? reply.task : null
    if (task && task.id === job.extra.describe && typeof task.description === "string") {
      description = {
        id: task.id,
        state: "ready",
        text: task.description,
        truncated: task.truncated === true,
        error: ""
      }
      return
    }
    description = Object.assign({}, description, {
      state: "error",
      error: ok ? FoamyI18n.t("Todoist sent an unexpected reply.") : failureText(reply, code)
    })
  }

  // ---- adding -------------------------------------------------------------------
  property int addRequests: 0
  // A request's end: ok (the task exists, maybe with a warning) or not.
  // `kind` says what the message means for the task (addErrorKind).
  signal addFinished(int request, bool ok, string message, string kind)
  // A token-set's end (the settings page clears the field on success).
  signal tokenSetFinished(bool ok)
  function add(text, dueDate, projectId) {
    if (!signedIn || accountId === "")
      return -1
    if (projectId && !model.projects[projectId]) {
      addErrorKind = "refused"
      addError = FoamyI18n.t("This project is unavailable. Choose another view.")
      return -1
    }
    var request = ++addRequests
    enqueue("add", {
      text: text,
      due_date: dueDate || null,
      project_id: projectId || null
    }, {
      request: request
    })
    return request
  }
  // The add field's add in flight, once per shell: the popup that sent it
  // may close and another monitor's open before the reply. Every view
  // shows it busy (no second add of the same text on Enter); once added,
  // every view drops the text where it is unchanged (fieldAdded).
  property int pendingAdd: -1
  property string pendingAddText: ""
  // Whether the original submitted prefix survived the user's edits.
  // A replacement is a new draft even when it has the same spelling.
  property bool sentKept: false
  readonly property bool addPending: pendingAdd >= 0
  // Why the field's last add failed, or its warning ("" when it worked):
  // it stays with the draft, also when the reply came after closing.
  property string addError: ""
  // What addError means for the task: "unknown" (Quick Add went out, no
  // answer came: it may exist, adding again may make two), "added" (it
  // exists, with a warning), "refused" (it was never added: sending it
  // again is safe), or "" (a reason of the field's own, not a send's).
  property string addErrorKind: ""
  // A failed add's draft and reason have not been seen: the bar buttons
  // say so until a view shows the add field with its error line (each
  // view reports that: TodoView.addErrorShown), or the reason goes with
  // the draft (TodoView.closed).
  property bool addUnseen: false
  // No mark without its reason: whatever ends the reason ends the mark.
  onAddErrorChanged: if (addError === "") {
    addUnseen = false
    addErrorKind = ""
  }
  // `kept`: sentKept as the reply came (what stays: afterAdd).
  signal fieldAdded(string text, bool kept, int request)
  function addFromField(text, dueDate, projectId) {
    if (addPending)
      return false
    addError = ""
    addUnseen = false
    var request = add(text, dueDate, projectId)
    if (request < 0)
      return false
    pendingAdd = request
    pendingAddText = text
    sentKept = true
    return true
  }
  // A field's or the draft's text once `sent` was added: what was typed
  // after it (Model.typedAfter) while every edit kept it in front, else
  // the whole replacement draft.
  function afterAdd(text, sent, kept) {
    return kept ? Model.typedAfter(text, sent) : text
  }
  onAddFinished: function (request, ok, message, kind) {
    if (request !== pendingAdd)
      return
    var sent = pendingAddText
    var kept = sentKept
    pendingAdd = -1
    pendingAddText = ""
    sentKept = false
    // Set before the reason: a view that shows the error line as it
    // comes clears it at once. With every popup closed, the draft is the
    // store's; an open one's is in its field.
    addUnseen = signedIn && !ok && message !== "" && (addDraft !== "" || FoamyShared.demandCount("todoist") > 0)
    addErrorKind = message !== "" ? kind : ""
    addError = message
    if (!ok)
      return
    // What was added leaves the draft; text typed after it stays (as in
    // the field).
    addDraft = afterAdd(addDraft, sent, kept)
    fieldAdded(sent, kept, request)
  }

  // ---- the helper queue ---------------------------------------------------------
  // {command, input, extra}; `current` is the running one.
  property var queue: []
  property var current: null
  readonly property bool busy: current !== null || queue.length > 0
  // A job that brings a new snapshot is running: the footer's Refresh spins.
  readonly property bool syncing: current !== null && current.command !== "status" && current.command !== "token-clear" && current.command !== "token-set" && current.command !== "task"
  readonly property bool tokenBusy: [current].concat(queue).some(function (job) {
    return !!job && (job.command === "token-set" || job.command === "token-clear")
  })
  readonly property bool adding: [current].concat(queue).some(function (job) {
    return !!job && job.command === "add"
  })
  // At most this many jobs wait; more are refused (sign-out always goes).
  readonly property int maxQueue: 20
  readonly property string queueFullText: FoamyI18n.t("Too many changes are waiting. Try again in a moment.")
  function enqueue(command, input, extra) {
    // Capture the owner before the job waits behind a sync or a credential change.
    const scoped = command === "apply" || command === "add" || command === "task"
    if (scoped)
      input = Object.assign({}, input, {
        expected_account: accountId
      })
    var job = {
      command: command,
      input: input === null ? "" : JSON.stringify(input) + "\n",
      extra: extra || {},
      generation: generation
    }
    if (account === "unavailable") {
      drop(job, accountError)
      return false
    }
    if (fixtures) {
      drop(job, "")
      return false
    }
    if (scoped && accountId === "") {
      drop(job, FoamyI18n.t("Refresh Todoist before changing tasks."))
      return false
    }
    if (refuseUnconfirmedEdit(job))
      return false
    if (command === "sync" && busy && !job.extra.soon)
      return false
    if (queue.length >= maxQueue && command !== "token-clear") {
      drop(job, command === "sync" ? "" : queueFullText)
      return false
    }
    queue = queue.concat([job])
    Qt.callLater(next)
    return true
  }
  function next() {
    if (current)
      return
    while (queue.length) {
      const job = queue[0]
      queue = queue.slice(1)
      if (job.generation !== generation && job.command !== "token-set" && job.command !== "token-clear") {
        drop(job, "")
        continue
      }
      // An earlier apply may have lost its reply while this edit waited.
      if (refuseUnconfirmedEdit(job))
        continue
      // While Todoist asks to wait, nothing that calls it starts: a sync
      // is dropped, an add or a change ends at once as failed.
      if (Date.now() < retryUntil && (job.command === "sync" || job.command === "add" || job.command === "apply" || job.command === "task")) {
        drop(job, job.command === "sync" ? "" : rateLimitText())
        continue
      }
      start(job)
      return
    }
  }
  function refuseUnconfirmedEdit(job) {
    if (!job.extra.update || operationState(job.extra.update) !== "unconfirmed")
      return false
    drop(job, FoamyI18n.t("Checking with Todoist…"))
    return true
  }
  function rateLimitText() {
    return FoamyI18n.t("Todoist is limiting requests. Try again in %1 seconds.", [FoamyI18n.number(Math.max(1, Math.ceil((retryUntil - Date.now()) / 1000)))])
  }
  // A job that will never run settles here: an add ends as failed, the
  // tasks of a change come back to the list (with `message` on the error
  // line), a token check says why.
  function drop(job, message) {
    if (job.command === "add") {
      const request = job.extra.request
      // Later: add() returns its request before the view can match the end.
      Qt.callLater(function () {
        store.addFinished(request, false, message, "refused")
      })
    }
    if (job.extra.closing) {
      settleOperations(job.extra.closing, "sending", null)
      if (message !== "")
        error = message
    }
    // Moves that never ran: the tasks stay where they were, the line says why.
    if (job.extra.moving) {
      settleOperations(job.extra.moving, "moveSent", null)
      noteMoveErrors(job.extra.moving, message)
      if (message !== "")
        error = message
    }
    // A save that never ran: the editor keeps the text and says why.
    if (job.extra.update) {
      Qt.callLater(function () {
        store.saveDone(job, false, message)
      })
    }
    if (job.extra.describe && job.extra.request === descriptionRequest && message !== "")
      description = Object.assign({}, description, {
        state: "error",
        error: message
      })
    if (job.command === "token-set") {
      if (message !== "")
        tokenError = message
      tokenSetFinished(false)
    }
  }
  function start(job) {
    current = job
    helperInput = job.input
    // Always a pipe, closed once the input (maybe none) is written: the
    // helper reads its request to the end of standard input.
    helper.stdinEnabled = true
    helper.command = helperCommand([job.command])
    helper.running = true
  }
  // The one way a job ends: its exit, or a start that failed (code -1).
  function finish(code, text) {
    var job = current
    if (!job)
      return
    current = null
    Qt.callLater(next)
    handle(job, code, text)
  }
  // What the running job writes to the helper's standard input.
  property string helperInput: ""
  property Process helper: Process {
    onStarted: {
      if (store.helperInput !== "")
        store.helper.write(store.helperInput)
      store.helper.stdinEnabled = false
      // Written: the request (a token, for token-set) isn't kept in QML.
      store.helperInput = ""
      if (store.current)
        store.current.input = ""
    }
    stdout: StdioCollector {
      id: helperOutput
      waitForEnd: true
    }
    onExited: function (code) {
      store.finish(code, helperOutput.text)
    }
    // After exited() this finds nothing in flight; before it, the helper never started.
    onRunningChanged: if (!running)
      store.finish(-1, "")
  }

  // A helper message, translated: a catalog key, then the values for its %1, %2…
  function helperText(message) {
    var parts = Model.messageParts(message)
    return FoamyI18n.t(parts.key, parts.values)
  }
  // What an add's end means for the task (addErrorKind). The helper says
  // UNKNOWN_OUTCOME when Quick Add went out without an answer; a run with
  // no reply at all (timed out, killed) may have sent it too. A helper
  // that never started (-1) sent nothing.
  function addOutcome(ok, reply, code) {
    if (ok)
      return "added"
    if (reply)
      return reply.code === "UNKNOWN_OUTCOME" ? "unknown" : "refused"
    return code === -1 ? "refused" : "unknown"
  }
  function failureText(reply, code) {
    if (reply && typeof reply.error === "string" && reply.error !== "")
      return helperText(reply.error)
    return code === 124 ? FoamyI18n.t("Todoist didn't answer in time.") : FoamyI18n.t("The Todoist helper failed.")
  }

  function handle(job, code, text) {
    if (FoamyNative.unavailable(code)) {
      account = "unavailable"
      accountError = FoamyI18n.t(FoamyNative.UNAVAILABLE_TEXT)
      accountErrorCode = ""
      const waiting = queue
      queue = []
      waiting.forEach(function (queued) {
        store.drop(queued, store.accountError)
      })
      // What was sent may have happened: unconfirmed changes stay.
      endOperations(["struck", "move", "sending", "moveSent"])
      moveErrors = Model.dict()
      undoWindow.stop()
      if (job.command === "add")
        addFinished(job.extra.request, false, accountError, "refused")
      if (job.extra.update)
        saveDone(job, false, accountError)
      if (job.command === "task")
        drop(job, accountError)
      return
    }
    var reply = Model.parseReply(text)
    var ok = !!reply && reply.ok === true
    var stale = job.generation !== generation
    // Todoist's retry time, from whichever call learned it (an add's
    // follow-up too), with a default wait when it gave none.
    var wait = stale ? 0 : Model.retryDelayMs(reply)
    if (wait > 0)
      retryUntil = Math.max(retryUntil, Date.now() + wait)
    // A poll or status can discover the switch before Undo expires. Discard the
    // previous session before another job or editor can use a shared task ID.
    // A raw token has no owner in offline status. Drop the previous session
    // before statusDone schedules the sync that identifies its current owner.
    const signedInStatus = job.command === "status" && ok && reply.state === "signed_in"
    if (!stale && signedInStatus && !reply.user && accountId !== "") {
      clearSession()
      return statusDone(reply, ok, code)
    }
    const identifiesAccount = job.command === "sync" || signedInStatus
    if (!stale && reply && (reply.code === "ACCOUNT_CHANGED" || (ok && identifiesAccount && accountId !== "" && (!reply.user || reply.user.id !== accountId)))) {
      accountErrorCode = "ACCOUNT_CHANGED"
      accountError = FoamyI18n.t("The Todoist account changed. Retry to load the current account.")
      account = "error"
      clearSession()
      user = null
      drop(job, "")
      return
    }
    if (job.command === "status")
      return stale ? undefined : statusDone(reply, ok, code)
    if (job.command === "token-set" || job.command === "token-clear")
      return tokenDone(job, reply, ok, code)
    if (job.command === "task")
      return stale ? undefined : describeDone(job, reply, ok, code)
    if (stale) {
      if (job.command === "add")
        addFinished(job.extra.request, false, "", "")
      if (job.extra.update)
        saveDone(job, false, "")
      return
    }
    if (!ok && reply && reply.code === "SIGNED_OUT") {
      failed(reply, code)
      if (job.command === "add")
        addFinished(job.extra.request, false, "", "")
      if (job.extra.update)
        saveDone(job, false, "")
      return
    }
    if (job.extra.closing || job.extra.moving) {
      // These failures happen before dispatch or explicitly refuse the request.
      // A timeout, a lost response or an unreadable response may follow a write.
      const refused = reply && ["INVALID_ARGUMENT", "INVALID_TOKEN", "KEYRING_UNAVAILABLE", "KEYRING_LOCKED", "LOCK_UNAVAILABLE", "BUSY", "TLS_UNSUPPORTED", "RATE_LIMITED"].indexOf(reply.code) >= 0
      const nextState = !ok && code !== -1 && !refused ? {
        state: "unconfirmed"
      } : null
      settleOperations(job.extra.closing || [], "sending", nextState)
      settleOperations(job.extra.moving || [], "moveSent", nextState)
    }
    if (Model.freshSnapshot(reply))
      receive(reply)
    else if (ok && job.command === "add")
      snapshot = Model.withAddedTask(snapshot, model.projects, reply)
    else if (!ok && job.command !== "add" && !job.extra.update)
      failed(reply, code)
    // What the failed completions and moves did is learned from a
    // snapshot, now.
    if (!ok && (job.extra.closing || job.extra.moving))
      syncSoon()
    if (job.extra.moving) {
      if (!ok)
        noteMoveErrors(job.extra.moving, failureText(reply, code))
      else if (reply.results)
        job.extra.moving.forEach(function (id) {
          var result = reply.results[id]
          if (Model.has(reply.results, id) && result !== "ok")
            store.noteMoveErrors([id], result && typeof result.error === "string" ? store.helperText(result.error) : FoamyI18n.t("Todoist didn't accept the change."))
        })
    }
    if (job.command === "add") {
      const outcome = addOutcome(ok, reply, code)
      let message = ""
      if (outcome === "unknown") {
        message = FoamyI18n.t("Todoist didn't answer. The task may have been added: check the list before adding it again.")
        syncSoon()
      } else if (!ok)
        message = failureText(reply, code)
      else if (reply.warning)
        message = helperText(reply.warning)
      addFinished(job.extra.request, ok, message, outcome)
    } else if (ok && reply.warning)
      error = helperText(reply.warning)
    if (job.extra.update) {
      // The task's own result: "ok", or why Todoist refused it.
      const result = ok && reply.results && Model.has(reply.results, job.extra.update) ? reply.results[job.extra.update] : null
      const saved = result === "ok"
      saveDone(job, saved, saved ? "" : !ok ? failureText(reply, code) : result && typeof result.error === "string" ? helperText(result.error) : FoamyI18n.t("Todoist didn't accept the change."))
    } else if (ok && reply.results)
      reportResults(reply.results)
  }

  function statusDone(reply, ok, code) {
    if (!ok) {
      account = "error"
      accountError = failureText(reply, code)
      accountErrorCode = reply && typeof reply.code === "string" ? reply.code : ""
      return
    }
    accountError = ""
    accountErrorCode = ""
    user = reply.user || null
    if (reply.state !== "signed_in" && account !== "signed_out")
      clearSession()
    account = reply.state === "signed_in" ? "signed_in" : "signed_out"
    if (signedIn)
      sync()
  }

  function tokenDone(job, reply, ok, code) {
    if (job.command === "token-set")
      tokenSetFinished(ok)
    if (!ok) {
      tokenError = failureText(reply, code)
      // A sign-out that didn't finish (a locked keyring): still signed in.
      if (job.command === "token-clear")
        check()
      return
    }
    tokenError = ""
    clearSession()
    // The token is stored but its new cache wasn't written: shown until a
    // sync answers.
    if (reply.warning)
      error = helperText(reply.warning)
    user = reply.user || null
    account = reply.state === "signed_in" ? "signed_in" : "signed_out"
    if (signedIn)
      sync()
  }

  function reportResults(results) {
    for (const id in results) {
      const result = results[id]
      if (result !== "ok") {
        error = result && typeof result.error === "string" ? helperText(result.error) : FoamyI18n.t("Todoist didn't accept the change.")
        errorCode = result && typeof result.code === "string" ? result.code : "HTTP"
        return
      }
    }
  }

  function receive(reply) {
    // A reply after a suspend can come before the midnight timer has
    // caught up: the counts it brings are for the date on the clock now.
    updateToday()
    snapshot = reply
    endOperations(["unconfirmed"])
    moveErrors = Model.dict()
    var at = Date.parse(reply.synced_at)
    syncedAt = isNaN(at) ? Date.now() : at
    if (reply.user)
      user = reply.user
    error = ""
    errorCode = ""
    failures = 0
    retryUntil = 0
    // A late reply must not start the poll again once no bar is left.
    if (polling)
      poll.restart()
  }

  function failed(reply, code) {
    errorCode = reply && typeof reply.code === "string" ? reply.code : ""
    error = failureText(reply, code)
    failures++
    // Signed out elsewhere (the keyring item went): say so.
    if (errorCode === "SIGNED_OUT") {
      clearSession()
      account = "signed_out"
      user = null
      return
    }
    // Count the backed-off wait from this failure (only while polling).
    if (polling)
      poll.restart()
  }

  function resetData() {
    if (lastView === "project")
      lastView = "today"
    lastProject = ""
    addDraft = ""
    addError = ""
    addUnseen = false
    snapshot = null
    syncedAt = 0
    error = ""
    errorCode = ""
    failures = 0
    retryUntil = 0
    operations = new Map()
    undoHolders = []
    moveErrors = Model.dict()
    undoWindow.stop()
    dropDescription()
  }

  // ---- what the panels ask for --------------------------------------------------
  function check() {
    enqueue("status", null)
  }
  function sync() {
    if (signedIn && Date.now() >= retryUntil)
      enqueue("sync", null)
  }
  // A sync even while other jobs wait (unless one is already on its way).
  function syncSoon() {
    var queued = [current].concat(queue).some(function (job) {
      return !!job && job.command === "sync"
    })
    if (signedIn && !queued)
      enqueue("sync", null, {
        soon: true
      })
  }
  // Opening the popup refreshes data older than `maxAgeMs`.
  function refreshIfStale(maxAgeMs) {
    updateToday()
    if (polling && !busy && Date.now() - syncedAt > maxAgeMs)
      sync()
  }
  function retry() {
    if (account === "error" || account === "checking")
      check()
    else
      sync()
  }
  function setToken(token) {
    tokenError = ""
    // The token goes to the helper on stdin only.
    enqueue("token-set", {
      token: token
    })
  }
  // Bumps `generation`, drops queued jobs from the previous session (keeping
  // token-set and token-clear), and clears the session's data.
  function clearSession() {
    generation++
    var keep = function (job) {
      return job.command === "token-set" || job.command === "token-clear"
    }
    var dropped = queue.filter(function (job) {
      return !keep(job)
    })
    queue = queue.filter(keep)
    resetData()
    // Every dropped add ends (failed, no message), so no view waits on it.
    dropped.forEach(function (job) {
      store.drop(job, "")
    })
  }
  function signOut() {
    tokenError = ""
    clearSession()
    enqueue("token-clear", null)
  }

  // Every `refreshSeconds` while signed in and some bar is alive; failures
  // back off (twice as long each time, at most 30 minutes, never sooner
  // than Todoist's retry_after).
  // Automatic syncs (the poll, refreshIfStale) only while a bar is alive.
  readonly property bool polling: signedIn && FoamyShared.memberCount("todoist") > 0
  property Timer poll: Timer {
    running: store.polling
    repeat: true
    interval: Model.backoffSeconds(store.refreshSeconds, store.failures, Math.max(0, (store.retryUntil - Date.now()) / 1000)) * 1000
    // A tick after a suspend may be the first thing to run on a new day.
    onTriggered: {
      store.updateToday()
      if (store.polling)
        store.sync()
    }
  }

  // ---- links ----------------------------------------------------------------------
  // Todoist links open with the open command (Preferences "openCommand",
  // pushed by the panels; empty: xdg-open), split into argv without a
  // shell (Model.openArgv). It runs in its own session (setsid), so it and
  // what it starts outlive the shell (a user-launched application). The
  // wrapper waits up to 2 s for it: its exit status when it ends by then,
  // otherwise 0, as a browser can hold its launcher open while it runs.
  // One launch at a time, at most 8 waiting; only app.todoist.com links.
  property string openCommand: ""
  readonly property string launchScript: ['setsid -w -- "$@" </dev/null >/dev/null 2>&1 &', 'opener=$!', 'for _ in {1..20}; do', '  kill -0 "$opener" 2>/dev/null || { wait "$opener"; exit; }', '  sleep 0.1', 'done', 'exit 0'].join("\n")
  property var launches: []
  property bool launchRunning: false
  // Why the last launch failed ("" once one worked); the footer shows it.
  property string launchError: ""
  function openUrl(url) {
    if (!/^https:\/\/app\.todoist\.com\//.test(url) || launches.length >= 8)
      return
    launches = launches.concat([Model.openArgv(openCommand, url)])
    launchNext()
  }
  function openView(kind, id) {
    openUrl(Model.webUrl(kind, id))
  }
  function launchNext() {
    if (launchRunning || !launches.length)
      return
    var argv = launches[0]
    launches = launches.slice(1)
    launchRunning = true
    launcher.command = ["timeout", "--kill-after=1s", "10s", "bash", "-c", launchScript, "bash"].concat(argv)
    launcher.running = true
  }
  // Every launch ends here once: its exit code, or -1 when the wrapper never started.
  function launched(code) {
    if (!launchRunning)
      return
    launchRunning = false
    Qt.callLater(launchNext)
    launchError = code === 0 ? "" : FoamyI18n.t("Can't open Todoist")
  }
  property Process launcher: Process {
    onExited: function (code) {
      store.launched(code)
    }
    onRunningChanged: if (!running)
      store.launched(-1)
  }

  // Preview: sample data, and no helper is ever started.
  property bool fixtures: false
  property var fixtureDescriptions: ({})
  function loadFixture(reply, signedInState) {
    fixtures = true
    queue = []
    generation++
    resetData()
    account = signedInState === false ? "signed_out" : "signed_in"
    user = reply ? reply.user : null
    if (reply)
      receive(reply)
  }

  // Later, so a preview can turn on `fixtures` first.
  Component.onCompleted: Qt.callLater(check)
}
