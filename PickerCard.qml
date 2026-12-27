import QtQuick
import QtQuick.Layouts
import qs.Commons as Commons
import qs.Ui as Ui

Rectangle {
    id: root
    property bool busy: false
    property bool downloading: false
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
    readonly property var matches: {
        const query = search.text.trim().toLowerCase()
        return rows.filter(row => (row.label + " " + row.key).toLowerCase().includes(query))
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

    implicitWidth: Math.max(Commons.Style.space(552), Commons.Style.font.body * 37)
    implicitHeight: page === "list" ? rowHeight * 8 + Commons.Style.space(185)
                    : page === "size" ? Commons.Style.space(506) : Commons.Style.space(250)
    color: Commons.Color.menu.background
    border.width: Math.max(1, Commons.Style.space(2))
    border.color: Commons.Color.menu.border
    radius: Commons.Style.cornerRadius
    clip: true
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

    function number(value) { return Commons.I18n.formatNumber(value) }
    function reset() {
        page = "list"
        search.clear()
        errorKey = ""
        choice = null
        list.currentIndex = 0
    }
    function focusPage() {
        if (page === "list") search.forceActiveFocus()
        else keys.forceActiveFocus()
    }
    function go(next) {
        errorKey = ""
        page = next
        Qt.callLater(focusPage)
    }
    function back() {
        if (busy) { dismiss(); return }
        if (page === "download" && choice) go("size")
        else if (page !== "list") go("list")
        else if (search.text) search.clear()
        else dismiss()
    }
    function select(row) {
        if (!row || busy) return
        choice = row
        let options = [16,20,24,28,32,36,40,48,56,64,72,96]
        if (!options.includes(currentSize) && currentSize > 0 && currentSize <= 256)
            options = options.concat([currentSize]).sort((a,b) => a-b)
        sizes = options
        sizeIndex = options.indexOf(currentSize)
        if (sizeIndex < 0) sizeIndex = 0
        go("size")
    }
    function accept() {
        if (busy) return
        errorKey = ""
        if (page === "list") select(matches[list.currentIndex])
        else if (page === "size") {
            if (choice.status === "download") go("download")
            else execute(["apply", choice.key, String(pixels)])
        }
        else if (page === "download") execute(["download", choice.key])
        else execute([page])
    }
    function receive(op, result) {
        if (result.error) { errorKey = "error"; return }
        if (op === "apply" || op === "restore") {
            finished(op === "restore" ? strings.t("restored")
                : strings.t("applied").arg(choice.label).arg(number(pixels)))
            return
        }
        rows = result.rows
        currentSize = result.size
        complete = result.complete
        canRestore = result.canRestore
        if (op === "download" && choice) {
            const updated = rows.find(row => row.key === choice.key)
            if (updated) choice = updated
            go("size")
            if (result.failed.length || !updated || updated.status === "download") errorKey = "failed"
            return
        }
        go("list")
        if (result.failed.length) errorKey = "failed"
        if (op === "list") list.currentIndex = 0
    }
    function navigate(event) {
        const key = Commons.Util.readingKey(event)
        if (key === Qt.Key_Escape) back()
        else if (busy) return
        else if (key === Qt.Key_Enter || key === Qt.Key_Return) accept()
        else if (page === "list") {
            if (key === Qt.Key_Up) list.decrementCurrentIndex()
            else if (key === Qt.Key_Down) list.incrementCurrentIndex()
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_R && canRestore) go("restore")
            else if (event.modifiers & Qt.ControlModifier && key === Qt.Key_D && !complete) go("download-all")
            else return
        } else if (page === "size") {
            let delta = 0
            if (key === Qt.Key_Left) delta = -1
            else if (key === Qt.Key_Right) delta = 1
            else if (key === Qt.Key_Up) delta = -4
            else if (key === Qt.Key_Down) delta = 4
            else return
            sizeIndex = Math.max(0, Math.min(sizes.length - 1, sizeIndex + delta))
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
        enabled: !root.busy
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
                text: strings.t("title")
            }
            Label {
                visible: root.page === "list"
                text: root.number(root.matches.length) + " / " + root.number(root.rows.length)
                opacity: 0.65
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
                    onTextChanged: list.currentIndex = 0
                    Label {
                        anchors.fill: parent
                        visible: !search.text && !search.preeditText
                        text: strings.t("search")
                        opacity: 0.6
                    }
                }
            }
        }
        ListView {
            id: list
            visible: root.page === "list" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: root.matches
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationWraps: true
            highlightMoveDuration: 0
            highlightResizeDuration: 0
            delegate: Rectangle {
                id: tile
                required property var modelData
                required property int index
                readonly property bool marked: ListView.isCurrentItem
                readonly property color fg: marked ? root.accent : root.ink
                width: ListView.view.width
                height: root.rowHeight
                radius: root.miniRadius
                color: marked ? root.selected : mouse.containsMouse ? root.faint : "transparent"
                Rectangle { anchors.left: parent.left; width: Commons.Style.space(3); height: parent.height; color: root.accent; visible: tile.marked }
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: root.gap
                    anchors.rightMargin: root.gap
                    spacing: root.gap
                    Image {
                        Layout.preferredWidth: root.rowHeight * 0.68
                        Layout.preferredHeight: root.rowHeight * 0.68
                        source: tile.modelData.images[0] || ""
                        fillMode: Image.PreserveAspectFit
                        mipmap: true
                        Label { anchors.centerIn: parent; visible: !parent.source.toString(); text: "󰇚"; color: tile.fg }
                    }
                    Label {
                        Layout.fillWidth: true
                        text: tile.modelData.label
                        color: tile.fg
                        font.bold: tile.marked || tile.modelData.current
                    }
                    Label {
                        color: tile.fg
                        opacity: tile.modelData.current || tile.marked ? 1 : 0.65
                        font.pixelSize: Commons.Style.font.bodySmall
                        text: tile.modelData.current ? "✓ " + strings.t("active") : strings.t(tile.modelData.status)
                    }
                    Label { text: Commons.I18n.rightToLeft ? "‹" : "›"; color: tile.fg; opacity: 0.7 }
                }
                MouseArea {
                    id: mouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { list.currentIndex = tile.index; root.select(tile.modelData) }
                }
            }
            Label { anchors.centerIn: parent; visible: !list.count; text: strings.t("empty") }
        }
        ColumnLayout {
            visible: root.page === "size" && !root.busy
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: root.gap
            RowLayout {
                Label { text: strings.t("size").arg(root.choice ? root.choice.label : ""); Layout.fillWidth: true; opacity: 0.8 }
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
            text: strings.t(root.choice && root.choice.status === "download" ? "previewConsent" : "consent")
            font.pixelSize: Commons.Style.font.bodySmall
            wrapMode: Text.WordWrap
            opacity: 0.8
        }
        Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            visible: root.busy || (root.page !== "size" && root.page !== "list")
            text: root.busy ? strings.t(root.downloading ? "saving" : "loading")
                : root.page === "restore" ? strings.t("restoreAsk")
                : root.page === "download" && root.choice ? strings.t("oneAsk").arg(root.choice.label)
                : strings.t("allAsk")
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
                visible: root.page !== "list"
                text: strings.t("back")
                onClicked: root.back()
            }
            Label {
                Layout.fillWidth: true
                opacity: 0.7
                font.pixelSize: Commons.Style.font.bodySmall
                text: root.page === "list" ? strings.t("hint") : root.page === "size" ? strings.t("sizeHint") : ""
            }
            Action {
                visible: root.page === "list" && root.canRestore
                text: strings.t("restore")
                onClicked: root.go("restore")
            }
            Action {
                visible: root.page === "list" && !root.complete
                text: strings.t("all")
                onClicked: root.go("download-all")
            }
            Action {
                visible: root.page !== "list"
                text: strings.t(root.page === "size" && root.choice && root.choice.status !== "download" ? "apply" : root.page === "restore" ? "restore" : "download")
                active: true
                foreground: root.accent
                onClicked: root.accept()
            }
        }
    }
}
