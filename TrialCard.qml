import QtQuick
import QtQuick.Layouts
import qs.Commons as Commons
import qs.Ui as Ui

Rectangle {
    id: root
    required property var trial
    required property int remainingMs
    required property bool busy
    property string thumbnail: ""
    property string errorKey: ""
    signal keep()
    signal revert()
    readonly property color ink: Commons.Color.menu.text
    readonly property color accent: Commons.Color.accent
    readonly property int remainingSeconds: Math.ceil(Math.max(0, remainingMs) / 1000)
    readonly property int durationMs: trial ? trial.duration * 1000 : 10000
    readonly property int gap: Commons.Style.space(10)
    implicitWidth: Commons.Style.space(380)
    implicitHeight: Commons.Style.space(errorKey ? 208 : 172)
    color: Commons.Color.menu.background
    border.color: Commons.Color.menu.border
    border.width: Math.max(1, Commons.Style.space(2))
    radius: Commons.Style.cornerRadius
    LayoutMirroring.enabled: Commons.I18n.rightToLeft
    LayoutMirroring.childrenInherit: true
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

    component Label: Text {
        textFormat: Text.PlainText
        font.family: Commons.Style.font.menuFamily
        font.pixelSize: Commons.Style.font.body
        color: root.ink
        elide: Text.ElideRight
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Commons.Style.space(16)
        spacing: root.gap
        RowLayout {
            Layout.fillWidth: true
            spacing: root.gap
            Image {
                Layout.preferredWidth: Commons.Style.space(42)
                Layout.preferredHeight: Commons.Style.space(42)
                source: root.thumbnail
                fillMode: Image.PreserveAspectFit
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: Commons.Style.space(4)
                Label {
                    text: strings.t("trialTitle")
                    font.bold: true
                    font.pixelSize: Commons.Style.font.heading
                    Layout.fillWidth: true
                }
                Label {
                    text: root.trial ? strings.t("trialSelection").arg(root.trial.leftHanded
                              ? strings.t("leftTheme").arg(root.trial.label) : root.trial.label)
                              .arg(Commons.I18n.formatNumber(root.trial.size)) : ""
                    Layout.fillWidth: true
                    opacity: 0.8
                }
            }
        }
        Label {
            Layout.fillWidth: true
            text: strings.tn("trialCountdown", root.remainingSeconds).arg(Commons.I18n.formatNumber(root.remainingSeconds))
            opacity: 0.85
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Commons.Style.space(6)
            radius: height / 2
            color: Qt.alpha(root.ink, 0.14)
            Rectangle {
                height: parent.height
                width: parent.width * Math.max(0, Math.min(1, root.remainingMs / root.durationMs))
                color: root.accent
                radius: parent.radius
                anchors.left: parent.left
            }
        }
        Label {
            visible: !!root.errorKey
            text: strings.t("trialError")
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: root.accent
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: root.gap
            Ui.Button {
                Layout.fillWidth: true
                bordered: true
                text: strings.t("trialRevert")
                enabled: !root.busy
                onClicked: root.revert()
            }
            Ui.Button {
                Layout.fillWidth: true
                bordered: true
                text: strings.t("trialKeep")
                active: true
                foreground: root.accent
                enabled: !root.busy && root.remainingMs > 0
                onClicked: root.keep()
            }
        }
    }
}
