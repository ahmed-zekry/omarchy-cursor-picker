import QtQuick
import QtQuick.Layouts
import qs.Commons as Commons
import qs.Ui as Ui

Item {
    id: root
    required property var desktopTheme
    required property var preferences
    required property var rows
    property var selectedCursor: null
    property int selectedSize: 24
    property bool busy: false
    readonly property var mappings: preferences.associations || ({})
    readonly property bool autoEnabled: preferences.autoSwitch === true
    readonly property var targets: {
        const themes = desktopTheme.themes || []
        const current = desktopTheme.current || ""
        const list = []
        if (current) list.push({key:"theme:" + current, label:pretty(current), current:true})
        for (const slug of themes)
            if (slug !== current) list.push({key:"theme:" + slug, label:pretty(slug), current:false})
        for (const key of Object.keys(mappings))
            if (key.startsWith("theme:") && !list.some(row => row.key === key))
                list.push({key:key, label:pretty(key.slice(6)), current:false})
        list.push({key:"mode:light", label:strings.t("matchLight"), current:false})
        list.push({key:"mode:dark", label:strings.t("matchDark"), current:false})
        return list
    }
    readonly property var target: targets[list.currentIndex] || null
    readonly property var mapping: target ? mappings[target.key] : null
    readonly property color ink: Commons.Color.menu.text
    readonly property color accent: Commons.Color.accent
    readonly property int gap: Commons.Style.space(8)
    signal removeMapping(string target)
    signal switchAutomatic(bool enable)
    signal chooseTarget(var entry)
    signal confirmSelection()
    signal matchAll()
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

    function pretty(slug) {
        return slug.split(/[-_]/).map(part => part.charAt(0).toUpperCase() + part.slice(1)).join(" ")
    }
    function mappedLabel(value) {
        if (!value) return strings.t("matchNone")
        const cursor = rows.find(row => row.key === value.theme)
        const name = cursor ? (cursor.leftHanded ? strings.t("leftTheme").arg(cursor.label) : cursor.label) : value.theme
        return strings.t("trialSelection").arg(name).arg(Commons.I18n.formatNumber(value.size))
    }
    function reset() { list.currentIndex = 0 }
    function highlightTarget(key) {
        const index = targets.findIndex(entry => entry.key === key)
        if (index >= 0) {
            list.currentIndex = index
            list.positionViewAtIndex(index, ListView.Contain)
        }
    }
    function navigate(event) {
        if (busy) return
        if (event.key === Qt.Key_Up) list.decrementCurrentIndex()
        else if (event.key === Qt.Key_Down) list.incrementCurrentIndex()
        else if ((event.key === Qt.Key_Enter || event.key === Qt.Key_Return) && target) {
            if (selectedCursor) confirmSelection()
            else chooseTarget(target)
        }
        else if (event.key === Qt.Key_Delete && mapping && !selectedCursor) removeMapping(target.key)
        else return
        event.accepted = true
    }

    component Label: Text {
        color: root.ink
        textFormat: Text.PlainText
        font.family: Commons.Style.font.menuFamily
        font.pixelSize: Commons.Style.font.body
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Action: Ui.Button {
        bordered: true
        enabled: !root.busy
        foreground: root.ink
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: root.gap
        Rectangle {
            color: Qt.alpha(root.ink, 0.07)
            radius: Math.min(Commons.Style.cornerRadius, root.gap)
            Layout.fillWidth: true
            Layout.preferredHeight: Commons.Style.space(84)
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: root.gap
                spacing: root.gap
                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        Layout.fillWidth: true
                        text: strings.t(root.autoEnabled ? "matchEnabled" : "matchDisabled")
                        font.bold: true
                        color: root.autoEnabled ? root.accent : root.ink
                    }
                    Action {
                        visible: !root.selectedCursor && (root.desktopTheme.themes || []).length > 0
                        text: strings.t("matchAllTint")
                        tooltipText: strings.t("matchAllTintTooltip")
                        onClicked: root.matchAll()
                    }
                    Action {
                        focusable: true
                        visible: !root.selectedCursor
                        text: strings.t(root.autoEnabled ? "matchDisable" : "matchEnable")
                        onClicked: root.switchAutomatic(!root.autoEnabled)
                    }
                }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    font.pixelSize: Commons.Style.font.bodySmall
                    text: strings.t("matchHookConsent")
                    opacity: 0.8
                }
            }
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: root.selectedCursor
                ? strings.t("matchChoose").arg(root.selectedCursor.leftHanded
                    ? strings.t("leftTheme").arg(root.selectedCursor.label) : root.selectedCursor.label)
                    .arg(Commons.I18n.formatNumber(root.selectedSize))
                : strings.t("matchManage")
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            model: root.targets
            clip: true
            highlightMoveDuration: 0
            boundsBehavior: Flickable.StopAtBounds
            delegate: Rectangle {
                id: item
                required property int index
                required property var modelData
                width: ListView.view.width
                height: Commons.Style.space(42)
                radius: Math.min(root.gap, Commons.Style.cornerRadius)
                color: ListView.isCurrentItem ? Qt.alpha(root.accent, 0.16)
                    : hover.containsMouse ? Qt.alpha(root.ink, 0.07) : "transparent"
                MouseArea {
                    id: hover
                    anchors.fill: parent
                    enabled: !root.busy
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        list.currentIndex = item.index
                        if (!root.selectedCursor) root.chooseTarget(item.modelData)
                    }
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: root.gap
                    spacing: root.gap
                    Label {
                        Layout.fillWidth: true
                        font.bold: item.modelData.current || item.ListView.isCurrentItem
                        text: item.modelData.current ? strings.t("matchCurrent").arg(item.modelData.label) : item.modelData.label
                    }
                    Label {
                        Layout.maximumWidth: item.width * 0.52
                        font.pixelSize: Commons.Style.font.bodySmall
                        text: root.mappedLabel(root.mappings[item.modelData.key])
                        color: root.mappings[item.modelData.key] ? root.accent : Qt.alpha(root.ink, 0.65)
                    }
                    Action {
                        visible: !root.selectedCursor && !!root.mappings[item.modelData.key]
                        text: strings.t("matchRemove")
                        onClicked: root.removeMapping(item.modelData.key)
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                font.pixelSize: Commons.Style.font.bodySmall
                opacity: 0.75
                text: strings.t("matchPrecedence")
            }
        }
    }
}
