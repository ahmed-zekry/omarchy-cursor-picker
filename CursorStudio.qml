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
    property var trialScreen: null
    property int remainingMs: 0
    property string expiryToken: ""
    property bool closeAfterOperation: false
    readonly property bool fetching: operation.startsWith("download") || operation === "import-url" || operation === "match-family"
    readonly property bool preferenceOperation: operation === "layout" || operation === "favorite" || operation.startsWith("association-") || operation === "auto-switch"
    readonly property string backend: decodeURIComponent(String(Qt.resolvedUrl("picker.py")).replace(/^file:\/\//, ""))

    function open(payload) {
        opened = true
        closeAfterOperation = false
        if (!worker.running) {
            card.reset()
            run(["list"])
        }
        Qt.callLater(card.focusPage)
    }

    function close() { opened = false }
    function toggle() { if (opened) dismiss(); else open("{}") }
    function dismiss() {
        if (worker.running && (operation === "apply" || operation === "restore" || operation === "import" || operation === "remove" || operation.startsWith("trial-") || preferenceOperation)) return
        if (card.trial) { card.revertTrial(); return }
        if (worker.running && fetching) worker.running = false
        hideNow()
    }

    function hideNow() {
        opened = false
        closeAfterOperation = false
        if (shell) shell.hide("io.github.ahmed-zekry.cursor-picker")
    }

    function run(args) {
        if (worker.running) return
        operation = args[0]
        if (operation === "trial-start") trialScreen = panel.screen
        card.progress = {stage:"", finished:0, total:0, label:""}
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
        stderr: SplitParser {
            onRead: function(line) {
                const prefix = "cursor-studio-progress "
                if (!line.startsWith(prefix)) {
                    console.warn("Cursor Studio:", line.slice(0, 300))
                    return
                }
                try {
                    const data = JSON.parse(line.slice(prefix.length))
                    if (typeof data.label === "string" && data.label.length <= 100
                            && Number.isInteger(data.finished) && Number.isInteger(data.total)
                            && data.total > 0 && data.total <= 256
                            && data.finished >= 0 && data.finished <= data.total
                            && (data.percent === null || (Number.isInteger(data.percent) && data.percent >= 0 && data.percent <= 100)))
                        card.progress = data
                } catch (error) { console.warn("Cursor Studio: invalid progress message") }
            }
        }
        onExited: function(code, status) {
            if (code !== 0 && !card.errorKey) card.errorKey = "error"
            if (root.closeAfterOperation) Qt.callLater(root.hideNow)
            else Qt.callLater(card.focusPage)
        }
    }

    function updateCountdown() {
        if (!card.trial) return
        remainingMs = Math.max(0, card.trial.deadlineMs - Date.now())
        if (remainingMs <= 0 && !worker.running && expiryToken !== card.trial.token) {
            expiryToken = card.trial.token
            card.revertTrial()
        }
    }

    Timer {
        interval: 100
        repeat: true
        running: root.opened && card.trial !== null
        triggeredOnStart: true
        onTriggered: root.updateCountdown()
    }

    // A small layer-shell window reserves no work area and leaves all other
    // desktop windows available while the user tries the temporary cursor.
    PanelWindow {
        id: confirmation
        visible: root.opened && card.trial !== null
        screen: root.trialScreen && Quickshell.screens.indexOf(root.trialScreen) >= 0
                ? root.trialScreen : (Quickshell.screens[0] || null)
        implicitWidth: trialCard.implicitWidth
        implicitHeight: trialCard.implicitHeight
        anchors { top: true; right: true }
        margins { top: Commons.Style.space(46); right: Commons.Style.space(16) }
        color: "transparent"
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "cursor-studio-trial"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
        TrialCard {
            id: trialCard
            anchors.fill: parent
            trial: card.trial
            thumbnail: card.trialThumbnail
            remainingMs: root.remainingMs
            busy: worker.running
            errorKey: card.errorKey
            onKeep: card.keepTrial()
            onRevert: card.revertTrial()
        }
    }

    Ui.OverlayWindow {
        id: panel
        shown: root.opened && card.trial === null
        WlrLayershell.namespace: "cursor-picker"
        Rectangle { anchors.fill: parent; color: Commons.Color.menu.scrim }
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
        StudioCard {
            id: card
            anchors.centerIn: parent
            width: Math.min(implicitWidth, panel.width - Commons.Style.space(24))
            height: Math.min(implicitHeight, panel.height - Commons.Style.space(24))
            busy: worker.running && !root.preferenceOperation
            preferenceBusy: worker.running && root.preferenceOperation
            downloading: root.fetching
            importing: root.operation === "import"
            onExecute: args => root.run(args)
            onDismiss: root.dismiss()
            onFinished: function(message) {
                Quickshell.execDetached(["omarchy-notification-send", "--transient", "Cursor Studio", message])
                root.opened = false
                root.closeAfterOperation = true
                if (!worker.running) Qt.callLater(root.hideNow)
            }
        }
    }
}
