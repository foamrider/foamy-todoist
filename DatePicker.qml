import QtQuick
import qs.Commons as Commons
import "kit"
import "Model.js" as Model

// A task's Date or Deadline picker (the kit's FoamyDatePicker): a field
// for a date, the quick picks with the weekday they land on, then the
// month. `day` is the task's day as it stands ("" none): its pick is
// checked and its month opens. A quick pick or a day emits chosen(day)
// ("" for No date); the field emits textSubmitted(text). Date reads
// Todoist's words ("fri 9am", "every monday"); Deadline takes YYYY-MM-DD
// and has no This weekend. A `repeating` task's picks and days move one
// occurrence (its rule stays: TodoStore.move); the next dates its rule
// gives have a dashed ring.
//
// Under the month, for a task with a date: the Time chip (its `time`, else
// "Time") opens a dialog to type a time, Update: timeChosen("HH:MM"); its ×
// removes it, timeChosen(""); dimmed for a repeating task (the time is in
// its rule). The Repeat chip (the `rule` of a repeating task, else
// "Repeat") opens Todoist's presets, ruleChosen(English rule,
// Model.repeatRules), Custom… (the field, to type one) and, repeating,
// Remove; its × too stops it repeating on the date it has,
// repeatStopped().
FoamyDatePicker {
  id: root

  property bool deadline: false
  property bool repeating: false
  // A change of this task's date is on its way: the chips wait for it (they
  // build on the date it will have).
  property bool busy: false
  // A date fixed to a time zone ("…Z"): the Repeat presets, words in the
  // local time, would make it floating; Custom… stays.
  property bool fixedZone: false
  // The task's time ("HH:MM", "" none) and, repeating, its rule in words.
  property string time: ""
  property string rule: ""
  property string day: ""
  property string today: ""
  readonly property string tomorrow: today === "" ? "" : Model.addDays(today, 1)
  readonly property string weekend: today === "" ? "" : Model.weekendDay(today)
  readonly property string nextWeek: today === "" ? "" : Model.addDays(Model.weekEndOf(today, weekStart), 1)

  signal chosen(string day)
  signal timeChosen(string time)
  signal ruleChosen(string rule)
  signal repeatStopped

  function detail(key, pattern) {
    return key === "" ? "" : Model.dayDate(key).toLocaleDateString(locale, pattern)
  }

  todayKey: today
  selectedKey: day
  // A repeating task's next dates, to the end of the shown weeks, read from
  // its rule (Model.ruleDates; none for a rule it can't read).
  ringedKeys: {
    var out = {}
    if (!repeating || day === "")
      return out
    var weeks = grid.weeks
    Model.ruleDates(rule, day, weeks[0].days[0].key, weeks[weeks.length - 1].days[6].key).forEach(function (key) {
      out[key] = true
    })
    return out
  }
  placeholderText: deadline ? "YYYY-MM-DD" : FoamyI18n.t("Type a date")
  maximumLength: deadline ? 10 : 256
  onDayPicked: function (key) {
    root.chosen(key)
  }
  chips: {
    if (deadline || day === "")
      return []
    var out = [
      {
        key: "time",
        iconName: "clock",
        text: time !== "" ? time : FoamyI18n.t("Time"),
        enabled: !repeating && !busy,
        removeTooltip: time !== "" ? FoamyI18n.t("Remove time") : ""
      }
    ]
    out.push({
      key: "repeat",
      iconName: "repeat",
      text: repeating ? rule : FoamyI18n.t("Repeat"),
      enabled: !busy,
      removeTooltip: repeating ? FoamyI18n.t("Stop repeating") : ""
    })
    return out
  }
  onChipActivated: function (key, chip) {
    if (key === "time") {
      timeInput.text = root.time
      timeError.text = ""
      timeDialog.anchorItem = chip
      timeDialog.open(false)
      timeInput.focusInput()
      timeInput.selectAll()
    } else if (key === "repeat") {
      repeatMenu.anchorItem = chip
      repeatMenu.open(true)
    }
  }
  // The time dialog's Update: a time closes it and the picker, else why.
  function applyTime() {
    var parsed = Model.parseTime(timeInput.text)
    if (parsed === null) {
      timeError.text = FoamyI18n.t("Enter a time as HH:MM.")
      return
    }
    timeDialog.close()
    root.close()
    root.timeChosen(parsed)
  }
  function pickRule(rule) {
    root.close()
    root.ruleChosen(rule)
  }
  readonly property var rules: day === "" ? null : Model.repeatRules(day, time)
  readonly property date dayDate: day === "" ? new Date() : Model.dayDate(day)

  property FoamyMenu _timeDialog: FoamyMenu {
    id: timeDialog
    beyondCard: true
    raised: true
    keepWhole: true
    menuWidth: FoamyStyle.menuWidth + FoamyStyle.gapLarge * 4
    header: timeForm
  }
  property Item _timeForm: Item {
    id: timeForm
    implicitHeight: timeColumn.implicitHeight + FoamyStyle.menuPadding * 2
    Column {
      id: timeColumn
      x: FoamyStyle.menuPadding * 2
      y: FoamyStyle.menuPadding
      width: parent.width - FoamyStyle.menuPadding * 4
      spacing: FoamyStyle.gap
      Row {
        width: parent.width
        spacing: FoamyStyle.gapLarge
        PlainText {
          id: timeLabel
          anchors.verticalCenter: parent.verticalCenter
          text: FoamyI18n.t("Time")
          wrapMode: Text.NoWrap
          font.weight: Font.DemiBold
        }
        SafeTextField {
          id: timeInput
          objectName: "timeInput"
          width: parent.width - timeLabel.width - parent.spacing
          height: FoamyStyle.controlHeight
          placeholderText: FoamyI18n.t("HH:MM")
          maximumLength: 5
          translate: FoamyI18n.t
          Accessible.name: FoamyI18n.t("Time")
          onTextEdited: timeError.text = ""
          onAccepted: root.applyTime()
          // Tab would pass the keys on, behind the open dialog.
          onKeyPressed: function (event) {
            if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab) {
              event.accepted = true
              timeDialog.close()
            }
          }
        }
      }
      PlainText {
        id: timeError
        objectName: "timeError"
        visible: text !== ""
        width: parent.width
        wrapMode: Text.Wrap
        font.pixelSize: FoamyStyle.font.bodySmall
        color: FoamyPalette.onSurface(FoamyPalette.error, FoamyPalette.raisedMenuFill)
      }
      Rectangle {
        width: parent.width
        height: 1
        color: FoamyPalette.divider
      }
      Row {
        anchors.right: parent.right
        spacing: FoamyStyle.gap
        FoamyButton {
          objectName: "timeCancel"
          text: FoamyI18n.t("Cancel")
          onClicked: timeDialog.close()
        }
        FoamyButton {
          objectName: "timeUpdate"
          text: FoamyI18n.t("Update")
          kind: "primary"
          onClicked: root.applyTime()
        }
      }
    }
  }

  // Todoist's presets for the task's day and time, Custom… and Remove.
  property FoamyMenu _repeatMenu: FoamyMenu {
    id: repeatMenu
    beyondCard: true
    raised: true
    keepWhole: true
    menuWidth: FoamyStyle.menuWidth + FoamyStyle.gapLarge * 4
    FoamyMenuItem {
      objectName: "repeatDaily"
      visible: !root.fixedZone
      text: FoamyI18n.t("Every day")
      iconName: "repeat"
      onTriggered: root.pickRule(root.rules.daily)
    }
    FoamyMenuItem {
      objectName: "repeatWeekly"
      visible: !root.fixedZone
      text: FoamyI18n.t("Every week on %1", [root.locale.dayName(root.dayDate.getDay(), Locale.LongFormat)])
      iconName: "repeat"
      onTriggered: root.pickRule(root.rules.weekly)
    }
    FoamyMenuItem {
      objectName: "repeatWeekdays"
      visible: !root.fixedZone
      text: FoamyI18n.t("Every weekday (Mon–Fri)")
      iconName: "repeat"
      onTriggered: root.pickRule(root.rules.weekdays)
    }
    FoamyMenuItem {
      objectName: "repeatMonthly"
      visible: !root.fixedZone
      text: FoamyI18n.t("Every month on day %1", [FoamyI18n.number(root.dayDate.getDate())])
      iconName: "repeat"
      onTriggered: root.pickRule(root.rules.monthly)
    }
    FoamyMenuItem {
      objectName: "repeatYearly"
      visible: !root.fixedZone
      text: FoamyI18n.t("Every year on %1", [root.dayDate.toLocaleDateString(root.locale, FoamyI18n.t("d MMMM"))])
      iconName: "repeat"
      onTriggered: root.pickRule(root.rules.yearly)
    }
    FoamyMenuItem {
      objectName: "repeatCustom"
      text: FoamyI18n.t("Custom…")
      iconName: "keyboard"
      onTriggered: root.focusField(root.repeating ? root.rule : "")
    }
    FoamyMenuItem {
      separator: true
      visible: root.repeating
    }
    FoamyMenuItem {
      objectName: "repeatRemove"
      visible: root.repeating
      text: FoamyI18n.t("Remove")
      iconName: "trash"
      destructive: true
      onTriggered: {
        root.close()
        root.repeatStopped()
      }
    }
  }
  onChipRemoved: function (key) {
    if (key === "time")
      root.timeChosen("")
    else if (key === "repeat")
      root.repeatStopped()
  }

  FoamyMenuItem {
    objectName: "pickToday"
    text: FoamyI18n.t("Today")
    detail: root.detail(root.today, "ddd")
    iconName: "calendar"
    iconColor: FoamyPalette.onSurface(FoamyPalette.success, FoamyPalette.raisedMenuFill)
    checked: root.day === root.today
    onTriggered: root.chosen(root.today)
  }
  FoamyMenuItem {
    objectName: "pickTomorrow"
    text: FoamyI18n.t("Tomorrow")
    detail: root.detail(root.tomorrow, "ddd")
    iconName: "sun"
    iconColor: FoamyPalette.onSurface(FoamyPalette.warning, FoamyPalette.raisedMenuFill)
    checked: root.day === root.tomorrow
    onTriggered: root.chosen(root.tomorrow)
  }
  FoamyMenuItem {
    objectName: "pickWeekend"
    visible: !root.deadline && root.weekend !== ""
    text: FoamyI18n.t("This weekend")
    detail: root.detail(root.weekend, "ddd")
    iconName: "sofa"
    iconColor: FoamyPalette.onSurface(FoamyPalette.info, FoamyPalette.raisedMenuFill)
    checked: root.day === root.weekend
    onTriggered: root.chosen(root.weekend)
  }
  FoamyMenuItem {
    objectName: "pickNextWeek"
    text: FoamyI18n.t("Next week")
    detail: root.detail(root.nextWeek, "ddd d MMM")
    iconName: "calendar-range"
    iconColor: FoamyPalette.onSurface(Commons.Color.accent, FoamyPalette.raisedMenuFill)
    checked: root.day === root.nextWeek
    onTriggered: root.chosen(root.nextWeek)
  }
  FoamyMenuItem {
    objectName: "pickNone"
    text: root.deadline ? FoamyI18n.t("No deadline") : FoamyI18n.t("No date")
    iconName: "x"
    checked: root.day === ""
    onTriggered: root.chosen("")
  }
}
