// The panel's view logic, pure: the helper's snapshot in, the rows of each
// view out (grouped, sorted, counted). Days are the user's local dates
// ("YYYY-MM-DD", the shell's clock); nothing here reads the clock itself.
// TodoStore computes an index once per snapshot and the rows once per
// snapshot, day or view change, never per frame.

// Todoist's web app. The todoist:// links in the API docs need the desktop
// app; these work in any browser.
var WEB = "https://app.todoist.com/app/"

function webUrl(kind, id) {
  if (kind === "inbox" || kind === "today" || kind === "upcoming")
    return WEB + kind
  if ((kind === "project" || kind === "task") && validId(id))
    return WEB + kind + "/" + encodeURIComponent(id)
  return ""
}

// A map with no prototype: keys such as "constructor" or "__proto__"
// (names and ids come from the user's data) are ordinary keys.
function dict() {
  return Object.create(null)
}

// Whether `map` (a plain object from JSON or QML) holds `key` itself.
function has(map, key) {
  return !!map && typeof map === "object" && Object.prototype.hasOwnProperty.call(map, key)
}

function validId(id) {
  return typeof id === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(id)
}

// Todoist colour names → the theme colour nearest to each (FoamyPalette
// roles). Unknown names are muted, like Todoist's own default (charcoal).
var COLOR_ROLES = {
  berry_red: "error",
  red: "error",
  magenta: "error",
  orange: "warning",
  yellow: "warning",
  salmon: "warning",
  olive_green: "success",
  lime_green: "success",
  green: "success",
  mint_green: "success",
  teal: "info",
  sky_blue: "info",
  light_blue: "info",
  blue: "accent",
  grape: "accent",
  violet: "accent",
  lavender: "accent",
  charcoal: "muted",
  grey: "muted",
  taupe: "muted"
}

function colorRole(name) {
  return Object.prototype.hasOwnProperty.call(COLOR_ROLES, name) ? COLOR_ROLES[name] : "muted"
}

// API priority 4 is the user's p1.
function priorityRole(priority) {
  return priority === 4 ? "error" : priority === 3 ? "warning" : priority === 2 ? "accent" : "muted"
}

// The completion ring by priority, so the priority reads by more than its
// hue: p1 a thicker, filled ring, p4 a thin, empty one ({border px, fill
// alpha at rest}; hover adds RING_HOVER). Completed, the ring is filled
// with its colour (RING_DONE): that colour reads 4.5:1 on the background,
// so the background's colour, the check's ink, reads as well on the fill.
var RING_HOVER = 0.16
var RING_DONE = 1
function ringLook(priority) {
  return priority === 4 ? { border: 2, fill: 0.4 } : priority === 1 ? { border: 1, fill: 0 } : { border: 1.5, fill: 0.12 }
}

// ---- days -------------------------------------------------------------------

function pad(n) {
  return (n < 10 ? "0" : "") + n
}

function dayKey(date) {
  return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate())
}

// Noon of that local day: adding days to it never lands on the wrong date
// across a daylight-saving change.
function dayDate(key) {
  return new Date(Number(key.slice(0, 4)), Number(key.slice(5, 7)) - 1, Number(key.slice(8, 10)), 12)
}

function addDays(key, days) {
  var date = dayDate(key)
  date.setDate(date.getDate() + days)
  return dayKey(date)
}

// A real calendar day as "YYYY-MM-DD" (no 30 February).
function validDate(text) {
  if (typeof text !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(text))
    return false
  return dayKey(dayDate(text)) === text
}

// Whole days from `from` to `to` (both keys).
function daysBetween(from, to) {
  return Math.round((dayDate(to) - dayDate(from)) / 86400000)
}

// A due date as {day, time ("HH:MM" or ""), minutes (-1 without a time),
// recurring}. Floating dates are local already; fixed-zone ones ("…Z") are
// UTC and shown in local time. null for no or a broken date.
function dueOf(due) {
  if (!due || typeof due.date !== "string")
    return null
  var text = due.date
  if (!/^\d{4}-\d{2}-\d{2}/.test(text))
    return null
  var recurring = due.is_recurring === true
  if (text.length === 10)
    return { day: text, time: "", minutes: -1, recurring: recurring }
  if (text.endsWith("Z")) {
    var moment = new Date(text)
    if (isNaN(moment.getTime()))
      return null
    return { day: dayKey(moment), time: pad(moment.getHours()) + ":" + pad(moment.getMinutes()), minutes: moment.getHours() * 60 + moment.getMinutes(), recurring: recurring }
  }
  var match = /^T(\d{2}):(\d{2})/.exec(text.slice(10))
  if (!match)
    return null
  return { day: text.slice(0, 10), time: match[1] + ":" + match[2], minutes: Number(match[1]) * 60 + Number(match[2]), recurring: recurring }
}

// How a day reads next to today: "today", "yesterday", "tomorrow",
// "weekday" (within a week either way) or "date". QML words it.
function dayKind(key, today) {
  var days = daysBetween(today, key)
  if (days === 0)
    return "today"
  if (days === -1)
    return "yesterday"
  if (days === 1)
    return "tomorrow"
  // Only the coming days by weekday: last Friday reads as its date, so it
  // never looks like next Friday.
  return days > 0 && days < 7 ? "weekday" : "date"
}

// ---- text -------------------------------------------------------------------

// Task content as plain text: [text](url) links show their text; bold,
// italic, strikethrough and code markers are dropped. Markers inside words
// (snake_case, 2*3*4) stay.
function plainText(text) {
  if (typeof text !== "string")
    return ""
  return text
    .replace(/!?\[([^\]\n]*)\]\((?:[^()\s]|\([^()\s]*\))*\)/g, "$1")
    .replace(/(^|[^\w*])(\*\*|__)(?=\S)([^\n]*?\S)\2(?![\w*])/g, "$1$3")
    .replace(/(^|[^\w*])([*_])(?=\S)([^\n*_]*?\S)\2(?![\w*])/g, "$1$3")
    .replace(/~~(?=\S)([^\n]*?\S)~~/g, "$1")
    .replace(/`([^`\n]+)`/g, "$1")
}

// ---- the snapshot -----------------------------------------------------------

function compare(a, b) {
  return a < b ? -1 : a > b ? 1 : 0
}

// The snapshot, checked and indexed. Records that don't fit are skipped:
// the helper already validated them, this only guards the shapes QML reads.
function index(snapshot) {
  var source = snapshot && typeof snapshot === "object" ? snapshot : {}
  var list = function (value) {
    return Array.isArray(value) ? value : []
  }
  var user = source.user && typeof source.user === "object" ? source.user : null
  var projects = dict()
  var inboxId = user && validId(user.inbox_project_id) ? user.inbox_project_id : ""
  list(source.projects).forEach(function (raw) {
    if (!raw || !validId(raw.id) || typeof raw.name !== "string" || raw.is_archived === true)
      return
    projects[raw.id] = {
      id: raw.id,
      name: raw.name,
      color: typeof raw.color === "string" ? raw.color : "charcoal",
      // The Inbox has Todoist's tray, as the rail's Inbox row.
      icon: raw.inbox === true ? "inbox" : projectIcon(raw.icon),
      parentId: validId(raw.parent_id) ? raw.parent_id : "",
      order: Number(raw.child_order) || 0,
      inbox: raw.inbox === true,
      shared: raw.shared === true
    }
    if (!inboxId && raw.inbox === true)
      inboxId = raw.id
  })
  var sections = dict()
  list(source.sections).forEach(function (raw) {
    if (!raw || !validId(raw.id) || !validId(raw.project_id) || typeof raw.name !== "string")
      return
    sections[raw.id] = { id: raw.id, projectId: raw.project_id, name: raw.name, order: Number(raw.section_order) || 0 }
  })
  var tasks = []
  var byId = dict()
  list(source.tasks).forEach(function (raw) {
    if (!raw || !validId(raw.id) || typeof raw.content !== "string" || !projects[raw.project_id])
      return
    var priority = [1, 2, 3, 4].indexOf(raw.priority) >= 0 ? raw.priority : 1
    var task = {
      id: raw.id,
      text: plainText(raw.content),
      projectId: raw.project_id,
      sectionId: validId(raw.section_id) && sections[raw.section_id] ? raw.section_id : "",
      parentId: validId(raw.parent_id) ? raw.parent_id : "",
      priority: priority,
      due: dueOf(raw.due),
      labels: list(raw.labels).filter(function (label) {
        return typeof label === "string" && label !== ""
      }),
      order: Number(raw.child_order) || 0,
      dayOrder: Number(raw.day_order) || 0,
      responsible: validId(raw.responsible_uid) ? raw.responsible_uid : "",
      // For the editor: the content as Todoist has it (Markdown and all),
      // the date in Todoist's words, the deadline, and whether the helper
      // cut the labels (then they can't be edited here).
      content: raw.content,
      dueString: raw.due && typeof raw.due.string === "string" ? raw.due.string : "",
      // Todoist's own due date ("YYYY-MM-DD", with "THH:MM:SS", or "…Z"),
      // which a move keeps the shape and time of.
      dueDate: raw.due && typeof raw.due.date === "string" ? raw.due.date : "",
      deadline: validDate(raw.deadline) ? raw.deadline : "",
      labelsTruncated: raw.labels_truncated === true
    }
    tasks.push(task)
    byId[task.id] = task
  })
  // A subtask whose parent isn't listed (closed, elsewhere) is a root one.
  tasks.forEach(function (task) {
    var parent = byId[task.parentId]
    if (!parent || parent.projectId !== task.projectId || parent.sectionId !== task.sectionId)
      task.parentId = ""
  })
  return {
    user: user,
    inboxId: inboxId,
    projects: projects,
    sections: sections,
    tasks: tasks,
    byId: byId,
    labels: labelList(list(source.labels), tasks),
    members: memberLists(source, user, projects),
    people: peopleOf(source),
    truncated: source.truncated === true
  }
}

// Everyone the snapshot names, {id: {id, name, email}}.
function peopleOf(source) {
  var people = dict()
  ;(Array.isArray(source.collaborators) ? source.collaborators : []).forEach(function (raw) {
    if (raw && validId(raw.id) && typeof raw.full_name === "string" && raw.full_name !== "")
      people[raw.id] = { id: raw.id, name: raw.full_name, email: typeof raw.email === "string" ? raw.email : "" }
  })
  return people
}

// The people of each shared project, {project id: [{id, name, email}]}
// by name, the user always among them.
function memberLists(source, user, projects) {
  var people = dict()
  ;(Array.isArray(source.collaborators) ? source.collaborators : []).forEach(function (raw) {
    if (raw && validId(raw.id) && typeof raw.full_name === "string" && raw.full_name !== "")
      people[raw.id] = { id: raw.id, name: raw.full_name, email: typeof raw.email === "string" ? raw.email : "" }
  })
  if (user && validId(user.id) && typeof user.full_name === "string" && user.full_name !== "" && !people[user.id])
    people[user.id] = { id: user.id, name: user.full_name, email: typeof user.email === "string" ? user.email : "" }
  var memberships = source.project_collaborators && typeof source.project_collaborators === "object" ? source.project_collaborators : {}
  var out = dict()
  Object.keys(projects).forEach(function (id) {
    var ids = has(memberships, id) && Array.isArray(memberships[id]) ? memberships[id].slice() : []
    // Assignable: shared, or two or more people active in it (team and
    // workspace projects come with shared false).
    projects[id].assignable = projects[id].shared || ids.length >= 2
    if (!projects[id].assignable)
      return
    if (user && validId(user.id) && ids.indexOf(user.id) < 0)
      ids.push(user.id)
    out[id] = ids.filter(function (who) {
      return has(people, who)
    }).map(function (who) {
      return people[who]
    }).sort(function (a, b) {
      return compare(a.name.toLowerCase(), b.name.toLowerCase())
    })
  })
  return out
}

// Labels to suggest: the personal ones from Sync, then the names on open
// tasks (shared labels exist only there), one entry per name (ignoring
// case; a personal one wins), sorted by name.
function labelList(personal, tasks) {
  var byName = dict()
  personal.forEach(function (raw) {
    if (raw && validId(raw.id) && typeof raw.name === "string" && raw.name !== "")
      byName[raw.name.toLowerCase()] = { name: raw.name, personal: true }
  })
  tasks.forEach(function (task) {
    task.labels.forEach(function (name) {
      if (!byName[name.toLowerCase()])
        byName[name.toLowerCase()] = { name: name, personal: false }
    })
  })
  return Object.keys(byName).sort(compare).map(function (key) {
    return byName[key]
  })
}

// ---- autocomplete in the add field ---------------------------------------------

var MAX_SUGGESTIONS = 6
var QUICK_ADD_TRIGGERS = { "#": "project", "@": "label", "/": "section", "+": "assignee" }

// Whether text[at] is whitespace that ends a Quick Add word: a space
// escaped as `\ ` belongs to the word (`#My\ Project` is one name).
function breaksWord(text, at) {
  return /\s/.test(text.charAt(at)) && text.charAt(at - 1) !== "\\"
}

// The word at the caret when it is a Quick Add `#project` or `@label`: the
// trigger at the start or after whitespace, then up to the caret (an
// escaped space, `\ `, belongs to the word). {kind, start, end, query,
// items}: `end` is where the word ends (it may go on past the caret),
// `query` the text between the trigger and the caret (escapes undone),
// `items` the matches (none: the list hides). null without a trigger.
function suggestions(model, text, caret) {
  if (typeof text !== "string" || !(caret > 0) || caret > text.length)
    return null
  var start = caret
  while (start > 0 && !breaksWord(text, start - 1))
    start--
  var trigger = text.charAt(start)
  var kind = QUICK_ADD_TRIGGERS[trigger]
  if (!kind)
    return null
  var end = caret
  while (end < text.length && !breaksWord(text, end))
    end++
  var query = text.slice(start + 1, caret).replace(/\\ /g, " ")
  var pool
  if (kind === "project")
    pool = Object.keys(model.projects).map(function (id) {
      var project = model.projects[id]
      return { kind: "project", id: project.id, name: project.name, role: colorRole(project.color), icon: project.icon }
    })
  else if (kind === "label")
    pool = (model.labels || []).map(function (label) {
      return { kind: "label", name: label.name }
    })
  else {
    // Sections and assignees belong to the last #project before the trigger.
    var project = projectBefore(model, text, start)
    if (!project)
      return null
    if (kind === "section")
      pool = Object.keys(model.sections).map(function (id) {
        return model.sections[id]
      }).filter(function (section) {
        return section.projectId === project.id
      }).map(function (section) {
        return { kind: "section", name: section.name }
      })
    else if (!project.assignable)
      return null
    else
      pool = (has(model.members, project.id) ? model.members[project.id] : []).map(function (person) {
        return { kind: "assignee", name: person.name, email: person.email }
      })
  }
  return { kind: kind, start: start, end: end, query: query, items: matchNames(pool, query) }
}

// The project the last `#name` token before `at` names (escapes undone,
// the name matched ignoring case), or null.
function projectBefore(model, text, at) {
  var token = /(^|\s)#((?:\\ |\S)+)/g
  var name = ""
  var found
  var before = text.slice(0, at)
  while ((found = token.exec(before)) !== null)
    name = found[2].replace(/\\ /g, " ").toLowerCase()
  if (!name)
    return null
  for (var id in model.projects)
    if (model.projects[id].name.toLowerCase() === name)
      return model.projects[id]
  return null
}

// Prefix matches first, then the rest that contain the query, each by name
// (case-insensitive), at most MAX_SUGGESTIONS. Each item gets where the
// match is (matchStart, matchLength) for the bold part.
function matchNames(pool, query) {
  var needle = query.toLowerCase()
  var prefix = []
  var inside = []
  pool.forEach(function (item) {
    var at = item.name.toLowerCase().indexOf(needle)
    if (at < 0)
      return
    item.matchStart = at
    item.matchLength = needle.length
    if (at === 0)
      prefix.push(item)
    else
      inside.push(item)
  })
  var byName = function (a, b) {
    return compare(a.name.toLowerCase(), b.name.toLowerCase()) || compare(a.name, b.name)
  }
  return prefix.sort(byName).concat(inside.sort(byName)).slice(0, MAX_SUGGESTIONS)
}

// The word replaced by `#Name` or `@name` (spaces escaped as `\ `, as Quick
// Add reads them), then one space (unless one follows already); the caret
// after that space.
function applySuggestion(text, start, end, item) {
  var token = suggestionToken(item)
  var rest = text.slice(end)
  var spaced = /^\s/.test(rest) ? rest : " " + rest
  return { text: text.slice(0, start) + token + spaced, caret: start + token.length + 1 }
}

// The text an entry puts in the field.
function suggestionToken(item) {
  return ({ project: "#", label: "@", section: "/", assignee: "+" })[item.kind] + item.name.replace(/ /g, "\\ ")
}

// Whether the word at the caret (`suggest`, as suggestions() gives it)
// already is `item` as applySuggestion would put it, ignoring case: "#home"
// typed in full for Home. Inserting it would only put it back, so Enter adds.
function suggestionTyped(text, suggest, item) {
  return !!suggest && !!item && text.slice(suggest.start, suggest.end).toLowerCase() === suggestionToken(item).toLowerCase()
}

// The add field's text once Todoist has `sent`: what was typed after it
// (the field stays open for the next task), its leading spaces dropped;
// text that no longer starts with `sent` is someone's edit and stays whole.
function typedAfter(text, sent) {
  return sent !== "" && text.startsWith(sent) ? text.slice(sent.length).replace(/^\s+/, "") : text
}

// ---- Quick Add tokens (the add field's colours) ---------------------------------
// The rules are Foamy Menu's (core/TodoistInput.js, tokens and runs), with
// this file's word rule. Dates are Todoist's to read, in the account's
// language, so they are never coloured here.

// Todoist's limit; over it nothing is coloured, so a long paste can't
// build thousands of runs on the UI thread.
var MAX_TEXT = 500

// Where " // description" starts: `//` at the start or after whitespace,
// followed by whitespace or the end; -1 without one.
function descriptionStart(text) {
  var found = /(^|\s)\/\/(?=\s|$)/.exec(text)
  return found ? found.index + found[1].length : -1
}

function quickAddWordKind(word, projectSeen) {
  if (word.length < 2) return ""
  var first = word.charAt(0)
  if (first === "+" && !projectSeen) return ""
  if (first === "!") return "reminder"
  if (/^p[1-3]$/.test(word)) return "priority"
  return QUICK_ADD_TRIGGERS[first] || ""
}

// The Quick Add tokens in `text`, in order: {kind, start, end}. Kinds:
// project (#name), section (/name), label (@name), assignee (+name, only
// after a #project), priority (p1–p3; p4 is the default and stays plain),
// reminder (!text), deadline ({text}, braces closed) and description
// (" // text" to the end). A token starts at the start or after whitespace.
function quickAddTokens(text) {
  var s = String(text || "")
  var out = []
  if (s.length > MAX_TEXT)
    return out
  var description = descriptionStart(s)
  var limit = description >= 0 ? description : s.length
  var projectSeen = false
  var i = 0
  while (i < limit) {
    if (/\s/.test(s.charAt(i))) {
      i++
      continue
    }
    var end = i
    while (end < limit && !breaksWord(s, end))
      end++
    var word = s.slice(i, end)
    var first = word.charAt(0)
    if (first === "{") {
      var close = s.indexOf("}", i + 1)
      if (close > i + 1 && close < limit) {
        out.push({ kind: "deadline", start: i, end: close + 1 })
        i = close + 1
        continue
      }
    } else {
      var kind = quickAddWordKind(word, projectSeen)
      if (kind) {
        out.push({ kind: kind, start: i, end: end })
        if (kind === "project") projectSeen = true
      }
    }
    i = end
  }
  if (description >= 0)
    out.push({ kind: "description", start: description, end: s.length })
  return out
}

// The text as SafeTextField runs, [{text, color}]: each token in
// `colors[kind]`, the text between them plain (no colour: the field's
// own). [] without tokens, so the field draws plain text.
function quickAddRuns(text, colors) {
  var s = String(text || "")
  var list = quickAddTokens(s)
  if (!list.length)
    return []
  var out = []
  var at = 0
  list.forEach(function (token) {
    if (token.start > at)
      out.push({ text: s.slice(at, token.start) })
    out.push({ text: s.slice(token.start, token.end), color: colors ? colors[token.kind] : undefined })
    at = token.end
  })
  if (at < s.length)
    out.push({ text: s.slice(at) })
  return out
}

// The add field's placeholder: where the task goes (the view's project or
// date applies when the text names none). `format` is the locale's date
// formatting, `t` the catalog.
var PLACEHOLDER_KEYS = ["Add a task to the Inbox…", "Add a task for today…", "Add a task for %1…", "Add a task to %1…"]
function addPlaceholder(view, day, today, projectName, format, t) {
  if (view === "project" && projectName)
    return t("Add a task to %1…", [projectName])
  if (day && day === today)
    return t("Add a task for today…")
  if (day) {
    var date = dayDate(day)
    return t("Add a task for %1…", [format(date, "dddd") + " " + format(date, t("d MMMM"))])
  }
  return t("Add a task to the Inbox…")
}

// ---- ordering -----------------------------------------------------------------

// Todoist order within one list: roots by child_order, each followed by its
// subtasks (depth 1; deeper levels indent the same).
// A task whose parent isn't in `tasks` (filtered out) counts as a root.
function treeOrder(tasks) {
  var children = dict()
  var roots = []
  var listed = dict()
  tasks.forEach(function (task) {
    listed[task.id] = true
  })
  tasks.forEach(function (task) {
    if (task.parentId && listed[task.parentId]) {
      if (!children[task.parentId])
        children[task.parentId] = []
      children[task.parentId].push(task)
    } else
      roots.push(task)
  })
  var byOrder = function (a, b) {
    return a.order - b.order || compare(a.id, b.id)
  }
  var out = []
  var visit = function (task, depth) {
    out.push({ task: task, depth: Math.min(depth, 1) })
    ;(children[task.id] || []).sort(byOrder).forEach(function (child) {
      visit(child, depth + 1)
    })
  }
  roots.sort(byOrder).forEach(function (task) {
    visit(task, 0)
  })
  return out
}

// Within a day: timed tasks by time, then the others by day_order, then
// priority (p1 first).
function byDay(a, b) {
  var am = a.due ? a.due.minutes : -1
  var bm = b.due ? b.due.minutes : -1
  if ((am >= 0) !== (bm >= 0))
    return am >= 0 ? -1 : 1
  if (am >= 0 && am !== bm)
    return am - bm
  return a.dayOrder - b.dayOrder || b.priority - a.priority || compare(a.id, b.id)
}

// Overdue: oldest first, then as within a day.
function byOverdue(a, b) {
  return compare(a.due.day, b.due.day) || byDay(a, b)
}

// Projects for the rail: every one but the Inbox, as a tree (children under
// their parent, one indent step for any depth).
function projectTree(model) {
  var all = Object.keys(model.projects).map(function (id) {
    return model.projects[id]
  }).filter(function (project) {
    return project.id !== model.inboxId && !project.inbox
  })
  var children = dict()
  var roots = []
  all.forEach(function (project) {
    if (project.parentId && model.projects[project.parentId] && project.parentId !== model.inboxId) {
      if (!children[project.parentId])
        children[project.parentId] = []
      children[project.parentId].push(project)
    } else
      roots.push(project)
  })
  var byOrder = function (a, b) {
    return a.order - b.order || compare(a.name, b.name) || compare(a.id, b.id)
  }
  var out = []
  var seen = dict()
  var visit = function (project, depth) {
    if (seen[project.id])
      return
    seen[project.id] = true
    out.push({ project: project, depth: Math.min(depth, 1) })
    ;(children[project.id] || []).sort(byOrder).forEach(function (child) {
      visit(child, depth + 1)
    })
  }
  roots.sort(byOrder).forEach(function (project) {
    visit(project, 0)
  })
  return out
}

// ---- counts -----------------------------------------------------------------

// Someone else's task: assigned (responsible_uid) to a person other than
// the signed-in user. Unassigned tasks are always yours.
function othersTask(model, task) {
  var me = model.user && model.user.id
  return !!task.responsible && task.responsible !== me
}

// The one filter for "Tasks assigned to others: Hide" (options.hideOthers):
// false for a task the personal views and their counts leave out.
function personal(model, options, task) {
  return !(options && options.hideOthers && othersTask(model, task))
}

function isMarked(map, id) {
  return has(map, id) && !!map[id]
}

function isHidden(options, id) {
  return !!(options && has(options.hidden, id) && options.hidden[id])
}

// {inbox, today (left today: overdue + due today), overdue, week (due
// tomorrow up to seven days from today), projects: {id: open tasks}}.
function counts(model, today, options) {
  var out = { inbox: 0, today: 0, overdue: 0, week: 0, projects: dict() }
  var weekEnd = addDays(today, 7)
  model.tasks.forEach(function (task) {
    if (isHidden(options, task.id))
      return
    // Project counts are about the whole project: everyone's tasks.
    out.projects[task.projectId] = (out.projects[task.projectId] || 0) + 1
    if (!personal(model, options, task))
      return
    if (task.projectId === model.inboxId)
      out.inbox++
    if (!task.due)
      return
    if (task.due.day < today)
      out.overdue++
    if (task.due.day <= today)
      out.today++
    else if (task.due.day <= weekEnd)
      out.week++
  })
  return out
}

// ---- rows -------------------------------------------------------------------

function rowShowsDate(due, today, view, moved) {
  return !!due && (moved || view === "inbox" || view === "project" || view === "search" || due.day < today)
}

// A project's icon (the API's `icon`, Todoist's 49 names) as the kit's
// FoamyIcon name; none, or a name Todoist added later, is the default "#".
var PROJECT_ICONS = {
  airplane: "plane",
  apple: "apple",
  basketball: "volleyball",
  beach_umbrella: "umbrella",
  birthday_cake: "cake",
  book: "book",
  briefcase: "briefcase",
  broom: "brush-cleaning",
  bullseye: "target",
  calendar: "calendar",
  chart_line_uptrend_xyaxis_in_square: "chart-line",
  checkmark_line_3: "list-checks",
  clock: "clock",
  command_prompt: "square-terminal",
  cup_and_heat_waves: "coffee",
  diagram: "network",
  document: "file-text",
  dog: "dog",
  dollarsign: "dollar-sign",
  envelope: "mail",
  face_smiling: "smile",
  flag: "flag",
  folder: "folder",
  gift: "gift",
  headset: "headset",
  heart: "heart",
  house: "house",
  laboratory_flask: "flask-conical",
  laptop: "laptop",
  lightbulb: "lightbulb",
  microphone: "mic",
  moon: "moon",
  paintbrush: "paintbrush",
  paintpalette: "palette",
  person: "user",
  person_2: "users",
  pills: "pill",
  pin: "pin",
  pizza: "pizza",
  puzzlepiece_extension: "puzzle",
  school_cap: "graduation-cap",
  smartphone: "smartphone",
  sofa: "sofa",
  sparkles: "sparkles",
  star: "star",
  stethoscope: "stethoscope",
  sun_max: "sun",
  telescope: "telescope",
  video: "video"
}
function projectIcon(name) {
  return typeof name === "string" && has(PROJECT_ICONS, name) ? PROJECT_ICONS[name] : "hash"
}

function hasTaskDetails(task, due) {
  return task.deadline !== "" || task.labels.length > 0 || (!!due && due.recurring)
}

function rowShowsProject(project, view, projectId, inboxId) {
  // The project everywhere but its own view and search (which heads each
  // project's results with its name); in the Inbox only for a task from
  // elsewhere (which the Inbox view doesn't list).
  return !!project && view !== "project" && view !== "search" && (view !== "inbox" || projectId !== inboxId)
}

function rowAssignee(model, task) {
  // Assigned to someone else: their first name (an unknown id: nothing).
  var userId = model.user && model.user.id
  return task.responsible && task.responsible !== userId && has(model.people, task.responsible) ? model.people[task.responsible] : null
}

// One list row. `kind`: "header" (a section or day title, not a cursor
// stop), "fold" (Upcoming's folded Overdue row, a stop) or "task".
// `options`: struck and unconfirmed ({id: true}), moves ({id: day}, a
// move waiting for its undo window or its reply: the row stays where it
// is and shows its new day, "" for no date).
function taskRow(model, entry, today, view, options) {
  var task = entry.task
  var project = model.projects[task.projectId]
  var struck = options && options.struck
  var unconfirmed = options && options.unconfirmed
  var moves = options && options.moves
  var moved = has(moves, task.id)
  // A moved row shows its new date wherever it stands.
  var due = moved ? movedDue(task, moves[task.id]) : task.due
  var showDate = rowShowsDate(due, today, view, moved)
  var showProject = rowShowsProject(project, view, task.projectId, model.inboxId)
  var person = rowAssignee(model, task)
  return {
    kind: "task",
    key: "task:" + task.id,
    id: task.id,
    text: task.text,
    priority: task.priority,
    priorityRole: priorityRole(task.priority),
    depth: entry.depth,
    dueDay: due ? due.day : "",
    dueTime: due ? due.time : "",
    dateKind: showDate ? dayKind(due.day, today) : "",
    overdue: !!due && due.day < today,
    moved: moved,
    // The deadline on the line (a day, "" for none) and whether it is due
    // or past; the minute of a time today, for its tone.
    deadline: task.deadline,
    deadlineLate: task.deadline !== "" && task.deadline <= today,
    dueMinutes: due ? due.minutes : -1,
    recurring: !!due && due.recurring,
    showProject: showProject,
    assignee: person ? person.name.split(/\s+/)[0] : "",
    // A second line (date, project, labels, recurring) under the text.
    detail: showDate || moved || showProject || !!person || hasTaskDetails(task, due),
    projectName: project ? project.name : "",
    projectRole: project ? colorRole(project.color) : "muted",
    projectIcon: project ? project.icon : "hash",
    labels: task.labels,
    struck: isMarked(struck, task.id),
    // Its completion's outcome is unknown until the next snapshot.
    unconfirmed: isMarked(unconfirmed, task.id)
  }
}

function header(key, title, count, extra) {
  var row = { kind: "header", key: "header:" + key, title: title, count: count, dayKey: "", tomorrow: false, urgent: false }
  for (var name in extra || {})
    row[name] = extra[name]
  return row
}

function visibleTasks(model, options, filter) {
  var mineOnly = !!(options && options.personalView)
  return model.tasks.filter(function (task) {
    return !isHidden(options, task.id) && (!mineOnly || personal(model, options, task)) && filter(task)
  })
}

// One project's tasks in Todoist's order: those without a section first,
// then each section in order. [{section (null first), entries}], empty
// sections left out.
function projectGroups(model, projectId, tasks) {
  var bySection = dict()
  tasks.forEach(function (task) {
    var key = task.sectionId || ""
    if (!bySection[key])
      bySection[key] = []
    bySection[key].push(task)
  })
  var groups = bySection[""] ? [{ section: null, entries: treeOrder(bySection[""]) }] : []
  Object.keys(model.sections).map(function (id) {
    return model.sections[id]
  }).filter(function (section) {
    return section.projectId === projectId && bySection[section.id]
  }).sort(function (a, b) {
    return a.order - b.order || compare(a.id, b.id)
  }).forEach(function (section) {
    groups.push({ section: section, entries: treeOrder(bySection[section.id]) })
  })
  return groups
}

// A project view: its groups, each section with a header (its name).
function projectRows(model, projectId, today, view, options) {
  var tasks = visibleTasks(model, options, function (task) {
    return task.projectId === projectId
  })
  var rows = []
  projectGroups(model, projectId, tasks).forEach(function (group) {
    if (group.section)
      rows.push(header("section:" + group.section.id, group.section.name, group.entries.length))
    group.entries.forEach(function (entry) {
      rows.push(taskRow(model, entry, today, view, options))
    })
  })
  return rows
}

// The rows of a view. `options`: {hidden: {id: true}} (sent completions,
// left the list), struck ({id: true}, completed but undoable), overdueOpen
// (Upcoming), projectId (project view), query (search). Header titles are
// left to QML ("" for Overdue/Today; the day key for Upcoming days).
function rows(model, view, today, options) {
  // The personal views (Today, Upcoming, the Inbox) leave out tasks assigned
  // to others when asked; a project view and search show every task.
  if (view === "today" || view === "upcoming" || view === "inbox")
    options = Object.assign({}, options, { personalView: true })
  var flat = function (list) {
    return list.map(function (task) {
      return taskRow(model, { task: task, depth: 0 }, today, view, options)
    })
  }
  if (view === "inbox")
    return model.inboxId ? projectRows(model, model.inboxId, today, view, options) : []
  if (view === "project")
    return model.projects[options && options.projectId] ? projectRows(model, options.projectId, today, view, options) : []
  if (view === "today") {
    var overdue = visibleTasks(model, options, function (task) {
      return task.due && task.due.day < today
    }).sort(byOverdue)
    var due = visibleTasks(model, options, function (task) {
      return task.due && task.due.day === today
    }).sort(byDay)
    var out = []
    if (overdue.length)
      out = out.concat([header("overdue", "overdue", overdue.length, { urgent: true, moveAll: true })], flat(overdue))
    if (due.length && overdue.length)
      out.push(header("today", "today", due.length))
    return out.concat(flat(due))
  }
  if (view === "upcoming")
    return upcomingRows(model, today, options, flat)
  if (view === "search")
    return searchRows(model, options && options.query, today, options)
  return []
}

// ---- Upcoming ----------------------------------------------------------------

// The group a future day falls in, for `today` and the locale's first day
// of the week (`weekStart`, 0 = Sunday … 6, as QML's Locale gives it):
// "day" up to the end of this week (key: the day), "week" for the next
// calendar week, "later" for the rest of this month after that (key:
// "YYYY-MM"), then one "month" per month (key: "YYYY-MM").
function upcomingGroup(day, today, weekStart) {
  var weekEnd = weekEndOf(today, weekStart)
  // Tomorrow is always a day of its own, also on the week's last day.
  if (day <= weekEnd || day === addDays(today, 1))
    return { group: "day", key: day }
  if (day <= addDays(weekEnd, 7))
    return { group: "week", key: "week" }
  if (day.slice(0, 7) === today.slice(0, 7))
    return { group: "later", key: day.slice(0, 7) }
  return { group: "month", key: day.slice(0, 7) }
}

// The last day of the calendar week `today` is in, for the locale's first
// day of the week (`weekStart`, 0 = Sunday).
function weekEndOf(today, weekStart) {
  var start = ((Number(weekStart) % 7) + 7) % 7
  return addDays(today, 6 - (dayDate(today).getDay() - start + 7) % 7)
}

// The date picker's This weekend: the coming Saturday, Monday to Friday;
// "" on a weekend day (Today and Tomorrow are the weekend then).
function weekendDay(today) {
  var weekday = dayDate(today).getDay()
  return weekday === 0 || weekday === 6 ? "" : addDays(today, 6 - weekday)
}

// Upcoming: the folded Overdue row, then the groups in order, each with a
// header (empty groups have none). Day groups have no count and no
// divider; the later ones have both, except a first one on top. Tasks by
// date, then time, then day order.
function upcomingRows(model, today, options, flat) {
  var weekStart = options && options.weekStart !== undefined ? options.weekStart : 1
  var late = visibleTasks(model, options, function (task) {
    return task.due && task.due.day < today
  }).sort(byOverdue)
  var result = []
  if (late.length) {
    var open = !!(options && options.overdueOpen)
    result.push({ kind: "fold", key: "fold:overdue", title: "overdue", count: late.length, open: open, urgent: true })
    if (open)
      result = result.concat(flat(late))
  }
  var groups = dict()
  var order = []
  visibleTasks(model, options, function (task) {
    return task.due && task.due.day > today
  }).forEach(function (task) {
    var where = upcomingGroup(task.due.day, today, weekStart)
    var key = where.group + ":" + where.key
    if (!groups[key]) {
      groups[key] = { group: where.group, key: where.key, tasks: [] }
      order.push(key)
    }
    groups[key].tasks.push(task)
  })
  var rank = { day: 0, week: 1, later: 2, month: 3 }
  order.sort(function (a, b) {
    return rank[groups[a].group] - rank[groups[b].group] || compare(groups[a].key, groups[b].key)
  })
  var weekEnd = weekEndOf(today, weekStart)
  var trail = { day: "", week: "weekday", later: "weekdayDate", month: "weekdayDate" }
  order.forEach(function (key) {
    var entry = groups[key]
    var list = entry.tasks.sort(function (a, b) {
      return compare(a.due.day, b.due.day) || byDay(a, b)
    })
    var isDay = entry.group === "day"
    result.push(header("group:" + key, entry.group, isDay ? -1 : list.length, {
      group: entry.group,
      divider: !isDay && result.length > 0,
      dayKey: isDay ? entry.key : "",
      tomorrow: isDay && entry.key === addDays(today, 1),
      // Next week starts after tomorrow when tomorrow is its first day.
      rangeStart: entry.group === "week" ? (weekEnd === today ? addDays(today, 2) : addDays(weekEnd, 1)) : "",
      rangeEnd: entry.group === "week" ? addDays(weekEnd, 7) : "",
      monthKey: isDay || entry.group === "week" ? "" : entry.key,
      showYear: entry.group === "month" && entry.key.slice(0, 4) !== today.slice(0, 4)
    }))
    flat(list).forEach(function (row) {
      row.group = entry.group
      row.trail = trail[entry.group]
      result.push(row)
    })
  })
  return result
}

// ---- the Week view (Wide) --------------------------------------------------------

// Four columns, [{key, entries, cards}]: "overdue" (oldest first), "today",
// "tomorrow" and "later", the seven days after tomorrow, each day under a
// heading ({kind: "day", key, dayKey}). The tasks are rows as in the list
// (taskRow, view "week": the project, an overdue task's date, the time),
// with the personal filter of Today and Upcoming.
function weekColumns(model, today, options) {
  options = Object.assign({}, options, { personalView: true })
  var card = function (task) {
    return taskRow(model, { task: task, depth: 0 }, today, "week", options)
  }
  // A card stands on the day a pending move gives it (Ctrl+←/→).
  var moves = options.moves
  var dayOf = function (task) {
    var due = has(moves, task.id) ? movedDue(task, moves[task.id]) : task.due
    return due ? due.day : ""
  }
  var dueOn = function (test) {
    return visibleTasks(model, options, function (task) {
      var day = dayOf(task)
      return day !== "" && test(day)
    })
  }
  var byMovedDay = function (a, b) {
    return compare(dayOf(a), dayOf(b)) || byDay(a, b)
  }
  var tomorrow = addDays(today, 1)
  var last = addDays(today, 8)
  var later = []
  var heading = ""
  dueOn(function (day) {
    return day > tomorrow && day <= last
  }).sort(byMovedDay).forEach(function (task) {
    if (dayOf(task) !== heading) {
      heading = dayOf(task)
      later.push({ kind: "day", key: "day:" + heading, dayKey: heading })
    }
    later.push(card(task))
  })
  return [
    weekColumn("overdue", dueOn(function (day) {
      return day < today
    }).sort(byMovedDay).map(card)),
    weekColumn("today", dueOn(function (day) {
      return day === today
    }).sort(byDay).map(card)),
    weekColumn("tomorrow", dueOn(function (day) {
      return day === tomorrow
    }).sort(byDay).map(card)),
    weekColumn("later", later)
  ]
}
// A column's indices, computed once: each card's `card` (its place among
// the column's tasks, headings left out; -1 on a heading), and `cards`,
// each card's entry, so the view finds an entry without searching.
function weekColumn(key, entries) {
  var cards = []
  entries.forEach(function (entry, index) {
    if (entry.kind === "task") {
      entry.card = cards.length
      cards.push(index)
    } else
      entry.card = -1
  })
  return { key: key, entries: entries, cards: cards }
}

// Ctrl+←/→ in the Week view: the task's day moved by `delta` days, never
// before today (an overdue task lands on today; a recurring one moves this
// occurrence); "" when it can't move: no date, or nothing would change.
// `from`: the day it stands on now (a pending move's), else its due day.
function shiftedDay(task, delta, today, from) {
  if (!task || !task.due)
    return ""
  var start = from || task.due.day
  var day = addDays(start, delta)
  if (day < today)
    day = today
  return day === start ? "" : day
}

// A task's due as a move to `day` leaves it ({day, time, minutes,
// recurring}, as dueOf): the time stays; "" is no date (null).
function movedDue(task, day) {
  if (day === "")
    return null
  var due = task.due
  return due ? { day: day, time: due.time, minutes: due.minutes, recurring: due.recurring } : { day: day, time: "", minutes: -1, recurring: false }
}

// The date `apply`'s `due` sends for a move to `day` (null: no date), in
// Todoist's shape: all-day stays all-day; a time stays the same local
// time, floating or (a fixed zone, "…Z") as UTC.
function movedDate(task, day) {
  if (day === "")
    return null
  var raw = task && task.dueDate || ""
  if (raw.length <= 10)
    return day
  if (!raw.endsWith("Z"))
    return day + raw.slice(10)
  var local = dayDate(day)
  local.setHours(task.due.minutes >= 0 ? Math.floor(task.due.minutes / 60) : 0, task.due.minutes >= 0 ? task.due.minutes % 60 : 0, 0, 0)
  return local.toISOString().slice(0, 19) + "Z"
}

// The date the Repeat chip's × sends: the task on `day`, no longer
// repeating. On its own day its date as it is (a fixed-zone instant
// unchanged, seconds and all), else a move's (movedDate).
function stoppedDate(task, day) {
  return task.due && day === task.due.day ? task.dueDate : movedDate(task, day)
}

// The date picker's Time chip: "9", "09", "9:30", "09.30" as "HH:MM" (a
// day's time), null for anything else.
function parseTime(text) {
  var match = /^(\d{1,2})(?:[:.](\d{2}))?$/.exec(String(text).trim())
  if (!match)
    return null
  var hours = Number(match[1])
  var minutes = match[2] === undefined ? 0 : Number(match[2])
  return hours <= 23 && minutes <= 59 ? pad(hours) + ":" + pad(minutes) : null
}

// The date `apply`'s `due` sends for the task on `day` (the one the date
// picker shows: a waiting move's) at `time` ("HH:MM"; "" makes it all-day):
// floating, or (a fixed zone, "…Z") as UTC. A task without a date is
// floating.
function timedDate(task, day, time) {
  if (time === "")
    return day
  var raw = task.dueDate || ""
  if (!raw.endsWith("Z"))
    return day + "T" + time + ":00"
  var local = dayDate(day)
  local.setHours(Number(time.slice(0, 2)), Number(time.slice(3, 5)), 0, 0)
  return local.toISOString().slice(0, 19) + "Z"
}

// The date picker's Repeat menu: rules for a task on `day` at `time`
// ("HH:MM", "" none), in English for Todoist to read whatever the
// account's language (sent with `due_lang` "en"), each starting on that
// day, so the task keeps its date: {daily, weekly, weekdays, monthly,
// yearly}.
var EN_WEEKDAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
var EN_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
function ordinal(n) {
  var tens = n % 100
  var suffix = tens >= 11 && tens <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"
  return n + suffix
}
function repeatRules(day, time) {
  var date = dayDate(day)
  var tail = (time !== "" ? " at " + time : "") + " starting " + date.getDate() + " " + EN_MONTHS[date.getMonth()] + " " + date.getFullYear()
  var rule = function (words) {
    return "every " + words + tail
  }
  return {
    daily: rule("day"),
    weekly: rule(EN_WEEKDAYS[date.getDay()]),
    weekdays: rule("weekday"),
    monthly: rule(ordinal(date.getDate())),
    yearly: rule(date.getDate() + " " + EN_MONTHS[date.getMonth()])
  }
}

// ---- a repeating task's next dates (the date picker's dashed rings) --------------
// Todoist sends only the next date and the rule in words, so the dates
// after it are read from the rule here, in English and Norwegian, for the
// common rules: every day, weekday, week, weekdays by name, N days, weeks,
// months or years, a day of the month, a date of the year, each with a
// start date it may have. Anything else (an end, "every!" counting from
// completion, "every other …" in Norwegian, several times a day, a day no
// month has, words not listed) reads as nothing: no rings rather than
// wrong ones.
var RULE_WEEKDAYS = {
  sunday: 0, sun: 0, "søndag": 0, "søn": 0,
  monday: 1, mon: 1, mandag: 1, man: 1,
  tuesday: 2, tue: 2, tues: 2, tirsdag: 2, tir: 2,
  wednesday: 3, wed: 3, onsdag: 3, ons: 3,
  thursday: 4, thu: 4, thurs: 4, torsdag: 4, tor: 4,
  friday: 5, fri: 5, fredag: 5, fre: 5,
  saturday: 6, sat: 6, "lørdag": 6, "lør": 6
}
var RULE_UNITS = {
  day: "day", days: "day", dag: "day", dager: "day",
  week: "week", weeks: "week", uke: "week", uker: "week",
  month: "month", months: "month", "måned": "month", "måneder": "month",
  year: "year", years: "year", "år": "year"
}
var RULE_MONTHS = {
  jan: 0, january: 0, januar: 0, feb: 1, february: 1, februar: 1, mar: 2, march: 2, mars: 2,
  apr: 3, april: 3, may: 4, mai: 4, jun: 5, june: 5, juni: 5, jul: 6, july: 6, juli: 6,
  aug: 7, august: 7, sep: 8, sept: 8, september: 8, oct: 9, october: 9, okt: 9, oktober: 9,
  nov: 10, november: 10, dec: 11, december: 11, des: 11, desember: 11
}
var RULE_WORKDAYS = ["weekday", "workday", "ukedag", "arbeidsdag", "hverdag"]

// A date in a rule: "21 dec 2026", "25th dec", "21. desember", "dec 21,
// 2026" (the year `year` when none; with `year` "", a date without one is
// none), as a key, or null.
function ruleDay(text, year) {
  var dayFirst = /^(\d{1,2})(?:st|nd|rd|th|\.)?\s+([a-zæøå]+)\.?(?:,?\s+(\d{4}))?$/.exec(text)
  var monthFirst = /^([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?$/.exec(text)
  var parts = dayFirst ? [dayFirst[1], dayFirst[2], dayFirst[3]] : monthFirst ? [monthFirst[2], monthFirst[1], monthFirst[3]] : null
  if (!parts || !has(RULE_MONTHS, parts[1]) || (!parts[2] && year === ""))
    return null
  var key = (parts[2] || String(year)) + "-" + pad(RULE_MONTHS[parts[1]] + 1) + "-" + pad(Number(parts[0]))
  return validDate(key) ? key : null
}

// The rule's body (what follows "every" / "hver") without its time, and
// its start date (`start` "" without one); null when it has an end, counts
// from completion, has a start date it can't read, or isn't a rule.
function ruleParts(rule) {
  var match = /^(?:every|hver|hvert)\s+(.+)$/.exec(String(rule || "").toLowerCase().trim())
  if (!match || /\b(?:ending|until|for|til|slutter)\b/.test(match[1]))
    return null
  // A start date needs its year: Todoist reads one without it from the
  // day the rule was set, which isn't known here. Its time goes first.
  var starting = /\s+(?:starting|starter|fra)\s+(?:on\s+|den\s+)?(.+)$/.exec(match[1])
  var start = starting ? ruleDay(withoutTime(starting[1]), "") : ""
  if (start === null)
    return null
  var body = withoutTime(starting ? match[1].slice(0, starting.index) : match[1])
  return { body: body, start: start }
}

// Rule words without a time of day ("at 9", "kl 9", "9am", "09:00").
function withoutTime(text) {
  return text.replace(/\s*\b(?:at|kl\.?|klokken)\s*\d{1,2}(?:[:.]\d{2})?\s*(?:am|pm)?/g, "")
    .replace(/\s*\b\d{1,2}(?:[:.]\d{2})?\s*(?:am|pm)\b/g, "")
    .replace(/\s*\b\d{1,2}:\d{2}\b/g, "")
    .trim()
}

function unitRule(body) {
  var match = /^(?:(\d{1,3})\.?\s+|(other)\s+)?([a-zæøå]+)$/.exec(body)
  if (!match || !has(RULE_UNITS, match[3]))
    return null
  var n = match[2] ? 2 : match[1] ? Number(match[1]) : 1
  return n >= 1 ? { unit: RULE_UNITS[match[3]], n: n } : null
}

function weekdaysRule(body) {
  if (RULE_WORKDAYS.indexOf(body) >= 0)
    return { unit: "weekdays", days: [1, 2, 3, 4, 5] }
  var names = body.split(/\s*(?:,|\band\b|\bog\b|&)\s*/).filter(function (name) {
    return name !== ""
  })
  if (!names.length || !names.every(function (name) {
    return has(RULE_WEEKDAYS, name)
  }))
    return null
  return { unit: "weekdays", days: names.map(function (name) {
    return RULE_WEEKDAYS[name]
  }) }
}

function dateRule(body) {
  var monthly = /^(\d{1,2})(?:st|nd|rd|th|\.)?(?:\s+(?:of the month|i måneden))?$/.exec(body)
  if (monthly) {
    var nth = Number(monthly[1])
    return nth >= 1 && nth <= 31 ? { unit: "month", n: 1, day: nth } : null
  }
  var dated = ruleDay(body, 2000)
  if (!dated)
    return null
  return { unit: "year", n: 1, day: Number(dated.slice(8)), month: Number(dated.slice(5, 7)) - 1 }
}

// {unit: "day" | "week" | "month" | "year", n, day?, month?, start} or
// {unit: "weekdays", days, start}, or null.
function readRule(rule) {
  var parts = ruleParts(rule)
  if (!parts)
    return null
  var read = unitRule(parts.body) || weekdaysRule(parts.body) || dateRule(parts.body)
  if (read)
    read.start = parts.start
  return read
}

// A monthly or yearly rule's `k`th date from `from`'s month (k = 0 is that
// month, or that year): on the rule's day (else `from`'s), the month's last
// day when it is shorter; a yearly rule with a date keeps its month.
function calendarStep(read, from, k) {
  var date = dayDate(from)
  var year = date.getFullYear()
  var month = date.getMonth()
  if (read.unit === "month")
    month += read.n * k
  else {
    year += read.n * k
    if (read.month !== undefined)
      month = read.month
  }
  var first = new Date(year, month, 1, 12)
  var last = new Date(first.getFullYear(), first.getMonth() + 1, 0, 12).getDate()
  first.setDate(Math.min(read.day !== undefined ? read.day : date.getDate(), last))
  return dayKey(first)
}

function nextByRule(read, from, k) {
  if (read.unit === "day")
    return addDays(from, read.n * k)
  if (read.unit === "week")
    return addDays(from, 7 * read.n * k)
  return calendarStep(read, from, k)
}

// The first step worth trying to reach `first` from `anchor`: steps before
// it fall before the shown weeks.
function firstStep(read, anchor, first) {
  if (first <= anchor)
    return 0
  if (read.unit === "day" || read.unit === "week")
    return Math.max(0, Math.floor(daysBetween(anchor, first) / (read.unit === "day" ? read.n : 7 * read.n)))
  var a = dayDate(anchor)
  var b = dayDate(first)
  var months = (b.getFullYear() - a.getFullYear()) * 12 + b.getMonth() - a.getMonth() - 1
  return Math.max(0, Math.floor((read.unit === "month" ? months : months / 12) / read.n))
}

// The dates a repeating task's `rule` gives after `from` (its next date,
// maybe moved off the rule), from its start date when that is later, in
// `first` … `until` (keys: the shown weeks); [] for a rule it can't read.
function ruleDates(rule, from, first, until) {
  var out = []
  if (!validDate(from) || !validDate(first) || !validDate(until))
    return out
  var read = readRule(rule)
  if (!read)
    return out
  // A later start date is the series' first date; the next date is then
  // that one moved earlier.
  var anchor = read.start !== "" && read.start > from ? read.start : from
  var after = anchor === from ? from : addDays(anchor, -1)
  var lowest = after >= first ? after : addDays(first, -1)
  if (read.unit === "weekdays") {
    for (var day = addDays(lowest, 1); day <= until && out.length < 62; day = addDays(day, 1))
      if (read.days.indexOf(dayDate(day).getDay()) >= 0)
        out.push(day)
    return out
  }
  for (var k = firstStep(read, anchor, first); out.length < 62; k++) {
    var next = nextByRule(read, anchor, k)
    if (next > until)
      break
    if (next > lowest)
      out.push(next)
  }
  return out
}

// ---- the overview (Wide's pane while no task is selected) -------------------------
// One summary of the current view, from the same snapshot and filters as
// its list, each in one pass over the view's tasks. Built only while it
// shows (TodoView).

// Today's timeline covers the hours its blocks and "now" need (todayOverview);
// a task's block is BLOCK_MINUTES long (its time has no end in Todoist).
// Empty hours outside the day hours (FOLD_BEFORE to FOLD_FROM) fold into one
// row, so one late or early task doesn't stretch the timeline.
var FOLD_BEFORE = 8
var FOLD_FROM = 18
var BLOCK_MINUTES = 60
// At most this many blocks side by side: a timeline can't show thousands,
// and a lane keeps room to click (the rest are summed up, todayOverview).
var MAX_LANES = 3
// Today's deadlines: today and the next seven days, three rows at most;
// tomorrow's first two tasks (the rest are counted).
var DEADLINE_DAYS = 7
var DEADLINE_ROWS = 3
var TOMORROW_ROWS = 2

// Today (the personal tasks due today or before): {kind: "today", left
// (due today), overdue, untimed (due today without a time), next (the
// first timed task after `options.nowMinutes` that isn't struck: {id,
// text, time, inMinutes}, or null), start and end (the timeline's hours:
// from the first block's hour, or now's when it is earlier, to the hour the
// last block ends in; both 0 without blocks), rows, nowMinutes, now
// (whether nowMinutes is inside the hours), blocks}. `rows`: the
// timeline's rows, [{from, to, fold}] (hours, `to` excluded): an hour each,
// or a fold, two or more empty hours outside FOLD_BEFORE to FOLD_FROM. An
// hour is empty when no block and not now is in it. Each block: {id, text,
// time, minutes, length (minutes, cut at midnight), struck, lane, lanes}:
// blocks that overlap share their width in lanes.
// `deadlines`: {count, tasks} of the open tasks whose deadline is today or
// within DEADLINE_DAYS after it, the first DEADLINE_ROWS of them, nearest
// first ({id, text, day, inDays}). `tomorrow`: {count, tasks} of the open
// tasks due tomorrow, the first TOMORROW_ROWS of them by time, untimed last
// ({id, text, time}). A struck task (completed, still undoable) is in
// neither.
function todayOverview(model, today, options) {
  options = Object.assign({}, options, { personalView: true })
  var now = Number(options.nowMinutes) || 0
  var out = { kind: "today", left: 0, overdue: 0, untimed: 0, next: null, start: 0, end: 0, rows: [], nowMinutes: now, now: false, blocks: [], deadlines: { count: 0, tasks: [] }, tomorrow: { count: 0, tasks: [] } }
  var struck = options.struck
  var timed = []
  var tomorrow = addDays(today, 1)
  var lastDeadline = addDays(today, DEADLINE_DAYS)
  var tomorrows = []
  var deadlines = []
  var deadlineSoon = function (task) {
    return !!task.deadline && task.deadline >= today && task.deadline <= lastDeadline
  }
  visibleTasks(model, options, function (task) {
    return (!!task.due && task.due.day <= tomorrow) || deadlineSoon(task)
  }).forEach(function (task) {
    var done = isMarked(struck, task.id)
    if (deadlineSoon(task) && !done)
      deadlines.push(task)
    if (!task.due || task.due.day > tomorrow)
      return
    if (task.due.day === tomorrow) {
      if (!done)
        tomorrows.push(task)
    } else if (task.due.day < today)
      out.overdue++
    else {
      out.left++
      if (task.due.minutes < 0)
        out.untimed++
      else
        timed.push(task)
    }
  })
  tomorrows.sort(byDay)
  out.tomorrow.count = tomorrows.length
  out.tomorrow.tasks = tomorrows.slice(0, TOMORROW_ROWS).map(function (task) {
    return { id: task.id, text: task.text, time: task.due.time }
  })
  deadlines.sort(function (a, b) {
    return compare(a.deadline, b.deadline) || a.order - b.order || compare(a.id, b.id)
  })
  out.deadlines.count = deadlines.length
  out.deadlines.tasks = deadlines.slice(0, DEADLINE_ROWS).map(function (task) {
    return { id: task.id, text: task.text, day: task.deadline, inDays: daysBetween(today, task.deadline) }
  })
  timed.sort(byDay)
  // The hours a block is in ({hour: true}), for the fold.
  var busy = dict()
  timed.forEach(function (task, i) {
    var m = task.due.minutes
    if (i === 0)
      out.start = Math.floor(Math.min(m, now) / 60)
    out.end = Math.max(out.end, Math.min(24, Math.ceil((m + BLOCK_MINUTES) / 60)))
    for (var h = Math.floor(m / 60); h * 60 < Math.min(m + BLOCK_MINUTES, 24 * 60); h++)
      busy[h] = true
    var done = isMarked(struck, task.id)
    if (!out.next && !done && m > now)
      out.next = { id: task.id, text: task.text, time: task.due.time, inMinutes: m - now }
  })
  out.now = timed.length > 0 && now >= out.start * 60 && now <= out.end * 60
  if (out.now)
    busy[Math.floor(now / 60)] = true
  out.rows = timelineRows(out.start, out.end, busy)
  // Lanes: a block takes the lowest lane free at its time; a run of blocks
  // that overlap one another splits the width by its number of lanes, at
  // most MAX_LANES. A run that needs more keeps MAX_LANES - 1 lanes of
  // blocks and sums up the rest in one "+N more" block in the last lane,
  // from the first of them to the end of the last.
  // Every block is BLOCK_MINUTES long and they come in time order, so the
  // run's blocks end in the order they started (a queue), and a block only
  // looks at the shown lanes: linear after the sort, however many tasks
  // share a time (the overview is built on the UI thread, each minute).
  var low = MAX_LANES - 1
  var run = []
  var going = []
  var head = 0
  var taken = []
  var high = 0
  var lanes = 0
  var close = function () {
    var more = null
    run.forEach(function (block) {
      if (lanes <= MAX_LANES || block.lane < low) {
        block.lanes = Math.min(lanes, MAX_LANES)
        out.blocks.push(block)
        return
      }
      if (!more) {
        more = { id: block.id, text: "", time: block.time, minutes: block.minutes, length: 0, struck: false, lane: low, lanes: MAX_LANES, more: 0 }
        out.blocks.push(more)
      }
      more.more++
      more.length = Math.max(more.length, block.minutes + block.length - more.minutes)
    })
    run = []
    going = []
    head = 0
    taken = []
    high = 0
    lanes = 0
  }
  timed.forEach(function (task) {
    var m = task.due.minutes
    while (head < going.length && going[head].end <= m) {
      var ended = going[head++]
      if (ended.lane < low)
        taken[ended.lane] = false
      else
        high--
    }
    if (run.length && head === going.length)
      close()
    // A shown lane, else above them (only the first of those is drawn, in
    // the last lane, unless the run overflows).
    var lane = 0
    while (lane < low && taken[lane])
      lane++
    if (lane < low)
      taken[lane] = true
    else
      lane = low + high++
    lanes = Math.max(lanes, lane + 1)
    going.push({ end: m + BLOCK_MINUTES, lane: lane })
    run.push({
      id: task.id,
      text: task.text,
      time: task.due.time,
      minutes: m,
      length: Math.min(BLOCK_MINUTES, out.end * 60 - m),
      struck: isMarked(struck, task.id),
      lane: lane,
      lanes: 1,
      more: 0
    })
  })
  close()
  return out
}

// The timeline's rows from `start` to `end` (todayOverview's `rows`): a
// run of two or more empty hours outside FOLD_BEFORE to FOLD_FROM is one
// fold row; `busy` holds the hours that aren't empty.
function timelineRows(start, end, busy) {
  var rows = []
  var run = []
  var flush = function () {
    if (run.length > 1)
      rows.push({ from: run[0], to: run[run.length - 1] + 1, fold: true })
    else if (run.length)
      rows.push({ from: run[0], to: run[0] + 1, fold: false })
    run = []
  }
  for (var h = start; h < end; h++) {
    if (!has(busy, h) && (h < FOLD_BEFORE || h >= FOLD_FROM)) {
      run.push(h)
      continue
    }
    flush()
    rows.push({ from: h, to: h + 1, fold: false })
  }
  flush()
  return rows
}

// Where `minutes` stands on the timeline, in rows from its top (a fold row
// as tall as an hour's): the place of a block or of now.
function timelineAt(rows, minutes) {
  for (var i = 0; i < rows.length; i++) {
    var row = rows[i]
    if (minutes < row.to * 60 || i === rows.length - 1)
      return i + Math.max(0, minutes - row.from * 60) / ((row.to - row.from) * 60)
  }
  return 0
}

// When a list's tasks are due, in order: overdue, today, "week" (after
// today to the end of this calendar week), later, and "none" (no date).
// [{key, count}], only the parts with tasks.
var WHEN_KEYS = ["overdue", "today", "week", "later", "none"]
function whenKey(task, today, weekEnd) {
  if (!task.due)
    return "none"
  var day = task.due.day
  return day < today ? "overdue" : day === today ? "today" : day <= weekEnd ? "week" : "later"
}

// A project, the Inbox or the search results: {kind: "list", total,
// sections, when, labels}. `sections` (a project only, and only when it
// has a section or a sub-project): [{kind: "section", id ("" for the tasks
// without one), name, count}] in the list's order, the empty ones left
// out, then [{kind: "project", id, name, role, count}] for its
// sub-projects (`options.projectCounts`, the rail's counts). `labels`:
// [{name, count}], the most used first.
function listOverview(model, view, today, options) {
  options = options || {}
  var projectId = view === "inbox" ? model.inboxId : view === "project" ? options.projectId : ""
  var tasks
  if (view === "search")
    tasks = searchMatches(model, options.query, options)
  else if (projectId && model.projects[projectId])
    tasks = visibleTasks(model, view === "inbox" ? Object.assign({}, options, { personalView: true }) : options, function (task) {
      return task.projectId === projectId
    })
  else
    tasks = []
  var weekEnd = weekEndOf(today, options.weekStart !== undefined ? options.weekStart : 1)
  var when = dict()
  var labels = dict()
  var bySection = dict()
  tasks.forEach(function (task) {
    var key = whenKey(task, today, weekEnd)
    when[key] = (when[key] || 0) + 1
    task.labels.forEach(function (name) {
      labels[name] = (labels[name] || 0) + 1
    })
    var section = task.sectionId || ""
    bySection[section] = (bySection[section] || 0) + 1
  })
  var out = {
    kind: "list",
    total: tasks.length,
    sections: [],
    when: WHEN_KEYS.filter(function (key) {
      return when[key] > 0
    }).map(function (key) {
      return { key: key, count: when[key] }
    }),
    labels: Object.keys(labels).sort(function (a, b) {
      return labels[b] - labels[a] || compare(a.toLowerCase(), b.toLowerCase()) || compare(a, b)
    }).map(function (name) {
      return { name: name, count: labels[name] }
    })
  }
  if (view !== "project" || !projectId)
    return out
  var sections = Object.keys(model.sections).map(function (id) {
    return model.sections[id]
  }).filter(function (section) {
    return section.projectId === projectId && bySection[section.id] > 0
  }).sort(function (a, b) {
    return a.order - b.order || compare(a.id, b.id)
  }).map(function (section) {
    return { kind: "section", id: section.id, name: section.name, count: bySection[section.id] }
  })
  var counts = options.projectCounts
  var children = Object.keys(model.projects).map(function (id) {
    return model.projects[id]
  }).filter(function (project) {
    return project.parentId === projectId
  }).sort(function (a, b) {
    return a.order - b.order || compare(a.name, b.name) || compare(a.id, b.id)
  }).map(function (project) {
    return { kind: "project", id: project.id, name: project.name, role: colorRole(project.color), icon: project.icon, count: (has(counts, project.id) && counts[project.id]) || 0 }
  })
  if (sections.length || children.length)
    out.sections = (bySection[""] ? [{ kind: "section", id: "", name: "", count: bySection[""] }] : []).concat(sections, children)
  return out
}

// Upcoming (the personal tasks): {kind: "upcoming", days, deadline,
// undated}. `days`: the seven days after today, [{day, count}];
// `deadline`: the nearest deadline from today on ({id, text, day, inDays})
// or null; `undated`: the tasks without a date (Upcoming doesn't list them).
function upcomingOverview(model, today, options) {
  options = Object.assign({}, options, { personalView: true })
  var days = []
  var at = dict()
  for (var i = 1; i <= 7; i++) {
    var day = addDays(today, i)
    at[day] = days.length
    days.push({ day: day, count: 0 })
  }
  var out = { kind: "upcoming", days: days, deadline: null, undated: 0 }
  var best = null
  visibleTasks(model, options, function () {
    return true
  }).forEach(function (task) {
    if (!task.due)
      out.undated++
    else if (has(at, task.due.day))
      days[at[task.due.day]].count++
    if (task.deadline && task.deadline >= today && (!best || task.deadline < best.deadline || (task.deadline === best.deadline && (task.order - best.order || compare(task.id, best.id)) < 0)))
      best = task
  })
  if (best)
    out.deadline = { id: best.id, text: best.text, day: best.deadline, inDays: daysBetween(today, best.deadline) }
  return out
}

// The overview of `view` (as `rows` takes it; options also nowMinutes and
// projectCounts), or null for a view that has none (the Week view).
function overview(model, view, today, options) {
  if (view === "today")
    return todayOverview(model, today, options)
  if (view === "upcoming")
    return upcomingOverview(model, today, options)
  if (view === "inbox" || view === "project" || view === "search")
    return listOverview(model, view, today, options)
  return null
}

// "in 2 h 10 min", "in 2 h", "in 5 min": how far ahead a time is.
var AHEAD_KEYS = ["in %1 h %2 min", "in %1 h", "in %1 min"]
function aheadText(minutes, t) {
  var h = Math.floor(minutes / 60)
  var m = minutes % 60
  return h && m ? t("in %1 h %2 min", [h, m]) : h ? t("in %1 h", [h]) : t("in %1 min", [m])
}

// Catalog keys the Upcoming texts use (translated by `t`, the formats
// passed to the locale's date formatting).
var UPCOMING_KEYS = ["Tomorrow", "Next week", "Later in %1", "d MMMM", "d MMM", "d", "ddd d"]

function capitalized(text) {
  return text ? text.charAt(0).toLocaleUpperCase() + text.slice(1) : text
}

// An Upcoming group header's {title, sub}. `format(date, pattern)` is the
// locale's date formatting (Qt.locale in QML), `t` the catalog.
function upcomingHeading(row, format, t) {
  if (row.group === "day") {
    var day = dayDate(row.dayKey)
    var date = format(day, t("d MMMM"))
    return row.tomorrow ? { title: t("Tomorrow"), sub: format(day, "dddd") + " " + date } : { title: capitalized(format(day, "dddd")), sub: date }
  }
  if (row.group === "week") {
    var from = dayDate(row.rangeStart)
    var to = dayDate(row.rangeEnd)
    var sameMonth = row.rangeStart.slice(0, 7) === row.rangeEnd.slice(0, 7)
    return { title: t("Next week"), sub: format(from, t(sameMonth ? "d" : "d MMM")) + "–" + format(to, t("d MMM")) }
  }
  var first = dayDate(row.monthKey + "-01")
  if (row.group === "later")
    return { title: t("Later in %1", [format(first, "MMMM")]), sub: "" }
  return { title: capitalized(format(first, row.showYear ? "MMMM yyyy" : "MMMM")), sub: "" }
}

// A task row's date on its detail line: the words for yesterday, today
// and tomorrow, the weekday within a week, else the short weekday, day and
// month ("Man. 23. nov."), with the year when it isn't this one. It starts
// a line or stands alone (a row's detail line, a Week card, the editor's
// Date and deadline, the overview), so it starts with a capital letter,
// beside "I dag", where the locale writes its names in lower case.
var DETAIL_KEYS = ["Today", "Yesterday", "Tomorrow", "ddd d MMM", "ddd d MMM yyyy"]
function detailDate(row, format, t, today) {
  if (!row || !row.dateKind || !row.dueDay)
    return ""
  var day = dayDate(row.dueDay)
  switch (row.dateKind) {
  case "today":
    return t("Today")
  case "yesterday":
    return t("Yesterday")
  case "tomorrow":
    return t("Tomorrow")
  case "weekday":
    return capitalized(format(day, "dddd"))
  default:
    return capitalized(format(day, t(row.dueDay.slice(0, 4) === today.slice(0, 4) ? "ddd d MMM" : "ddd d MMM yyyy")))
  }
}

// The editor's date in the panel's words: the day as on a row's detail
// line ("Tomorrow", a weekday, "Mon 23 Nov") and the time after it
// ("Tomorrow 09:00"); "" without a date.
function dueWords(task, format, t, today) {
  if (!task || !task.due)
    return ""
  var day = dayWords(task.due.day, format, t, today)
  return task.due.time ? day + " " + task.due.time : day
}

// A day ("YYYY-MM-DD", a deadline) in the same words; "" without one.
function dayWords(day, format, t, today) {
  return validDate(day) ? detailDate({ dueDay: day, dateKind: dayKind(day, today) }, format, t, today) : ""
}

// A day's colour role, as Todoist colours dates: past days "error", today
// "success", tomorrow "warning", the rest of the coming week "accent",
// later (or no day) "muted".
function dayRole(day, today) {
  if (!validDate(day))
    return "muted"
  var days = daysBetween(today, day)
  return days < 0 ? "error" : days === 0 ? "success" : days === 1 ? "warning" : days < 7 ? "accent" : "muted"
}

// A task row's day before its time in Upcoming's later groups: the short
// weekday next week, the short weekday and the date after that; "" elsewhere.
function trailingDay(row, format, t) {
  if (!row || !row.trail || !row.dueDay)
    return ""
  var day = dayDate(row.dueDay)
  // It stands alone in the row's trailing slot: a capital, as the row's date.
  return capitalized(format(day, row.trail === "weekday" ? "ddd" : t("ddd d")))
}

// A Later day's heading in the Week view: the weekday and the date, short
// where the columns are narrow (the pane is open). It stands alone, so it
// starts with a capital.
function weekDayHeading(dayKey, narrow, format, t) {
  var day = dayDate(dayKey)
  return capitalized(narrow ? format(day, t("ddd d MMM")) : format(day, "dddd") + " " + format(day, t("d MMMM")))
}

// ---- the open command ------------------------------------------------------------

// The argv that opens `url`: xdg-open without a command; else the command
// split on spaces (no shell, no quotes), each token that is exactly {url}
// replaced by the link, or the link appended when none is. Preferences.js
// validates the command before it can be saved.
function openArgv(command, url) {
  var tokens = String(command || "").trim().split(/ +/).filter(function (token) {
    return token !== ""
  })
  if (!tokens.length)
    return ["xdg-open", url]
  var replaced = false
  var argv = tokens.map(function (token) {
    if (token !== "{url}")
      return token
    replaced = true
    return url
  })
  return replaced ? argv : argv.concat([url])
}

// A search query's words, lowercased: {label} for `@name` (a label whose
// name starts with it), {text} for the rest (the task's text, project name
// or a label contains it). A space escaped as `\ ` belongs to the word, as
// in Quick Add (`@waiting\ on`); a lone "@" is text.
function searchWords(query) {
  var text = String(query || "")
  var out = []
  var at = 0
  while (at < text.length) {
    if (/\s/.test(text.charAt(at))) {
      at++
      continue
    }
    var end = at
    while (end < text.length && !breaksWord(text, end))
      end++
    var word = text.slice(at, end).replace(/\\ /g, " ").toLowerCase()
    out.push(word.charAt(0) === "@" && word.length > 1 ? { label: word.slice(1) } : { text: word })
    at = end
  }
  return out
}

// The search's matches: open tasks that every word of the query matches.
function searchMatches(model, query, options) {
  var words = searchWords(query)
  if (!words.length)
    return []
  return visibleTasks(model, options, function (task) {
    var project = model.projects[task.projectId]
    var haystack = [task.text, project ? project.name : ""].concat(task.labels).join("\n").toLowerCase()
    return words.every(function (word) {
      if (word.label === undefined)
        return haystack.indexOf(word.text) >= 0
      return task.labels.some(function (label) {
        return label.toLowerCase().indexOf(word.label) === 0
      })
    })
  })
}

// A title cut into runs [{text, bold}]: bold where a text word of the
// query matches it (every occurrence, overlaps merged). Labels (`@name`)
// match labels, not the title.
function matchRuns(title, query) {
  var text = String(title || "")
  var lower = text.toLowerCase()
  // A few characters change length when lowered ("İ"): then the offsets
  // wouldn't match the title, so nothing is marked.
  if (lower.length !== text.length)
    return text ? [{ text: text, bold: false }] : []
  var marks = []
  searchWords(query).forEach(function (word) {
    if (!word.text)
      return
    for (var at = lower.indexOf(word.text); at >= 0; at = lower.indexOf(word.text, at + word.text.length))
      marks.push([at, at + word.text.length])
  })
  marks.sort(function (a, b) {
    return a[0] - b[0]
  })
  var out = []
  var done = 0
  marks.forEach(function (mark) {
    var start = Math.max(mark[0], done)
    if (mark[1] <= start)
      return
    if (start > done)
      out.push({ text: text.slice(done, start), bold: false })
    out.push({ text: text.slice(start, mark[1]), bold: true })
    done = mark[1]
  })
  if (done < text.length)
    out.push({ text: text.slice(done), bold: false })
  return out
}

// Search: the matches, flat, grouped by project (Inbox first, then the
// rail's order).
function searchRows(model, query, today, options) {
  var matches = searchMatches(model, query, options)
  var byProject = dict()
  matches.forEach(function (task) {
    if (!byProject[task.projectId])
      byProject[task.projectId] = []
    byProject[task.projectId].push(task)
  })
  var order = (model.inboxId ? [model.inboxId] : []).concat(projectTree(model).map(function (entry) {
    return entry.project.id
  }))
  var out = []
  order.forEach(function (id) {
    var list = byProject[id]
    if (!list)
      return
    out.push(header("project:" + id, model.projects[id].name, list.length, { projectRole: colorRole(model.projects[id].color), projectIcon: model.projects[id].icon }))
    projectGroups(model, id, list).forEach(function (group) {
      group.entries.forEach(function (entry) {
        out.push(taskRow(model, { task: entry.task, depth: 0 }, today, "search", options))
      })
    })
  })
  return out
}

// What an empty list says (a catalog key). A truncated snapshot may have
// left tasks out, so then it says that instead of "nothing".
var TRUNCATED_TEXT = "Showing part of your tasks: the account has more than this panel keeps"
var EMPTY_TEXTS = {
  search: "No matching tasks",
  inbox: "Inbox is empty",
  today: "Nothing left for today",
  upcoming: "Nothing planned",
  project: "No tasks"
}
function emptyText(view, truncated) {
  return truncated ? TRUNCATED_TEXT : EMPTY_TEXTS[view] || EMPTY_TEXTS.project
}

// The rail's project rows: {id, name, role, icon, depth, count}.
function railProjects(model, projectCounts) {
  return projectTree(model).map(function (entry) {
    return {
      id: entry.project.id,
      name: entry.project.name,
      role: colorRole(entry.project.color),
      icon: entry.project.icon,
      depth: entry.depth,
      count: (projectCounts && projectCounts[entry.project.id]) || 0
    }
  })
}

// ---- the helper's replies -----------------------------------------------------

// One reply line: the last line of the output, parsed, or null.
function parseReply(text) {
  var lines = String(text || "").trim().split("\n")
  try {
    var reply = JSON.parse(lines[lines.length - 1])
    return reply && typeof reply === "object" && !Array.isArray(reply) ? reply : null
  } catch (e) {
    return null
  }
}

// A helper message: the catalog key and the values for its %1, %2…
function messageParts(message) {
  var parts = String(message || "").split("\u001f")
  return { key: parts[0], values: parts.slice(1) }
}

// The next poll after `failures` failures in a row: the interval doubled
// each time, at most 30 minutes, and never before Todoist's retry_after.
function backoffSeconds(intervalSeconds, failures, retryAfter) {
  var wait = intervalSeconds * Math.pow(2, Math.min(Math.max(failures, 0), 10))
  wait = Math.min(wait, 1800)
  if (retryAfter > 0)
    wait = Math.max(wait, Math.min(retryAfter, 86400))
  return wait
}

// How long Todoist asked to wait, in ms, for a reply that says RATE_LIMITED
// (an error, or an add's warning after the task was made): its retry_after,
// at most a day, else DEFAULT_RETRY_SECONDS. 0 for any other reply.
var DEFAULT_RETRY_SECONDS = 60
function retryDelayMs(reply) {
  if (!reply || (reply.code !== "RATE_LIMITED" && reply.warning_code !== "RATE_LIMITED"))
    return 0
  var seconds = typeof reply.retry_after === "number" && reply.retry_after > 0 ? reply.retry_after : DEFAULT_RETRY_SECONDS
  return Math.min(seconds, 86400) * 1000
}

// Whether a successful reply is a fresh read of Todoist. An add whose
// follow-up sync failed is the cache plus the new task (`stale`): it can't
// confirm what earlier, unanswered changes did.
function freshSnapshot(reply) {
  return !!reply && reply.ok === true && reply.stale !== true
}

// Quick Add confirmed this one task. Its failed follow-up can supply older
// siblings and metadata from disk, so keep everything else from the panel.
function withAddedTask(snapshot, projects, reply) {
  if (!snapshot || !Array.isArray(snapshot.tasks) || !snapshot.user || !reply.user || reply.user.id !== snapshot.user.id || !validId(reply.added) || !Array.isArray(reply.tasks))
    return snapshot
  var added = reply.tasks.find(function (task) { return task && task.id === reply.added })
  if (!added || typeof added.content !== "string" || !validId(added.project_id) || !has(projects, added.project_id))
    return snapshot
  var at = snapshot.tasks.findIndex(function (task) { return task && task.id === added.id })
  // Keep the same 20,000 open-task bound as full reads from the helper.
  if (at < 0 && snapshot.tasks.length >= 20000)
    return snapshot.truncated ? snapshot : Object.assign({}, snapshot, { truncated: true })
  var tasks = snapshot.tasks.slice()
  if (at < 0)
    tasks.push(added)
  else
    tasks[at] = added
  return Object.assign({}, snapshot, { tasks: tasks })
}

// Publish the row and editor lookups together. Each open panel rebuilds
// its list once when a batch changes several kinds of operation.
function operationViews(operations) {
  var views = { struck: dict(), sending: dict(), unconfirmed: dict(), moves: dict(), movesSent: dict(), shownMoves: dict() }
  operations.forEach(function (op, id) {
    if (op.state === "move" || op.state === "moveSent") {
      var moves = op.state === "move" ? views.moves : views.movesSent
      moves[id] = op.day
      views.shownMoves[id] = op.day
    } else
      views[op.state][id] = true
  })
  return views
}

// Milliseconds from `now` to the next local midnight (the Today count
// changes then), at least one second.
function msToMidnight(now) {
  var next = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1)
  return Math.max(1000, next.getTime() - now.getTime())
}

if (typeof module !== "undefined")
  module.exports = {
    WEB, webUrl, validId, validDate, colorRole, priorityRole, ringLook, RING_HOVER, RING_DONE, dayKey, addDays, daysBetween, dueOf, dayKind, plainText,
    has, othersTask, index, treeOrder, counts, rows, railProjects, parseReply, messageParts, backoffSeconds, msToMidnight,
    TRUNCATED_TEXT, EMPTY_TEXTS, emptyText, suggestions, applySuggestion, suggestionTyped, typedAfter, weekDayHeading,
    upcomingGroup, upcomingHeading, trailingDay, UPCOMING_KEYS, detailDate, DETAIL_KEYS, openArgv, DEFAULT_RETRY_SECONDS, retryDelayMs, freshSnapshot, withAddedTask, operationViews,
    MAX_TEXT, quickAddTokens, quickAddRuns, PLACEHOLDER_KEYS, addPlaceholder, dueWords, dayWords, dayRole, weekColumns, shiftedDay, capitalized, dayDate,
    weekEndOf, weekendDay, projectIcon, PROJECT_ICONS, repeatRules, readRule, ruleDates, parseTime, timedDate, searchWords, matchRuns, movedDue, movedDate, stoppedDate, FOLD_BEFORE, FOLD_FROM, BLOCK_MINUTES, timelineRows, timelineAt, MAX_LANES, WHEN_KEYS, todayOverview, listOverview, upcomingOverview, overview, AHEAD_KEYS, aheadText
  }
