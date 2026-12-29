//@ pragma IconTheme hicolor
// The rice wheel: a round button in the middle of every desktop that switches the look.
// It is its own program, so it keeps moving while the shell rebuilds itself for the new look.
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    readonly property string riceTheme: Quickshell.env("HOME") + "/.local/bin/rice-theme"
    property var looks: []                 // every look file, in order
    readonly property int active: looks.findIndex(l => l.active)
    property string openOn: ""             // the monitor whose wheel is open
    property string origin: ""             // the monitor the switch started on
    property string target: ""
    property bool frozen: false
    property bool opened: false            // the new look is ready and being shown
    property var oldLook: null             // the button keeps its old colours in the frozen picture
    property int captured: 0
    property bool changing: false
    property real spin: 0
    property real reveal: 0

    function toggle(screen) { if (!target) { list.running = true; openOn = openOn ? "" : screen; } }
    function pick(index, screen) {
        openOn = "";
        if (target || !looks[index] || index === active) return;
        origin = screen; oldLook = { style: looks[active]?.wheel ?? {}, active: active, count: looks.length };
        target = looks[index].id;
        spinning.restart(); fold.restart();
    }
    function switchNow() { if (frozen && !changing) { changing = true; change.running = true; } }

    IpcHandler {
        target: "wheel"
        function toggle(): void { root.toggle(Hyprland.focusedMonitor?.name ?? Quickshell.screens[0].name); }
    }
    FileView {
        path: Quickshell.env("HOME") + "/.local/state/rice-theme"
        watchChanges: true
        onFileChanged: { reload(); list.running = true; }
    }
    Process {
        id: list
        running: true
        command: [root.riceTheme, "list"]
        property string last
        stdout: StdioCollector {
            onStreamFinished: {
                if (text === list.last) return;   // the same list again would restart the blocks in the middle of their movement
                try { root.looks = JSON.parse(text); list.last = text; } catch (e) { console.warn("rice-theme list:", text); }
            }
        }
    }

    // 1. the ring folds in, 2. every monitor freezes, 3. the look changes underneath, 4. a circle opens to the finished look
    Timer { id: fold; interval: 320; onTriggered: { root.captured = 0; root.frozen = true; giveUp.restart(); } }
    Timer { id: giveUp; interval: 700; onTriggered: root.switchNow() }   // a monitor that is asleep sends no picture
    Process {
        id: change
        command: [root.riceTheme, root.target]
        stderr: StdioCollector { id: failed }
        onExited: code => { settle.interval = code ? 1 : 1500; settle.restart(); note.command = root.message(code); }
    }
    Timer { interval: 5000; running: change.running; onTriggered: change.running = false }   // a command that hangs must not leave the desktop frozen
    function message(code) {
        const name = looks.find(l => l.id === target)?.name ?? target;
        return code ? ["notify-send", "-a", "Rice", "-u", "critical", `${name} could not be switched on`, failed.text.trim().split("\n").pop() || "It took too long."] : [];
    }
    Timer { id: settle; onTriggered: { root.opened = true; opening.start(); } }
    NumberAnimation {
        id: opening
        target: root; property: "reveal"; from: 0; to: 1; duration: 1200; easing.type: Easing.InOutCubic
        onFinished: { root.frozen = false; root.reveal = 0; root.target = ""; root.changing = root.opened = false; spinning.stop(); if (note.command.length) note.running = true; }
    }
    Process { id: note }
    NumberAnimation { id: spinning; target: root; property: "spin"; from: 0; to: 360; duration: 1100; loops: Animation.Infinite }

    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: win
            required property var modelData
            readonly property bool open: root.openOn === modelData.name
            property int hot: -1                              // the block under the pointer, or chosen with the arrow keys
            screen: modelData
            implicitWidth: 560; implicitHeight: 560           // no anchors: the compositor centres it
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "rice-wheel"
            WlrLayershell.layer: open ? WlrLayer.Overlay : WlrLayer.Bottom
            WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
            mask: Region { item: win.open ? area : hub; shape: win.open ? RegionShape.Rect : RegionShape.Ellipse }
            onOpenChanged: hot = -1
            HyprlandFocusGrab { windows: [win]; active: win.open; onCleared: if (win.open) root.openOn = "" }

            Item {
                id: area
                anchors.fill: parent
                focus: true
                Keys.onPressed: event => {
                    const n = root.looks.length, from = win.hot < 0 ? root.active : win.hot;
                    if (event.key === Qt.Key_Escape) root.openOn = "";
                    else if ([Qt.Key_Right, Qt.Key_Down, Qt.Key_Tab].includes(event.key)) win.hot = (from + 1) % n;
                    else if ([Qt.Key_Left, Qt.Key_Up, Qt.Key_Backtab].includes(event.key)) win.hot = (from + n - 1) % n;
                    else if ([Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space].includes(event.key) && win.hot >= 0) root.pick(win.hot, win.modelData.name);
                    else return;
                    event.accepted = true;
                }

                Repeater {
                    model: root.looks
                    Item {
                        id: block
                        required property var modelData
                        required property int index
                        readonly property int count: root.looks.length
                        readonly property bool hot: win.hot === index
                        property real out: win.open ? 1 : 0             // 0: hidden behind the button, 1: in place
                        property real lift: (modelData.active ? 10 : 0) + (hot ? (modelData.active ? 4 : 10) : 0)
                        readonly property real mid: -Math.PI / 2 + out * index * 2 * Math.PI / count   // fans out clockwise from the top
                        readonly property real inner: 60 + 26 * out                   // starts at the edge of the button, never under it
                        readonly property real outer: 60 + 140 * out + lift * out
                        readonly property real middle: 143
                        anchors.fill: parent
                        visible: out > 0
                        opacity: Math.min(1, out * 5)
                        Accessible.role: Accessible.Button
                        Accessible.name: modelData.name
                        Accessible.onPressAction: root.pick(index, win.modelData.name)
                        Behavior on out {
                            NumberAnimation { duration: win.open ? 480 + 60 * block.index : 200; easing.type: win.open ? Easing.OutBack : Easing.InCubic; easing.overshoot: .9 }
                        }
                        Behavior on lift { SpringAnimation { spring: 5; damping: .32; epsilon: .01 } }

                        Image {
                            id: picture
                            visible: false
                            source: block.modelData.wheel.block ? "" : "file://" + block.modelData.wallpaper
                            sourceSize.height: 512
                            asynchronous: true
                        }
                        ShaderEffect {
                            anchors.fill: parent
                            fragmentShader: Qt.resolvedUrl("block.frag.qsb")
                            property var source: picture
                            property real size: width
                            property real inner: block.inner
                            property real outer: block.outer
                            property real mid: block.mid
                            property real span: Math.PI / block.count
                            property real gap: block.count > 1 ? 6.4 : -1000
                            property real crop: 2 * Math.sqrt(214 * 214 + block.middle * block.middle - 2 * 214 * block.middle * Math.cos(span)) + 4
                            property real aspect: picture.status === Image.Ready ? picture.implicitWidth / picture.implicitHeight : 0
                            property real px: 1 / Screen.devicePixelRatio
                            property color fill: block.modelData.wheel.block ?? "#1c1c20"
                        }
                        Item {
                            x: area.width / 2 + (block.inner + block.outer) / 2 * Math.cos(block.mid)
                            y: area.height / 2 + (block.inner + block.outer) / 2 * Math.sin(block.mid)
                            opacity: Math.max(0, block.out * 2 - 1)
                            Rectangle { visible: block.modelData.active; width: 8; height: 8; radius: 4; x: -4; y: -26; color: block.modelData.wheel.accent }
                            Text {
                                id: label
                                width: Math.min(implicitWidth, 2 * block.middle * Math.sin(Math.min(Math.PI / 2, Math.PI / block.count)) - 12)
                                x: -width / 2; y: -height / 2
                                text: block.modelData.name
                                color: block.modelData.wheel.text ?? "#ffffff"
                                font { family: "Adwaita Sans"; pixelSize: 16; weight: Font.DemiBold }
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
                Hub {
                    id: hub
                    anchors.centerIn: parent
                    style: root.looks[root.active]?.wheel ?? {}
                    count: Math.max(1, root.looks.length)
                    active: root.active
                    turn: root.target && !root.opened ? root.spin : 0
                    sign: root.target && root.origin === win.modelData.name && !root.opened ? 0 : 1
                    visible: root.looks.length > 0
                    scale: mouse.pressed && mouse.at === "hub" ? .95 : mouse.at === "hub" ? 1.04 : 1
                    Behavior on scale { SpringAnimation { spring: 6; damping: .35; epsilon: .001 } }
                }
                MouseArea {
                    id: mouse
                    property var at: "none"                              // "hub", "none" or the number of a block
                    function find() {
                        const x = mouseX - width / 2, y = mouseY - height / 2, r = Math.hypot(x, y), n = root.looks.length;
                        if (!containsMouse || !n) return "none";
                        if (r <= 60) return "hub";
                        if (!win.open || r < 86 || r > 214) return "none";
                        return Math.floor((Math.atan2(y, x) / (2 * Math.PI) + 1.25 + .5 / n) % 1 * n);
                    }
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: at === "none" ? Qt.ArrowCursor : Qt.PointingHandCursor
                    onPositionChanged: { at = find(); if (win.open) win.hot = typeof at === "number" ? at : -1; }
                    onExited: { at = "none"; win.hot = -1; }
                    onPressed: at = find()
                    onClicked: {
                        if (at === "hub") root.toggle(win.modelData.name);
                        else if (at === "none") root.openOn = "";
                        else root.pick(at, win.modelData.name);
                    }
                }
            }
        }
    }

    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: ice
            required property var modelData
            readonly property var from: Array.from(Quickshell.screens).find(s => s.name === root.origin) ?? modelData
            readonly property real far: {     // to the farthest corner of all monitors
                let most = 0;
                for (const s of Quickshell.screens)
                    most = Math.max(most, Math.hypot(Math.max(Math.abs(s.x - midX), Math.abs(s.x + s.width - midX)), Math.max(Math.abs(s.y - midY), Math.abs(s.y + s.height - midY))));
                return most;
            }
            readonly property real midX: from.x + from.width / 2
            readonly property real midY: from.y + from.height / 2
            screen: modelData
            visible: root.frozen
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            WlrLayershell.namespace: "rice-freeze"
            WlrLayershell.layer: WlrLayer.Overlay

            Item {
                id: picture
                anchors.fill: parent
                ScreencopyView {
                    id: shot
                    anchors.fill: parent
                    captureSource: root.frozen ? ice.modelData : null
                    onHasContentChanged: if (hasContent && ++root.captured === Quickshell.screens.length) root.switchNow()
                }
                Hub {
                    anchors.centerIn: parent
                    visible: root.origin === ice.modelData.name && root.oldLook !== null
                    style: root.oldLook?.style ?? {}
                    count: root.oldLook?.count ?? 1
                    active: root.oldLook?.active ?? 0
                    turn: root.spin
                    plate: false
                    sign: shot.hasContent ? 1 : 0                   // the picture has the button without its sign, the turning one fades in on top
                }
            }
            ShaderEffectSource { id: frozenPicture; anchors.fill: parent; sourceItem: picture; hideSource: true; visible: false }
            ShaderEffect {
                anchors.fill: parent
                visible: shot.hasContent
                fragmentShader: Qt.resolvedUrl("hole.frag.qsb")
                property var source: frozenPicture
                property real radius: root.reveal * (ice.far + 160)
                property real px: 1 / Screen.devicePixelRatio
                property vector2d size: Qt.vector2d(width, height)
                property vector2d centre: Qt.vector2d(ice.midX - ice.modelData.x, ice.midY - ice.modelData.y)
            }
        }
    }
}
