import QtQuick
import QtQuick.Layouts
import qs.Commons as Commons
import qs.Ui as Ui

Rectangle {
    id: root
    required property var entry
    required property bool gridMode
    required property bool marked
    required property bool favorite
    required property bool actionsEnabled
    required property string statusText
    required property string favoriteText
    readonly property color ink: Commons.Color.menu.text
    readonly property color accent: Commons.Color.accent
    readonly property color foreground: marked ? accent : ink
    readonly property int gap: Commons.Style.space(8)
    readonly property bool isGroup: !!entry.variants
    signal chosen()
    signal favoriteRequested()

    color: marked ? Qt.alpha(accent, 0.16) : hover.containsMouse ? Qt.alpha(ink, 0.09) : Qt.alpha(ink, gridMode ? 0.035 : 0)
    radius: Math.min(Commons.Style.cornerRadius, Commons.Style.space(8))
    border.width: gridMode ? 1 : 0
    border.color: marked ? accent : Qt.alpha(ink, 0.14)
    clip: true
    Accessible.name: entry.label + " " + statusText
    Accessible.role: Accessible.Button
    Accessible.onPressAction: root.chosen()

    component PlainText: Text {
        textFormat: Text.PlainText
        font.family: Commons.Style.font.menuFamily
        font.pixelSize: Commons.Style.font.body
        color: root.foreground
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Preview: Item {
        Image {
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height) * 0.8
            height: width
            source: root.entry.images[0] || ""
            fillMode: Image.PreserveAspectFit
            mipmap: true
        }
        PlainText {
            anchors.centerIn: parent
            visible: !root.entry.images.length
            text: "󰇚"
            font.pixelSize: Commons.Style.font.display
        }
    }

    Rectangle {
        visible: root.marked && !root.gridMode
        anchors.left: parent.left
        width: Commons.Style.space(3)
        height: parent.height
        color: root.accent
    }
    Loader {
        anchors.fill: parent
        anchors.margins: root.gap
        sourceComponent: root.gridMode ? gridContent : listContent
    }
    Component {
        id: listContent
        RowLayout {
            spacing: root.gap
            Preview {
                Layout.preferredWidth: Commons.Style.space(37)
                Layout.fillHeight: true
            }
            PlainText {
                Layout.fillWidth: true
                text: root.entry.label
                font.bold: root.marked || root.entry.current
            }
            PlainText {
                text: root.statusText
                font.pixelSize: Commons.Style.font.bodySmall
                opacity: root.entry.current || root.marked ? 1 : 0.7
                Layout.maximumWidth: root.width * 0.38
            }
            Item { Layout.preferredWidth: Commons.Style.space(34); Layout.fillHeight: true }
            PlainText {
                text: Commons.I18n.rightToLeft ? "‹" : "›"
                opacity: 0.7
            }
        }
    }
    Component {
        id: gridContent
        ColumnLayout {
            spacing: root.gap
            Preview {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: Commons.Style.space(44)
                Layout.topMargin: Commons.Style.space(7)
            }
            PlainText {
                Layout.fillWidth: true
                text: root.entry.label
                font.bold: true
                horizontalAlignment: Text.AlignHCenter
            }
            PlainText {
                Layout.fillWidth: true
                text: root.statusText
                font.pixelSize: Commons.Style.font.bodySmall
                opacity: root.entry.current ? 1 : 0.75
                horizontalAlignment: Text.AlignHCenter
            }
        }
    }
    MouseArea {
        id: hover
        anchors.fill: parent
        hoverEnabled: true
        enabled: root.actionsEnabled
        cursorShape: Qt.PointingHandCursor
        onClicked: root.chosen()
    }
    Ui.Button {
        visible: !root.isGroup
        anchors.right: parent.right
        anchors.top: root.gridMode ? parent.top : undefined
        anchors.verticalCenter: root.gridMode ? undefined : parent.verticalCenter
        anchors.margins: root.gap
        anchors.rightMargin: root.gap + (root.gridMode ? 0 : Commons.Style.space(8))
        enabled: root.actionsEnabled
        iconText: root.favorite ? "󰋑" : "󰋕"
        iconSize: Commons.Style.font.display
        foreground: root.favorite ? root.accent : root.ink
        tooltipText: root.favoriteText
        horizontalPadding: Commons.Style.space(6)
        verticalPadding: Commons.Style.space(4)
        onClicked: root.favoriteRequested()
    }
}
