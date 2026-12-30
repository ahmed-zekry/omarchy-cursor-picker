import QtQuick
import QtQuick.Layouts
import qs.Commons as Commons
import qs.Ui as Ui
import "BrowserModel.js" as BrowserModel

Rectangle {
    id: root
    property bool busy: false
    property bool downloading: false
    property bool preferenceBusy: false
    property bool importing: false
    property var archives: []
    property string importFolder: ""
    property int importIndex: 0
    property string noticeMessage: ""
    property var settingsFile: null
    readonly property bool removableChoice: !editingTarget && !!choice && choice.imported === true && choice.removable === true
    property var trial: null
    property string noticeKey: ""
    readonly property string trialThumbnail: trial ? ((rows.find(row => row.key === trial.key) || {}).images || [])[0] || "" : ""
    property var progress: ({stage:"", finished:0, total:0, label:""})
    property var preferences: ({layout:"grid", favorites:[], recent:[], sizes:{}, autoSwitch:false, associations:{}})
    property var desktopTheme: ({current:"", mode:"", themes:[]})
    property bool associationFromSize: false
    property var editingTarget: null
    readonly property var saveTarget: page === "associations" && associationFromSize ? associationView.target
        : page === "size" && choice && choice.status !== "download" ? editingTarget : null
    property var savedAssignment: null
    property string matchFamily: "Tint"
    property bool matchLeft: false
    property int matchSize: 24
    property string matchFrom: "list"
    readonly property var matchSizes: [16,20,24,28,32,36,40,48,56,64,72,96]
    readonly property var matchPlan: BrowserModel.matchPlan(rows, desktopTheme.themes || [], preferences.associations || ({}), matchFamily, matchLeft, matchSize)
    readonly property string matchSample: BrowserModel.matchCursor(rows, matchFamily, desktopTheme.current || "", false) ? desktopTheme.current : "tokyo-night"
    property string filter: "all"
    property string family: ""
    property string hand: "all"
    property int selectionIndex: 0
    readonly property bool gridMode: preferences.layout === "grid"
    readonly property int columns: grid.width < Commons.Style.space(550) ? 2 : 3
    readonly property bool familyHasLeft: !!family && rows.some(row => row.family === family && row.leftHanded)
    readonly property var activeView: gridMode ? grid : list
    property string errorKey: ""
    property var rows: []
    property bool canRestore: false
    property bool complete: false
    property int currentSize: 24
    property string page: "list"
    property var choice: null
    property int sizeIndex: 0
    property var sizes: []
    readonly property int pixels: sizes[sizeIndex] || currentSize
    readonly property var matches: BrowserModel.visibleRows(rows, preferences, filter, search.text, family, hand)
    onMatchesChanged: {
        selectionIndex = Math.max(0, Math.min(selectionIndex, matches.length - 1))
        Qt.callLater(positionSelection)
    }
    readonly property color ink: Commons.Color.menu.text
    readonly property color accent: Commons.Color.accent
    readonly property color selected: Qt.alpha(accent, 0.16)
    readonly property color faint: Qt.alpha(ink, 0.09)
    readonly property int pad: Commons.Style.space(20)
    readonly property int gap: Commons.Style.space(10)
    readonly property int rowHeight: Math.max(Commons.Style.space(48), Commons.Style.font.body * 3)
    readonly property int miniRadius: Math.min(Commons.Style.cornerRadius, gap)
    signal execute(var args)
    signal dismiss()
    signal finished(string message)

    implicitWidth: page === "associations" ? Commons.Style.space(700) : page === "match" ? Commons.Style.space(640) : page === "list" ? Math.max(Commons.Style.space(gridMode ? 760 : 650), Commons.Style.font.body * 45)
                                  : Math.max(Commons.Style.space(552), Commons.Style.font.body * 37)
    implicitHeight: page === "associations" ? Commons.Style.space(640) : page === "list" ? Commons.Style.space(gridMode ? 680 : 630)
                    : page === "match" ? Commons.Style.space(540)
                    : page === "size" || page === "import" ? Commons.Style.space(506) : Commons.Style.space(250)
    color: Commons.Color.menu.background
    border.width: Math.max(1, Commons.Style.space(2))
    border.color: Commons.Color.menu.border
    radius: Commons.Style.cornerRadius
    clip: true
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

    function number(value) { return Commons.I18n.formatNumber(value) }
    function reset() {
        page = "list"
        associationFromSize = false
        editingTarget = null
        savedAssignment = null
        search.clear()
        errorKey = ""
        noticeKey = ""
        choice = null
        selectionIndex = 0
        archives = []
        importIndex = 0
        importPath.clear()
    }
    function focusPage() {
        if (page === "list") search.forceActiveFocus()
        else if (page === "import") importPath.forceActiveFocus()
        else keys.forceActiveFocus()
    }
    function go(next) {
        errorKey = ""
        noticeKey = ""
        page = next
        Qt.callLater(focusPage)
    }
    function back() {
        if (preferenceBusy) return
        if (busy) { dismiss(); return }
        if (trial) { revertTrial(); return }
        if ((page === "download" || page === "remove") && choice) go("size")
        else if (page === "settings-import") go("import")
        else if (page === "associations" && associationFromSize) go("size")
        else if (page === "match" && matchFrom === "associations") openAssociations(false)
        else if (page !== "list") go("list")
        else if (search.text) search.clear()
        else if (family) leaveFamily()
        else if (editingTarget) openAssociations(false)
        else dismiss()
    }
    function select(row) {
        if (!row || busy || preferenceBusy) return
        if (row.variants) {
            family = row.family
            hand = "all"
            selectionIndex = 0
            focusPage()
            return
        }
        showSizes(row)
    }
    function showSizes(row) {
        choice = row
        let options = [16,20,24,28,32,36,40,48,56,64,72,96]
        const savedSize = Object.prototype.hasOwnProperty.call(preferences.sizes, row.key) ? preferences.sizes[row.key] : 0
        let preferred = row.current || !Number.isInteger(savedSize) || savedSize < 1 || savedSize > 256 ? currentSize : savedSize
        const assignment = editingTarget && preferences.associations[editingTarget.key]
        if (assignment && assignment.theme === row.key) preferred = assignment.size
        if (!options.includes(preferred) && preferred > 0 && preferred <= 256)
            options = options.concat([preferred]).sort((a,b) => a-b)
        sizes = options
        sizeIndex = options.indexOf(preferred)
        if (sizeIndex < 0) sizeIndex = 0
        go("size")
    }
    function accept() {
        if (busy || preferenceBusy) return
        errorKey = ""
        if (saveTarget) saveAssignment(false)
        else if (page === "list") select(matches[selectionIndex])
        else if (page === "size") {
            if (choice.status === "download") go("download")
            else execute(["apply", choice.key, String(pixels)])
        }
        else if (page === "download") execute(["download", choice.key])
        else if (page === "import") importSelected()
        else if (page === "match") {
            if (matchPlan.themes) execute(["match-family", matchFamily, String(matchSize), matchLeft ? "left" : "right"])
        }
        else if (page === "remove") { if (choice) execute(["remove", choice.key]) }
        else if (page === "settings-import") { if (settingsFile) execute(["settings-import", settingsFile.path]) }
        else execute([page])
    }
    function openImport() {
        if (!busy && !preferenceBusy) execute(["import-list"])
    }
    // A typed path takes precedence over the highlighted archive.
    function importSelected() {
        const typed = importPath.text.trim()
        const archive = archives[importIndex]
        const path = typed || (archive ? archive.path : "")
        if (!path || busy || preferenceBusy) return
        if (typed ? /\.json$/i.test(typed) : archive.kind === "settings") {
            settingsFile = typed ? {path: typed, name: typed.split("/").pop()} : archive
            go("settings-import")
        } else execute([/^https:\/\//i.test(path) ? "import-url" : "import", path])
    }
    function exportSettings() {
        if (!busy && !preferenceBusy) execute(["settings-export"])
    }
    function finishImport(result) {
        const count = result.imported.length
        if (!count) { errorKey = "importNone"; return }
        const row = count === 1 ? rows.find(item => item.key === result.imported[0]) : null
        if (row) showSizes(row)
        else { setFilter("installed"); go("list") }
        const skipped = result.skipped.length
        noticeMessage = (row ? strings.t("importedOne").arg(displayLabel(row))
                             : strings.tn("importedMany", count).arg(number(count)))
            + (skipped ? " " + strings.tn("importSkipped", skipped).arg(number(skipped)) : "")
        noticeKey = "import"
    }
    function openAssociations(fromSize) {
        editingTarget = null
        associationFromSize = fromSize
        go("associations")
        associationView.reset()
    }
    function pretty(slug) {
        return slug.split(/[-_]/).map(part => part.charAt(0).toUpperCase() + part.slice(1)).join(" ")
    }
    function matchLabel() { return matchLeft ? strings.t("leftTheme").arg(matchFamily) : matchFamily }
    function openMatch(name) {
        matchFrom = page === "associations" ? "associations" : "list"
        matchFamily = BrowserModel.matchFamilyNames().includes(name) ? name : "Tint"
        matchLeft = rows.some(row => row.current && row.leftHanded)
        matchSize = matchSizes.includes(currentSize) ? currentSize : 24
        go("match")
    }
    function stepMatchFamily(delta) {
        const names = BrowserModel.matchFamilyNames()
        matchFamily = names[(names.indexOf(matchFamily) + delta + names.length) % names.length]
    }
    function stepMatchSize(delta) {
        matchSize = matchSizes[Math.max(0, Math.min(matchSizes.length - 1, matchSizes.indexOf(matchSize) + delta))]
    }
    // What the match will do, stated before anything is downloaded or changed.
    function matchLines() {
        const plan = matchPlan
        if (!plan.themes) return [strings.t("matchAllNone").arg(matchLabel())]
        const lines = [strings.tn("matchAllCount", plan.themes).arg(number(plan.themes)).arg(matchLabel()).arg(number(matchSize))]
        lines.push(plan.downloads ? strings.tn("matchAllDownloads", plan.downloads).arg(number(plan.downloads)).arg(number(plan.megabytes))
            : strings.t("matchAllReady"))
        if (plan.replaced) lines.push(strings.tn("matchAllReplaced", plan.replaced).arg(number(plan.replaced)))
        if (plan.unmatched.length > 4) lines.push(strings.tn("matchAllUnmatchedMany", plan.unmatched.length).arg(number(plan.unmatched.length)))
        else if (plan.unmatched.length) lines.push(strings.t("matchAllUnmatched").arg(plan.unmatched.map(pretty).join(", ")))
        const now = BrowserModel.matchCursor(rows, matchFamily, desktopTheme.current || "", matchLeft)
        lines.push(strings.t(preferences.autoSwitch ? "matchAllSwitchOn" : "matchAllSwitch")
            + (now ? " " + strings.t("matchAllNow").arg(pretty(desktopTheme.current)) : ""))
        return lines
    }
    function chooseTarget(entry) {
        editingTarget = entry
        search.clear()
        setFilter("all")
        go("list")
    }
    function saveAssignment(enable) {
        if (busy || preferenceBusy || !saveTarget || !choice) return
        savedAssignment = {target:saveTarget.label, name:displayLabel(choice), size:pixels, key:saveTarget.key}
        const args = ["association-save", saveTarget.key, choice.key, String(pixels)]
        if (enable) args.push("enable")
        execute(args)
    }
    function noticeText() {
        if (!noticeKey) return ""
        if (noticeKey === "import") return noticeMessage
        if (noticeKey === "matchApplied" || noticeKey === "matchNext" || noticeKey === "matchFallbackNext")
            return strings.t(noticeKey).arg(savedAssignment.target).arg(savedAssignment.name).arg(number(savedAssignment.size))
        return strings.t(noticeKey)
    }
    function tryCursor() {
        if (busy || preferenceBusy || !choice || choice.status === "download") return
        execute(["trial-start", choice.key, String(pixels)])
    }
    function keepTrial() {
        if (trial && !busy) execute(["trial-keep", trial.token])
    }
    function revertTrial() {
        if (trial && !busy) execute(["trial-revert", trial.token])
    }
    function finishTrial(message) {
        trial = null
        go(choice ? "size" : "list")
        noticeKey = message
    }
    function receive(op, result) {
        if (result.error) { errorKey = result.legacyStartup ? "legacyStartup" : op === "import" ? "importError" : op === "import-url" ? "importUrlError" : op === "settings-import" ? "settingsError" : "error"; return }
        if (op === "settings-export") {
            noticeMessage = strings.t("settingsExported").arg(result.path)
            noticeKey = "import"
            return
        }
        if (op === "import-list") {
            archives = result.archives
            importFolder = result.folder
            importIndex = 0
            importPath.clear()
            go("import")
            return
        }
        if (op === "trial-start") {
            trial = result.trial
            go("trial")
            return
        }
        if (op === "trial-keep") {
            if (result.trialExpired) { finishTrial("trialExpired"); return }
            const previousTrial = trial
            trial = null
            finished(strings.t("applied").arg(displayLabel(previousTrial)).arg(number(result.size)))
            return
        }
        if (op === "trial-revert") { finishTrial("trialReverted"); return }
        if (result.preferences) preferences = result.preferences
        if (result.desktopTheme) desktopTheme = result.desktopTheme
        if (op.startsWith("association-") || op === "auto-switch") {
            if (op === "association-save") {
                openAssociations(false)
                associationView.highlightTarget(savedAssignment.key)
                noticeKey = result.applyFailed ? "matchApplyFailed"
                    : result.applied ? "matchApplied" : !preferences.autoSwitch ? "matchSavedOff"
                    : savedAssignment.key.startsWith("mode:") ? "matchFallbackNext" : "matchNext"
                if (result.applied) {
                    rows = result.rows
                    currentSize = result.size
                    canRestore = result.canRestore
                }
            } else noticeKey = op === "association-remove" ? "matchRemoved" : "matchSwitchUpdated"
            return
        }
        if (op === "favorite" || op === "layout") {
            Qt.callLater(positionSelection)
            return
        }
        if (op === "apply" || op === "restore") {
            finished(op === "restore" ? strings.t("restored")
                : strings.t("applied").arg(displayLabel(choice)).arg(number(pixels)))
            return
        }
        rows = result.rows
        currentSize = result.size
        complete = result.complete
        canRestore = result.canRestore
        if (result.trial) { trial = result.trial; go("trial"); return }
        if (op === "match-family") {
            const done = result.matched
            // Nothing could be downloaded: stay on the page so the choice can be retried.
            if (!done.themes) { errorKey = "failed"; return }
            openAssociations(false)
            noticeMessage = strings.tn("matchAllDone", done.themes).arg(number(done.themes)).arg(matchLabel()).arg(number(matchSize))
            noticeKey = done.applyFailed ? "matchApplyFailed" : "import"
            if (result.failed.length) errorKey = "failed"
            return
        }
        if (op === "import" || op === "import-url") { finishImport(result); return }
        if (op === "settings-import") {
            go("list")
            noticeMessage = strings.t("settingsImported")
            noticeKey = "import"
            return
        }
        if (op === "remove") {
            const label = displayLabel(choice)
            choice = null
            go("list")
            noticeMessage = strings.t("removed").arg(label)
            noticeKey = "import"
            return
        }
        if (op === "download" && choice) {
            const updated = rows.find(row => row.key === choice.key)
            if (updated) choice = updated
            go("size")
            if (result.failed.length || !updated || updated.status === "download") errorKey = "failed"
            return
        }
        go("list")
        if (result.failed.length) errorKey = "failed"
        if (op === "list") selectionIndex = 0
    }
    function positionSelection() {
        if (page === "list" && matches.length > 0)
            activeView.positionViewAtIndex(selectionIndex, gridMode ? GridView.Contain : ListView.Contain)
    }

    function move(delta) {
        if (!matches.length) return
        selectionIndex = Math.max(0, Math.min(matches.length - 1, selectionIndex + delta))
        positionSelection()
    }

    function setFilter(next) {
        filter = next
        family = ""
        hand = "all"
        selectionIndex = 0
        Qt.callLater(focusPage)
    }

    function leaveFamily() {
        family = ""
        hand = "all"
        selectionIndex = 0
        Qt.callLater(focusPage)
    }

    function setHand(next) {
        hand = next
        selectionIndex = 0
        Qt.callLater(focusPage)
    }

    function toggleLayout() {
        if (!busy && !preferenceBusy) execute(["layout", gridMode ? "list" : "grid"])
    }

    function toggleFavorite(row) {
        if (row && !row.variants && !busy && !preferenceBusy) execute(["favorite", row.key])
    }

    function displayLabel(row) {
        if (!row) return ""
        return row.leftHanded ? strings.t("leftTheme").arg(row.label) : row.label
    }

    function statusText(row) {
        if (row.variants) {
            const count = strings.tn("variants", row.variants).arg(number(row.variants))
            return row.current ? strings.t("activeCount").arg(count)
                : row.groupStatus ? strings.t("variantStatus").arg(count).arg(strings.t(row.groupStatus)) : count
        }
        if (row.current) return row.leftHanded ? strings.t("activeLeft") : "✓ " + strings.t("active")
        const status = strings.t(row.imported ? "imported" : row.status)
        return row.leftHanded ? strings.t("leftStatus").arg(status) : status
    }

    function navigate(event) {
        const key = Commons.Util.readingKey(event)
        if (key === Qt.Key_Escape) back()
        else if (busy || preferenceBusy) return
        else if (page === "associations") { associationView.navigate(event); return }
        else if (key === Qt.Key_Enter || key === Qt.Key_Return) accept()
        else if (page === "list") {
            if (key === Qt.Key_Up) move(gridMode ? -columns : -1)
            else if (key === Qt.Key_Down) move(gridMode ? columns : 1)
            else if (gridMode && key === Qt.Key_Left) move(-1)
            else if (gridMode && key === Qt.Key_Right) move(1)
            else if (key === Qt.Key_PageUp) move(gridMode ? -columns * 3 : -8)
            else if (key === Qt.Key_PageDown) move(gridMode ? columns * 3 : 8)
            else if (event.modifiers & Qt.ControlModifier && key >= Qt.Key_1 && key <= Qt.Key_5)
                setFilter(["all", "installed", "favorites", "recent", "discover"][key - Qt.Key_1])
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_H && familyHasLeft)
                setHand(hand === "all" ? "left" : hand === "left" ? "right" : "all")
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_G) toggleLayout()
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_B) toggleFavorite(matches[selectionIndex])
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_R && !editingTarget && canRestore) go("restore")
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_D && !editingTarget && !complete) go("download-all")
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_I && !editingTarget) openImport()
            else return
        } else if (page === "size") {
            if (key === Qt.Key_Delete && removableChoice) { go("remove"); event.accepted = true; return }
            let delta = 0
            if (key === Qt.Key_Left) delta = -1
            else if (key === Qt.Key_Right) delta = 1
            else if (key === Qt.Key_Up) delta = -4
            else if (key === Qt.Key_Down) delta = 4
            else return
            sizeIndex = Math.max(0, Math.min(sizes.length - 1, sizeIndex + delta))
        } else if (page === "match") {
            if (key === Qt.Key_Left) stepMatchFamily(Commons.I18n.rightToLeft ? 1 : -1)
            else if (key === Qt.Key_Right) stepMatchFamily(Commons.I18n.rightToLeft ? -1 : 1)
            else if (key === Qt.Key_Up) stepMatchSize(1)
            else if (key === Qt.Key_Down) stepMatchSize(-1)
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_H) matchLeft = !matchLeft
            else return
        } else if (page === "import") {
            if (key !== Qt.Key_Up && key !== Qt.Key_Down) return
            importIndex = Math.max(0, Math.min(archives.length - 1, importIndex + (key === Qt.Key_Up ? -1 : 1)))
            archiveList.positionViewAtIndex(importIndex, ListView.Contain)
        } else return
        event.accepted = true
    }

    component Label: Text {
        color: root.ink
        textFormat: Text.PlainText
        font.family: Commons.Style.font.menuFamily
        font.pixelSize: Commons.Style.font.body
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    component Action: Ui.Button {
        foreground: root.ink
        bordered: true
        enabled: !root.busy && !root.preferenceBusy
    }

    MouseArea { anchors.fill: parent }
    Item {
        id: keys
        Keys.onPressed: event => root.navigate(event)
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: root.pad
        spacing: root.gap
        RowLayout {
            spacing: root.gap
            Label {
                text: "󰇀"
                color: root.accent
                font.pixelSize: Commons.Style.font.display
            }
            Label {
                Layout.fillWidth: true
                font.bold: true
                font.pixelSize: Commons.Style.font.heading
                text: root.page === "associations" ? strings.t("matchTitle")
                    : root.page === "match" ? strings.t("matchAllTitle")
                    : root.page === "import" ? strings.t("importTitle")
                    : root.editingTarget ? strings.t("matchCursorFor").arg(root.editingTarget.label) : strings.t("title")
            }
            Label {
                visible: root.page === "list"
                text: strings.tn("results", root.matches.length).arg(root.number(root.matches.length))
                opacity: 0.65
            }
            Action {
                visible: root.page === "list" && !root.editingTarget
                focusable: true
                Keys.onEscapePressed: root.back()
                text: strings.t("matchTitle")
                tooltipText: strings.t("matchTooltip")
                onClicked: root.openAssociations(false)
            }
            Action {
                visible: root.page === "list"
                text: strings.t(root.gridMode ? "listView" : "gridView")
                tooltipText: strings.t(root.gridMode ? "showList" : "showGrid")
                enabled: !root.busy && !root.preferenceBusy
                onClicked: root.toggleLayout()
            }
            Ui.Button {
                iconText: "󰅖"
                tooltipText: strings.t("close")
                onClicked: root.dismiss()
            }
        }
        Rectangle {
            visible: root.page === "list"
            Layout.fillWidth: true
            Layout.preferredHeight: Commons.Style.space(40)
            color: root.faint
            radius: root.miniRadius
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: root.gap
                anchors.rightMargin: root.gap
                spacing: root.gap
                Label { text: "󰍉"; color: root.accent; font.pixelSize: Commons.Style.font.title }
                TextInput {
                    id: search
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    focus: true
                    clip: true
                    color: root.ink
                    font.family: Commons.Style.font.menuFamily
                    font.pixelSize: Commons.Style.font.body
                    verticalAlignment: TextInput.AlignVCenter
                    maximumLength: 96
                    Keys.priority: Keys.BeforeItem
                    Keys.onPressed: event => root.navigate(event)
                    onTextChanged: root.selectionIndex = 0
                    Label {
                        anchors.fill: parent
                        visible: !search.text && !search.preeditText
                        text: strings.t("search")
                        opacity: 0.6
                    }
                }
            }
        }
        RowLayout {
            visible: root.page === "list" && !root.busy
            Layout.fillWidth: true
            spacing: Commons.Style.space(4)
            Repeater {
                model: ["all", "installed", "favorites", "recent", "discover"]
                Action {
                    required property string modelData
                    required property int index
                    text: strings.t("filter." + modelData)
                    tooltipText: strings.t("filterShortcut").arg(strings.t("filter." + modelData)).arg(root.number(index + 1))
                    selected: root.filter === modelData
                    foreground: selected ? root.accent : root.ink
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    onClicked: root.setFilter(modelData)
                }
            }
        }
        RowLayout {
            visible: root.page === "list" && !!root.family && !root.busy
            Layout.fillWidth: true
            Action {
                iconText: Commons.I18n.rightToLeft ? "󰁔" : "󰁍"
                tooltipText: strings.t("back")
                onClicked: root.leaveFamily()
            }
            Label {
                Layout.fillWidth: true
                font.bold: true
                text: root.family
            }
            Action {
                visible: !root.editingTarget && BrowserModel.matchFamilyNames().includes(root.family)
                    && (root.desktopTheme.themes || []).length > 0
                text: strings.t("matchAll")
                tooltipText: strings.t("matchAllTooltip").arg(root.family)
                onClicked: root.openMatch(root.family)
            }
            Repeater {
                model: root.familyHasLeft ? ["all", "right", "left"] : []
                Action {
                    required property string modelData
                    text: strings.t("hand." + modelData)
                    tooltipText: strings.t("handShortcut")
                    selected: root.hand === modelData
                    foreground: selected ? root.accent : root.ink
                    onClicked: root.setHand(modelData)
                }
            }
        }
        ListView {
            id: list
            visible: root.page === "list" && !root.busy && !root.gridMode
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: visible ? root.matches : []
            currentIndex: root.selectionIndex
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            highlightMoveDuration: 0
            delegate: ThemeTile {
                required property var modelData
                required property int index
                width: ListView.view.width
                height: root.rowHeight
                entry: modelData
                gridMode: false
                marked: index === root.selectionIndex
                favorite: root.preferences.favorites.includes(modelData.key)
                favoriteText: strings.t(favorite ? "unfavorite" : "favorite")
                statusText: root.statusText(modelData)
                actionsEnabled: !root.busy && !root.preferenceBusy
                onChosen: { root.selectionIndex = index; root.select(modelData) }
                onFavoriteRequested: root.toggleFavorite(modelData)
            }
        }
        GridView {
            id: grid
            visible: root.page === "list" && !root.busy && root.gridMode
            Layout.fillWidth: true
            Layout.fillHeight: true
            cellWidth: width / root.columns
            cellHeight: Commons.Style.space(140)
            model: visible ? root.matches : []
            currentIndex: root.selectionIndex
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            highlightMoveDuration: 0
            delegate: ThemeTile {
                required property var modelData
                required property int index
                width: GridView.view.cellWidth - root.gap
                height: GridView.view.cellHeight - root.gap
                entry: modelData
                gridMode: true
                marked: index === root.selectionIndex
                favorite: root.preferences.favorites.includes(modelData.key)
                favoriteText: strings.t(favorite ? "unfavorite" : "favorite")
                statusText: root.statusText(modelData)
                actionsEnabled: !root.busy && !root.preferenceBusy
                onChosen: { root.selectionIndex = index; root.select(modelData) }
                onFavoriteRequested: root.toggleFavorite(modelData)
            }
        }
        Label {
            visible: root.page === "list" && !root.busy && !root.matches.length
            Layout.fillWidth: true
            text: strings.t("empty")
            horizontalAlignment: Text.AlignHCenter
        }
        AssociationView {
            id: associationView
            visible: root.page === "associations" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            desktopTheme: root.desktopTheme
            preferences: root.preferences
            rows: root.rows
            selectedCursor: root.associationFromSize ? root.choice : null
            selectedSize: root.pixels
            busy: root.busy || root.preferenceBusy
            onChooseTarget: entry => root.chooseTarget(entry)
            onMatchAll: root.openMatch("")
            onConfirmSelection: root.saveAssignment(false)
            onRemoveMapping: target => root.execute(["association-remove", target])
            onSwitchAutomatic: enable => root.execute(["auto-switch", enable ? "on" : "off"])
        }
        ColumnLayout {
            visible: root.page === "import" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: root.gap
            Label {
                Layout.fillWidth: true
                text: strings.t(root.archives.length ? "importHelp" : "importEmpty").arg(root.importFolder)
                wrapMode: Text.WordWrap
                opacity: 0.8
            }
            ListView {
                id: archiveList
                Layout.fillWidth: true
                Layout.fillHeight: true
                model: root.archives
                currentIndex: root.importIndex
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                highlightMoveDuration: 0
                delegate: Rectangle {
                    id: archiveRow
                    required property var modelData
                    required property int index
                    readonly property bool marked: index === root.importIndex && !importPath.text
                    width: ListView.view.width
                    height: root.rowHeight
                    radius: root.miniRadius
                    color: marked ? root.selected : archiveHover.containsMouse ? root.faint : "transparent"
                    Accessible.name: modelData.name
                    Accessible.role: Accessible.Button
                    Accessible.onPressAction: archiveHover.clicked(null)
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: root.gap
                        anchors.rightMargin: root.gap
                        spacing: root.gap
                        Label { text: archiveRow.modelData.kind === "settings" ? "󰒓" : "󰗄"; color: archiveRow.marked ? root.accent : root.ink }
                        Label {
                            Layout.fillWidth: true
                            text: archiveRow.modelData.name
                            color: archiveRow.marked ? root.accent : root.ink
                            elide: Text.ElideMiddle
                        }
                        Label {
                            text: archiveRow.modelData.kind === "settings" ? strings.t("settingsFile")
                                : strings.t("importSize").arg(Commons.I18n.formatNumber(Math.max(0.1, archiveRow.modelData.size / 1048576), 1))
                            opacity: 0.65
                        }
                    }
                    MouseArea {
                        id: archiveHover
                        anchors.fill: parent
                        hoverEnabled: true
                        enabled: !root.busy && !root.preferenceBusy
                        onClicked: {
                            root.importIndex = archiveRow.index
                            importPath.clear()
                            root.importSelected()
                        }
                    }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Commons.Style.space(40)
                color: root.faint
                radius: root.miniRadius
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: root.gap
                    anchors.rightMargin: root.gap
                    spacing: root.gap
                    Label { text: "󰉋"; color: root.accent; font.pixelSize: Commons.Style.font.title }
                    TextInput {
                        id: importPath
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        color: root.ink
                        font.family: Commons.Style.font.menuFamily
                        font.pixelSize: Commons.Style.font.body
                        verticalAlignment: TextInput.AlignVCenter
                        maximumLength: 2000
                        Keys.priority: Keys.BeforeItem
                        Keys.onPressed: event => root.navigate(event)
                        Label {
                            anchors.fill: parent
                            visible: !importPath.text && !importPath.preeditText
                            text: strings.t("importPath")
                            opacity: 0.6
                        }
                    }
                }
            }
        }
        ColumnLayout {
            visible: root.page === "match" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: root.gap
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: strings.t("matchAllIntro")
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.gap
                Repeater {
                    model: BrowserModel.matchFamilyNames()
                    Rectangle {
                        id: familyTile
                        required property string modelData
                        readonly property bool chosen: root.matchFamily === modelData
                        readonly property var sample: BrowserModel.matchCursor(root.rows, modelData, root.matchSample, root.matchLeft)
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: Commons.Style.space(128)
                        radius: root.miniRadius
                        color: chosen ? root.selected : familyHover.containsMouse ? root.faint : Qt.alpha(root.ink, 0.04)
                        border.width: chosen ? Math.max(1, Commons.Style.space(2)) : 0
                        border.color: root.accent
                        MouseArea {
                            id: familyHover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: { root.matchFamily = familyTile.modelData; keys.forceActiveFocus() }
                        }
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: root.gap
                            spacing: root.gap
                            Row {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.fillHeight: true
                                spacing: root.gap
                                Repeater {
                                    model: familyTile.sample ? familyTile.sample.images.slice(0, 3) : []
                                    Image {
                                        required property string modelData
                                        source: modelData
                                        width: Commons.Style.space(46)
                                        height: width
                                        fillMode: Image.PreserveAspectFit
                                        mipmap: true
                                    }
                                }
                            }
                            Label {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                font.bold: familyTile.chosen
                                color: familyTile.chosen ? root.accent : root.ink
                                text: familyTile.modelData
                            }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.gap
                Repeater {
                    model: [false, true]
                    Action {
                        required property bool modelData
                        text: strings.t(modelData ? "hand.left" : "hand.right")
                        tooltipText: strings.t("handShortcut")
                        selected: root.matchLeft === modelData
                        foreground: selected ? root.accent : root.ink
                        onClicked: { root.matchLeft = modelData; keys.forceActiveFocus() }
                    }
                }
                Item { Layout.fillWidth: true }
                Label { text: strings.t("matchAllSize"); opacity: 0.8 }
                Action {
                    text: "−"
                    enabled: !root.busy && root.matchSize > root.matchSizes[0]
                    onClicked: { root.stepMatchSize(-1); keys.forceActiveFocus() }
                }
                Label {
                    Layout.minimumWidth: Commons.Style.space(56)
                    horizontalAlignment: Text.AlignHCenter
                    text: strings.t("px").arg(root.number(root.matchSize))
                    color: root.accent
                    font.bold: true
                }
                Action {
                    text: "+"
                    enabled: !root.busy && root.matchSize < root.matchSizes[root.matchSizes.length - 1]
                    onClicked: { root.stepMatchSize(1); keys.forceActiveFocus() }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: root.miniRadius
                color: Qt.alpha(root.ink, 0.07)
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: root.gap
                    spacing: Commons.Style.space(4)
                    Repeater {
                        model: root.page === "match" ? root.matchLines() : []
                        Label {
                            required property string modelData
                            required property int index
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            font.bold: index === 0
                            font.pixelSize: index === 0 ? Commons.Style.font.body : Commons.Style.font.bodySmall
                            opacity: index === 0 ? 1 : 0.8
                            text: modelData
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
            }
        }
        ColumnLayout {
            visible: root.page === "size" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: root.gap
            RowLayout {
                Label { text: strings.t("size").arg(root.displayLabel(root.choice)); Layout.fillWidth: true; opacity: 0.8 }
                Label { text: strings.t("px").arg(root.number(root.pixels)); color: root.accent; font.bold: true }
            }
            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0
                Repeater {
                    model: ["#20242c", "#edf0f5"]
                    Rectangle {
                        id: preview
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        color: modelData
                        Row {
                            anchors.centerIn: parent
                            spacing: root.gap
                            Repeater {
                                model: root.choice ? root.choice.images.slice(0, root.pixels > 72 ? 2 : root.pixels > 48 ? 3 : 4) : []
                                Image {
                                    required property string modelData
                                    source: modelData
                                    width: Math.min(root.pixels, preview.height - 4, (preview.width - root.gap * parent.children.length) / Math.max(1, parent.children.length - 1))
                                    height: width
                                    fillMode: Image.PreserveAspectFit
                                    mipmap: true
                                }
                            }
                        }
                    }
                }
            }
            Label {
                visible: root.choice !== null && !root.choice.images.length
                text: strings.t("incomplete")
                Layout.alignment: Qt.AlignHCenter
            }
            GridLayout {
                columns: 4
                columnSpacing: root.gap
                rowSpacing: root.gap
                Layout.fillWidth: true
                Repeater {
                    model: root.sizes
                    Action {
                        required property int index
                        required property int modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: Commons.Style.space(36)
                        text: strings.t("px").arg(root.number(modelData))
                        selected: root.sizeIndex === index
                        foreground: selected ? root.accent : root.ink
                        onClicked: { root.sizeIndex = index; keys.forceActiveFocus() }
                    }
                }
            }
        }
        Label {
            visible: root.page === "size" && !root.busy
            Layout.fillWidth: true
            text: strings.t(root.choice && root.choice.status === "download" ? "previewConsent"
                : root.editingTarget ? (root.preferences.autoSwitch ? "matchWhileOn" : "matchWhileOff")
                : root.choice && root.choice.hyprcursorOnly ? "hyprConsent" : "consent")
            font.pixelSize: Commons.Style.font.bodySmall
            wrapMode: Text.WordWrap
            opacity: 0.8
        }
        ColumnLayout {
            visible: root.busy && root.downloading && root.progress.total > 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: root.gap
            Item { Layout.fillHeight: true }
            Label {
                Layout.fillWidth: true
                text: strings.t(root.progress.stage === "prepare" ? "verifyingArchive" : root.progress.stage === "done" ? "processedArchive" : "downloadingArchive").arg(root.progress.label)
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Commons.Style.space(8)
                radius: height / 2
                color: root.faint
                Rectangle {
                    height: parent.height
                    radius: parent.radius
                    width: parent.width * Math.min(1, (root.progress.finished +
                        (root.progress.stage === "prepare" ? 0.95 :
                            root.progress.stage === "fetch" && typeof root.progress.percent === "number" ? 0.9 * root.progress.percent / 100 : 0))
                        / Math.max(1, root.progress.total))
                    color: root.accent
                }
            }
            Label {
                Layout.fillWidth: true
                text: root.progress.stage === "fetch" && typeof root.progress.percent === "number"
                    ? strings.t("downloadProgressBytes").arg(root.number(root.progress.finished)).arg(root.number(root.progress.total)).arg(root.number(root.progress.percent))
                    : strings.t("downloadProgress").arg(root.number(root.progress.finished)).arg(root.number(root.progress.total))
                horizontalAlignment: Text.AlignHCenter
                opacity: 0.75
            }
            Item { Layout.fillHeight: true }
        }
        Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            visible: (root.busy && !(root.downloading && root.progress.total > 0)) || (!root.busy && root.page !== "size" && root.page !== "list" && root.page !== "associations" && root.page !== "import" && root.page !== "match")
            text: root.busy ? strings.t(root.downloading ? "saving" : root.importing ? "importing" : "loading")
                : root.page === "restore" ? strings.t("restoreAsk")
                : root.page === "remove" && root.choice ? strings.t("removeAsk").arg(root.displayLabel(root.choice))
                : root.page === "settings-import" && root.settingsFile ? strings.t("settingsAsk").arg(root.settingsFile.name)
                : root.page === "download" && root.choice ? strings.t("oneAsk").arg(root.displayLabel(root.choice))
                : strings.t("allAsk")
        }
        Label {
            Layout.fillWidth: true
            visible: !!root.noticeKey
            text: root.noticeText()
            wrapMode: Text.WordWrap
            color: root.accent
        }
        Label {
            Layout.fillWidth: true
            text: root.errorKey ? strings.t(root.errorKey) : ""
            visible: !!root.errorKey
            wrapMode: Text.WordWrap
            color: root.accent
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: root.faint }
        RowLayout {
            Layout.fillWidth: true
            spacing: root.gap
            Action {
                visible: (root.page !== "list" || !!root.editingTarget) && !root.busy
                text: strings.t("back")
                onClicked: root.back()
            }
            Action {
                visible: root.page === "size" && !root.editingTarget && root.choice !== null && root.choice.imported === true && !root.busy
                iconText: "󰆴"
                tooltipText: strings.t(root.removableChoice ? "removeTooltip" : "removeInUse")
                enabled: !root.busy && !root.preferenceBusy && root.removableChoice
                opacity: enabled ? 1 : 0.45
                onClicked: root.go("remove")
            }
            Label {
                Layout.fillWidth: true
                opacity: 0.7
                font.pixelSize: Commons.Style.font.bodySmall
                text: root.page === "list" ? strings.t(root.gridMode ? "gridHint" : "hint") : root.page === "size" ? strings.t("sizeHint")
                    : root.page === "import" ? strings.t("importHint") : root.page === "match" ? strings.t("matchAllHint") : ""
            }
            Action {
                visible: root.page === "import" && !root.busy
                text: strings.t("settingsExport")
                tooltipText: strings.t("settingsExportTooltip")
                onClicked: root.exportSettings()
            }
            Action {
                visible: root.page === "list" && !root.editingTarget
                text: strings.t("import")
                tooltipText: strings.t("importTooltip")
                onClicked: root.openImport()
            }
            Action {
                visible: root.page === "list" && !root.editingTarget && root.canRestore
                text: strings.t("restore")
                onClicked: root.go("restore")
            }
            Action {
                visible: root.page === "list" && !root.editingTarget && !root.complete
                text: strings.t("all")
                onClicked: root.go("download-all")
            }
            Ui.Button {
                visible: root.busy && root.downloading
                bordered: true
                text: strings.t("cancel")
                onClicked: root.dismiss()
            }
            Action {
                visible: root.page === "size" && !root.editingTarget && root.choice !== null && root.choice.status !== "download" && !root.busy
                focusable: true
                Keys.onEscapePressed: root.back()
                text: strings.t("matchAssociate")
                onClicked: root.openAssociations(true)
            }
            Action {
                visible: root.page === "size" && !root.editingTarget && root.choice !== null && root.choice.status !== "download" && !root.busy
                text: strings.t("tryCursor")
                tooltipText: strings.t("trialTooltip")
                onClicked: root.tryCursor()
            }
            Action {
                visible: !!root.saveTarget && !root.busy && !root.preferences.autoSwitch
                focusable: true
                Keys.onEscapePressed: root.back()
                text: strings.t("matchSaveEnable")
                onClicked: root.saveAssignment(true)
            }
            Action {
                visible: !!root.saveTarget && !root.busy
                active: true
                foreground: root.accent
                focusable: true
                Keys.onEscapePressed: root.back()
                text: strings.t(root.preferences.autoSwitch ? "matchSave" : "matchSaveOnly")
                onClicked: root.saveAssignment(false)
            }
            Action {
                visible: !root.saveTarget && root.page !== "list" && root.page !== "associations" && !root.busy
                text: strings.t(root.page === "size" && root.choice && root.choice.status !== "download" ? "apply"
                    : root.page === "restore" ? "restore" : root.page === "import" || root.page === "settings-import" ? "import"
                    : root.page === "remove" ? "remove" : root.page === "match" ? "matchAllConfirm" : "download")
                enabled: !root.busy && (root.page !== "match" || root.matchPlan.themes > 0)
                opacity: enabled ? 1 : 0.45
                active: true
                foreground: root.accent
                onClicked: root.accept()
            }
        }
    }
}
