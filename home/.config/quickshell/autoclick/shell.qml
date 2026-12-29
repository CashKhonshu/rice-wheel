import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

FloatingWindow {
    id: win
    title: "Autoclicker"
    implicitWidth: 340
    implicitHeight: 306
    minimumSize: Qt.size(340, 306)
    maximumSize: Qt.size(340, 306)
    color: "transparent"
    onVisibleChanged: if (!visible) Qt.quit()

    property string capturing: "" // "", "trigger" or "output"
    property string problem: ""
    property Item chosenChip
    // white paper while the desktop is in light mode
    readonly property bool paper: JSON.parse(session.text() || "{}").isLightMode === true
    function tone(dark, light) { return paper ? light : dark }
    FileView {
        id: session
        path: Quickshell.env("HOME") + "/.local/state/dms/session.json"
        blockLoading: true
        watchChanges: true
        onFileChanged: reload()
        printErrors: false
    }

    FileView {
        id: file
        path: Quickshell.env("HOME") + "/.config/autoclick.json"
        blockLoading: true
        printErrors: false
        onSaved: hypr("autoclick.apply()")
        JsonAdapter {
            id: cfg
            property bool hold: false
            property int trigger: 66
            property string triggerName: "F8"
            property int output: 272
            property string outputName: "Left click"
            property int cps: 10
        }
    }

    function hypr(code) { Quickshell.execDetached(["hyprctl", "eval", code]) }

    function startCapture(what, chip) {
        problem = ""
        capturing = what
        chosenChip = chip
        hypr("autoclick.unbind()") // so the current trigger can be pressed without starting it
        catcher.forceActiveFocus()
    }
    function captured(code, name) {
        if (code === (capturing === "trigger" ? cfg.output : cfg.trigger)) {
            problem = name + " is already used for the other one"
            return
        }
        cfg[capturing] = code
        cfg[capturing + "Name"] = name
        endCapture()
        file.writeAdapter()
    }
    function endCapture() {
        capturing = ""
        chosenChip.forceActiveFocus()
    }
    function cancel() {
        endCapture()
        hypr("autoclick.bind()")
    }
    function keyName(event) {
        const k = event.key
        if (k >= Qt.Key_F1 && k <= Qt.Key_F35) return "F" + (k - Qt.Key_F1 + 1)
        const names = {
            [Qt.Key_Space]: "Space", [Qt.Key_Tab]: "Tab", [Qt.Key_Return]: "Enter", [Qt.Key_Enter]: "Num Enter",
            [Qt.Key_Backspace]: "Backspace", [Qt.Key_Delete]: "Delete", [Qt.Key_Insert]: "Insert",
            [Qt.Key_Home]: "Home", [Qt.Key_End]: "End", [Qt.Key_PageUp]: "Page Up", [Qt.Key_PageDown]: "Page Down",
            [Qt.Key_Up]: "Up", [Qt.Key_Down]: "Down", [Qt.Key_Left]: "Left", [Qt.Key_Right]: "Right",
            [Qt.Key_Shift]: "Shift", [Qt.Key_Control]: "Ctrl", [Qt.Key_Alt]: "Alt", [Qt.Key_AltGr]: "Alt Gr",
            [Qt.Key_CapsLock]: "Caps Lock"
        }
        if (names[k]) return names[k]
        const pad = event.modifiers & Qt.KeypadModifier ? "Num " : ""
        return event.text.trim() ? pad + event.text.toUpperCase() : "Key " + (event.nativeScanCode - 8)
    }

    component Label: Text {
        color: win.tone("#c9cddb", "#55555b")
        font.pixelSize: 13
        Layout.fillWidth: true
    }
    component Chip: AbstractButton {
        id: chip
        property bool selected: false
        focusPolicy: Qt.StrongFocus
        implicitHeight: 30
        implicitWidth: Math.max(76, chipText.implicitWidth + 24)
        Accessible.name: text
        background: Rectangle {
            radius: 9
            color: chip.selected ? win.tone("#e8eaf2", "#111113") : chip.hovered ? win.tone("#2effffff", "#e9e9ec") : win.tone("#1affffff", "#f3f3f4")
            border.width: 1
            border.color: chip.visualFocus ? win.tone("#ffffff", "#111113") : win.tone("#24ffffff", "#f3f3f4")
        }
        contentItem: Text {
            id: chipText
            text: chip.text
            color: chip.selected ? win.tone("#12131a", "#ffffff") : win.tone("#f1f2f7", "#111113")
            font { pixelSize: 13; weight: Font.Medium }
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: 12
        border { width: 1; color: win.tone("#3dffffff", "#e4e4e8") }
        gradient: Gradient {
            GradientStop { position: 0; color: win.tone("#b8262833", "#ffffff") }
            GradientStop { position: 0.3; color: win.tone("#b8151720", "#ffffff") }
            GradientStop { position: 1; color: win.tone("#b8101118", "#ffffff") }
        }

        ColumnLayout {
            anchors { fill: parent; margins: 20 }
            spacing: 14
            enabled: !win.capturing
            opacity: win.capturing ? 0.08 : 1

            Text {
                text: "Autoclicker"
                color: win.tone("#f4f5fa", "#111113")
                font { pixelSize: 17; weight: Font.DemiBold }
            }
            RowLayout {
                Label { text: "Mode" }
                Chip { text: "Toggle"; selected: !cfg.hold; onClicked: { cfg.hold = false; file.writeAdapter() } }
                Chip { text: "Hold"; selected: cfg.hold; onClicked: { cfg.hold = true; file.writeAdapter() } }
            }
            RowLayout {
                Label { text: "Start / stop key" }
                Chip { text: cfg.triggerName; onClicked: win.startCapture("trigger", this) }
            }
            RowLayout {
                Label { text: "What it presses" }
                Chip { text: cfg.outputName; onClicked: win.startCapture("output", this) }
            }
            RowLayout {
                spacing: 12
                Label { text: "Speed"; Layout.fillWidth: false }
                Slider {
                    id: speed
                    Layout.fillWidth: true
                    from: 1; to: 50; stepSize: 1
                    value: cfg.cps
                    Accessible.name: "Presses per second"
                    onMoved: { cfg.cps = value; save.restart() }
                    Timer { id: save; interval: 250; onTriggered: file.writeAdapter() }
                    background: Rectangle {
                        y: (speed.height - height) / 2
                        width: speed.width; height: 4; radius: 2
                        color: win.tone("#26ffffff", "#e4e4e8")
                        Rectangle { width: speed.visualPosition * parent.width; height: 4; radius: 2; color: win.tone("#e8eaf2", "#111113") }
                    }
                    handle: Rectangle {
                        x: speed.visualPosition * (speed.width - width)
                        y: (speed.height - height) / 2
                        width: 16; height: 16; radius: 8
                        color: win.tone("#ffffff", "#111113")
                        border { width: speed.visualFocus ? 3 : 0; color: win.tone("#8fa8ff", "#ff4f18") }
                    }
                }
                Text {
                    text: cfg.cps + " / s"
                    color: win.tone("#f1f2f7", "#111113")
                    font.pixelSize: 13
                    horizontalAlignment: Text.AlignRight
                    Layout.preferredWidth: 44
                }
            }
            Text {
                text: cfg.hold ? "Hold " + cfg.triggerName + " to run" : "Press " + cfg.triggerName + " to start and stop"
                color: win.tone("#a9aebf", "#6b6b72")
                font.pixelSize: 12
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
            }
        }

        MouseArea {
            id: catcher
            anchors.fill: parent
            visible: win.capturing !== ""
            enabled: visible
            // Left and right stay out of the trigger: binding them would take them away from the desktop.
            acceptedButtons: win.capturing === "output" ? Qt.AllButtons : Qt.MiddleButton | Qt.BackButton | Qt.ForwardButton
            onPressed: mouse => {
                const found = ({
                    [Qt.LeftButton]: [272, "Left click"], [Qt.RightButton]: [273, "Right click"],
                    [Qt.MiddleButton]: [274, "Middle click"], [Qt.BackButton]: [275, "Mouse back"],
                    [Qt.ForwardButton]: [276, "Mouse forward"]
                })[mouse.button]
                if (found) win.captured(...found)
            }
            Keys.onPressed: event => {
                event.accepted = true
                if (event.isAutoRepeat) return
                if (event.key === Qt.Key_Escape) win.cancel()
                else win.captured(event.nativeScanCode - 8, win.keyName(event))
            }
            Column {
                anchors.centerIn: parent
                spacing: 6
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: win.capturing === "output" ? "Press a key or mouse button" : "Press a key or side button"
                    color: win.tone("#f4f5fa", "#111113")
                    font { pixelSize: 15; weight: Font.DemiBold }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: win.problem || "Esc to cancel"
                    color: win.problem ? win.tone("#ffb4ab", "#c62a17") : win.tone("#a9aebf", "#6b6b72")
                    font.pixelSize: 12
                }
            }
        }
    }
    Shortcut { sequence: "Escape"; enabled: !win.capturing; onActivated: Qt.quit() }
}
