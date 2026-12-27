import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons as Commons
import qs.Ui as Ui

Item {
    id: root
    property var shell: null
    property var manifest: null
    property bool opened: false
    property string operation: ""
    readonly property string backend: decodeURIComponent(String(Qt.resolvedUrl("picker.py")).replace(/^file:\/\//, ""))

    function open(payload) {
        opened = true
        if (!worker.running) {
            card.reset()
            run(["list"])
        }
        Qt.callLater(card.focusPage)
    }

    function close() { opened = false }
    function toggle() { if (opened) dismiss(); else open("{}") }
    function dismiss() {
        if (worker.running && (operation === "apply" || operation === "restore")) return
        opened = false
        if (shell) shell.hide("io.github.ahmed-zekry.cursor-picker")
    }

    function run(args) {
        if (worker.running) return
        operation = args[0]
        worker.command = ["python3", "-IB", backend].concat(args)
        worker.running = true
    }

    Process {
        id: worker
        stdout: StdioCollector {
            onStreamFinished: {
                let result = {}
                try { result = JSON.parse(text) } catch (e) { result.error = true }
                card.receive(root.operation, result)
            }
        }
        onExited: function(code, status) {
            if (code !== 0) card.errorKey = "error"
            Qt.callLater(card.focusPage)
        }
    }

    Ui.OverlayWindow {
        id: panel
        shown: root.opened
        WlrLayershell.namespace: "cursor-picker"
        Rectangle { anchors.fill: parent; color: Commons.Color.menu.scrim }
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
        PickerCard {
            id: card
            anchors.centerIn: parent
            width: Math.min(implicitWidth, panel.width - Commons.Style.space(24))
            height: Math.min(implicitHeight, panel.height - Commons.Style.space(24))
            busy: worker.running
            downloading: root.operation.startsWith("download")
            onExecute: args => root.run(args)
            onDismiss: root.dismiss()
            onFinished: function(message) {
                Quickshell.execDetached(["omarchy-notification-send", "--transient", "Cursor Studio", message])
                Qt.callLater(root.dismiss)
            }
        }
    }
}
