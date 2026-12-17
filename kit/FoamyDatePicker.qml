// foamy-kit 0.20.0 93a05c6dadc19d55bc604699520b93f1ef06829fe2ecbc0f1f33bc86eb39043a — do not edit; change foamy-kit and run sync
import QtQuick
import qs.Commons as Commons
import "FoamyCalendar.js" as Calendar

// A date picker dropping from a button inside the popup card: a field for
// a date in words on top, the caller's quick picks under it (Today,
// Tomorrow, … as FoamyMenuItems, each with the weekday it lands on in
// `detail`), then a month (FoamyCalendarGrid). A FoamyMenu underneath
// (`beyondCard`): a popover in the popup's window that may hang past the
// card's edge, so the card never grows; the raised surface, press-outside
// and focus return are the menu's.
//
//   FoamyDatePicker {
//     id: datePicker
//     anchorItem: dateButton
//     todayKey: store.today                         // "yyyy-MM-dd" (FoamyCalendar)
//     selectedKey: task.due ? task.due.day : ""
//     placeholderText: FoamyI18n.t("Type a date")    // "" leaves the field out
//     FoamyMenuItem { text: FoamyI18n.t("Today"); detail: "Mon"; iconName: "calendar"; onTriggered: root.move(store.today) }
//     onDayPicked: function (key) { root.move(key) }
//     onTextSubmitted: function (text) { root.saveWords(text) }
//   }
//   FoamyAction { id: dateButton; onClicked: datePicker.open(task.due ? task.due.string : "") }
//
// open(text) opens it with `text` in the field, selected (typing replaces
// it), and the caret there (with no field, on the selected day), on the
// month of the selected day (else today's). A pick, a day or Enter in the
// field closes it first, then emits; Enter on an empty field does nothing.
// The owner keeps the date: the picker never changes it.
//
// `chips` are buttons under the month (Todoist's Time and Repeat), plain
// objects {key, iconName, text, enabled?, removeTooltip?}. A click (or
// Enter) emits chipActivated(key, chip): the owner opens its own dialog or
// menu hanging from `chip` (a FoamyMenu with `beyondCard`), the picker
// staying open under it; it closes the picker when that is done. With
// `removeTooltip`, an × (or Delete) closes the picker and emits
// chipRemoved(key). focusField(text) gives the field the keys, `text`
// selected (a menu's "Custom…").
//
// Keys: type in the field; ↓ to the quick picks (FoamyMenu keys), ↓ past
// the last to the month; there ←/→/↑/↓ move a day or a week, PgUp/PgDn
// and [ ] a month, t today, Enter/Space pick, ↑ in the first week back to
// the quick picks and ↑ past the first to the field; ↓ in the last week to
// the chips, ↑/↓ between them, Enter/Space edit, Delete/Backspace remove.
// Esc and Tab close.
QtObject {
  id: root

  property Item anchorItem: null
  default property list<QtObject> items
  property string todayKey: ""
  property string selectedKey: ""
  property int weekStart: Qt.locale(FoamyI18n.formatLocale).firstDayOfWeek
  property var locale: Qt.locale(FoamyI18n.formatLocale)
  property string placeholderText: ""
  property int maximumLength: 256
  property bool mirrored: FoamyI18n.rightToLeft
  property var chips: []
  // Days with a dashed outline (FoamyCalendarGrid.ringedKeys): the next
  // dates a repeating date falls on.
  property var ringedKeys: ({})
  readonly property bool opened: menuImpl.opened
  readonly property FoamyMenu menu: menuImpl
  readonly property SafeTextField field: fieldInput
  readonly property FoamyCalendarGrid grid: monthGrid

  signal aboutToOpen
  signal closed
  signal dayPicked(string key)
  signal textSubmitted(string text)
  signal chipRemoved(string key)
  signal chipActivated(string key, Item chip)

  readonly property bool _hasField: placeholderText !== ""
  property int _viewYear: 0
  property int _viewMonth: 0

  function open(text) {
    if (!anchorItem || menuImpl.opened)
      return
    var shown = Calendar.parseKey(selectedKey) || Calendar.parseKey(todayKey)
    var now = new Date()
    _viewYear = shown ? shown.year : now.getFullYear()
    _viewMonth = shown ? shown.month : now.getMonth()
    monthGrid.clearCursor()
    fieldInput.text = text || ""
    menuImpl.open(false)
    if (!menuImpl.opened)
      return
    if (_hasField) {
      fieldInput.focusInput()
      fieldInput.selectAll()
    } else
      monthGrid.enter()
  }
  function close() {
    menuImpl.close()
  }
  function _pickDay(key) {
    menuImpl.close()
    dayPicked(key)
  }
  function _submit() {
    var text = fieldInput.text.trim()
    if (text === "")
      return
    menuImpl.close()
    textSubmitted(text)
  }
  // Keys down from the field: the first quick pick, else the month.
  function _fromField() {
    if (menuImpl.entries.some((entry, i) => menuImpl.selectable(i)))
      menuImpl.focusEntries(-1)
    else
      monthGrid.enter()
  }
  function _chip(i) {
    return chipRepeater.itemAt(i) as DatePickerChip
  }
  // The keys to the first usable chip at or after `from` (-1 back up), else
  // false.
  function _focusChip(from, step) {
    for (let i = from; i >= 0 && i < chipRepeater.count; i += step) {
      const chip = _chip(i)
      if (chip && chip.usable) {
        monthGrid.clearCursor()
        chip.forceActiveFocus()
        menuImpl.revealItem(chip)
        return true
      }
    }
    return false
  }
  function _chipUp(index) {
    if (!_focusChip(index - 1, -1))
      monthGrid.enter()
  }
  function _removeChip(key) {
    menuImpl.close()
    chipRemoved(key)
  }
  function focusField(text) {
    if (!_hasField || !menuImpl.opened)
      return
    fieldInput.text = text
    fieldInput.focusInput()
    fieldInput.selectAll()
    menuImpl.revealItem(fieldInput)
  }
  function _toField() {
    if (!_hasField)
      return
    fieldInput.focusInput()
    menuImpl.revealItem(fieldInput)
  }
  // The keys' day in view (a short screen scrolls the picker), once the
  // month it is in is laid out.
  function _revealCursor() {
    if (monthGrid.cursorByKeys)
      menuImpl.revealItem(monthGrid.cursorCell())
  }
  property Connections _cursorWatch: Connections {
    target: monthGrid
    function onCursorKeyChanged() {
      Qt.callLater(root._revealCursor)
    }
  }

  property FoamyMenu _menu: FoamyMenu {
    id: menuImpl
    anchorItem: root.anchorItem
    items: root.items
    raised: true
    mirrored: root.mirrored
    menuWidth: monthGrid.implicitWidth + FoamyStyle.menuPadding * 2 + FoamyStyle.borderWidth * 2
    // A popover: it may hang past the card's edge; the card never grows.
    beyondCard: true
    keepWhole: true
    header: root._hasField ? head : null
    footer: foot
    onAboutToOpen: root.aboutToOpen()
    onClosed: root.closed()
    onLeftTop: root._toField()
    onLeftBottom: monthGrid.enter()
  }

  property Item _head: Item {
    id: head
    implicitHeight: FoamyStyle.controlHeight + FoamyStyle.menuPadding * 2 + 1
    SafeTextField {
      id: fieldInput
      objectName: "foamyDatePickerField"
      x: FoamyStyle.menuPadding
      y: FoamyStyle.menuPadding
      width: parent.width - FoamyStyle.menuPadding * 2
      height: FoamyStyle.controlHeight
      placeholderText: root.placeholderText
      maximumLength: root.maximumLength
      translate: FoamyI18n.t
      Accessible.name: root.placeholderText
      onAccepted: root._submit()
      onKeyPressed: function (event) {
        if (event.key === Qt.Key_Down) {
          event.accepted = true
          root._fromField()
        } else if (event.key === Qt.Key_Up)
          event.accepted = true
        else if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab) {
          // The field would pass the keys on, behind the open picker.
          event.accepted = true
          root.close()
        }
      }
    }
    Rectangle {
      anchors.bottom: parent.bottom
      width: parent.width
      height: 1
      color: FoamyPalette.divider
    }
  }

  property Item _foot: Item {
    id: foot
    implicitHeight: monthGrid.implicitHeight + FoamyStyle.menuPadding * 2 + 1 + (chipRepeater.count > 0 ? chipColumn.implicitHeight + FoamyStyle.gap : 0)
    Rectangle {
      width: parent.width
      height: 1
      color: FoamyPalette.divider
    }
    FoamyCalendarGrid {
      id: monthGrid
      objectName: "foamyDatePickerGrid"
      x: FoamyStyle.menuPadding
      y: FoamyStyle.menuPadding + 1
      width: parent.width - FoamyStyle.menuPadding * 2
      year: root._viewYear
      month: root._viewMonth
      weekStart: root.weekStart
      locale: root.locale
      todayKey: root.todayKey
      selectedKey: root.selectedKey
      ringedKeys: root.ringedKeys
      keyNavigation: true
      // Up out of the month only to somewhere: a pick or the field.
      exitAtTop: root._hasField || menuImpl.entries.some((entry, i) => menuImpl.selectable(i))
      exitAtBottom: root.chips.some(chip => chip.enabled !== false)
      onMonthRequested: function (year, month) {
        root._viewYear = year
        root._viewMonth = month
      }
      onDayActivated: function (key) {
        root._pickDay(key)
      }
      onLeftBottom: root._focusChip(0, 1)
      onLeftTop: {
        monthGrid.clearCursor()
        if (menuImpl.entries.some((entry, i) => menuImpl.selectable(i)))
          menuImpl.focusEntries(1)
        else
          root._toField()
      }
    }
    Column {
      id: chipColumn
      x: FoamyStyle.menuPadding
      y: monthGrid.y + monthGrid.height + FoamyStyle.gap
      width: parent.width - FoamyStyle.menuPadding * 2
      spacing: FoamyStyle.gapSmall
      Repeater {
        id: chipRepeater
        model: root.chips
        DatePickerChip {
          width: parent ? parent.width : 0
        }
        onItemAdded: function (index, item) {
          (item as DatePickerChip).picker = root
        }
      }
    }
  }

  // One chip: its icon and text centred, an × at its end.
  component DatePickerChip: FocusScope {
    id: chip
    required property var modelData
    required property int index
    // The FoamyDatePicker (an inline component can't see its ids).
    property var picker: null
    readonly property bool usable: modelData.enabled !== false
    readonly property bool removable: usable && !!modelData.removeTooltip
    function activate() {
      if (usable)
        picker.chipActivated(modelData.key, chip)
    }
    objectName: "foamyDatePickerChip"
    height: FoamyStyle.controlHeight
    opacity: usable ? 1 : FoamyStyle.disabledOpacity
    Accessible.role: Accessible.Button
    Accessible.name: String(modelData.text || "")
    Accessible.onPressAction: activate()
    Keys.onPressed: function (event) {
      event.accepted = true
      if (event.key === Qt.Key_Up || event.key === Qt.Key_K)
        chip.picker._chipUp(chip.index)
      else if (event.key === Qt.Key_Down || event.key === Qt.Key_J)
        chip.picker._focusChip(chip.index + 1, 1)
      else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space)
        chip.activate()
      else if ((event.key === Qt.Key_Delete || event.key === Qt.Key_Backspace) && chip.removable)
        chip.picker._removeChip(chip.modelData.key)
      else
        event.accepted = false
    }
    Rectangle {
      anchors.fill: parent
      radius: FoamyStyle.radius
      color: chipMouse.containsMouse && chip.usable ? FoamyPalette.hoverFill : "transparent"
      border.width: FoamyStyle.borderWidth
      border.color: chip.activeFocus ? Commons.Color.accent : FoamyPalette.border
    }
    MouseArea {
      id: chipMouse
      anchors.fill: parent
      hoverEnabled: true
      enabled: chip.usable
      cursorShape: Qt.PointingHandCursor
      onClicked: chip.activate()
    }
    Row {
      anchors.centerIn: parent
      spacing: FoamyStyle.gap
      FoamyIcon {
        name: chip.modelData.iconName || "calendar"
        width: FoamyStyle.iconSize
        height: width
        anchors.verticalCenter: parent.verticalCenter
        color: FoamyPalette.text
        Accessible.ignored: true
      }
      Text {
        width: Math.min(implicitWidth, chip.width - FoamyStyle.iconSize - FoamyStyle.gap - (FoamyStyle.actionSize + FoamyStyle.gapSmall) * 2)
        anchors.verticalCenter: parent.verticalCenter
        text: String(chip.modelData.text || "")
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: FoamyPalette.text
        font.family: FoamyStyle.fontFamily
        font.pixelSize: FoamyStyle.font.body
        font.weight: Font.DemiBold
        Accessible.ignored: true
      }
    }
    FoamyAction {
      objectName: "foamyDatePickerChipRemove"
      visible: chip.removable
      anchors.right: parent.right
      anchors.rightMargin: FoamyStyle.gapSmall
      anchors.verticalCenter: parent.verticalCenter
      iconName: "x"
      foreground: FoamyPalette.secondaryText
      tooltipText: chip.modelData.removeTooltip || ""
      onClicked: chip.picker._removeChip(chip.modelData.key)
    }
  }
}
