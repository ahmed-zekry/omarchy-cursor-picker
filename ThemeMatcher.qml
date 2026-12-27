import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons as Commons

// Theme selection is committed before Omarchy's asynchronous application retints
// finish. Watch that committed slug so cursor matching does not wait for them.
Item {
    id: root
    property var shell: null
    property var manifest: null
    property string themePath: Quickshell.env("HOME") + "/.local/state/omarchy/current/theme.name"
    readonly property string backend: decodeURIComponent(String(Qt.resolvedUrl("picker.py")).replace(/^file:\/\//, ""))
    property string activeSlug: ""
    property string pendingSlug: ""
    property string runningSlug: ""
    property int retries: 0
    property bool initialized: false
    readonly property string committedSlug: themeFile.text.trim()

    function queue(slug) {
        if (!/^[a-z0-9][a-z0-9_-]{0,95}$/.test(slug) || slug === activeSlug) return
        activeSlug = slug
        pendingSlug = slug
        retries = 0
        debounce.interval = 450
        debounce.restart()
    }
    function dispatch() {
        if (worker.running || !pendingSlug) return
        runningSlug = pendingSlug
        pendingSlug = ""
        worker.command = ["python3", "-IB", backend, "theme-switch", runningSlug]
        worker.running = true
    }

    // WatchedFile re-reads atomic replacements and ordinary file writes.
    Commons.WatchedFile {
        id: themeFile
        path: root.themePath
    }
    onCommittedSlugChanged: if (initialized) queue(committedSlug)
    Component.onCompleted: {
        initialized = true
        queue(committedSlug)
    }

    Timer {
        id: debounce
        interval: 450
        repeat: false
        onTriggered: root.dispatch()
    }
    Process {
        id: worker
        stderr: SplitParser {
            onRead: line => console.warn("Cursor Studio auto match:", String(line).slice(0, 240))
        }
        onExited: function(code, status) {
            if (root.pendingSlug) {
                debounce.interval = 450
                debounce.restart()
            } else if (code !== 0 && root.runningSlug === root.activeSlug && root.retries < 3) {
                root.retries++
                root.pendingSlug = root.activeSlug
                debounce.interval = 600 * root.retries
                debounce.restart()
            }
        }
    }
}
