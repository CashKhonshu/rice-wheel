import QtQuick
import Quickshell
import Quickshell.Io
import qs.Common
import qs.Modules.Plugins

DesktopPluginComponent {
    id: root
    minWidth: 200
    minHeight: 130
    property real defaultWidth: 320
    property real defaultHeight: 260

    property var usage: null
    // Everything is sized off the 320-wide design; its natural height grows when the icon is taller than the header text (~36px).
    readonly property real designHeight: 260 + Math.max(0, (customIcon.visible ? iconSize : 36) - 36)
    readonly property real s: Math.max(0.5, Math.min(widgetWidth / 320, widgetHeight / designHeight))
    // The look: paper card on light looks, clear on Liquid Glass, dark on the others.
    readonly property bool paper: Theme.isLightMode
    readonly property bool glass: look.text().trim() === "glass"
    FileView {
        id: look
        path: Quickshell.env("HOME") + "/.local/state/rice-theme"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
    }
    readonly property color ink: paper ? "#111113" : "#FFFFFF"
    function soft(alpha) { return Qt.rgba(ink.r, ink.g, ink.b, alpha); }
    // Size of icon.png in px at normal scale (it still grows/shrinks with the widget).
    property real iconSize: 70
    readonly property color accent: paper ? "#FF4F18" : "#FF8A3D"

    function fmt(n) {
        if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
        if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
        if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
        return String(n ?? 0);
    }
    function resetIn(iso) {
        if (!iso) return "";
        const m = Math.max(0, Math.round((Date.parse(iso) - Date.now()) / 60000));
        return m >= 1440 ? `resets in ${Math.floor(m / 1440)}d ${Math.floor(m % 1440 / 60)}h`
                         : `resets in ${Math.floor(m / 60)}h ${m % 60}m`;
    }

    Process {
        id: proc
        command: [Qt.resolvedUrl("usage.sh").toString().replace("file://", "")]
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.usage = JSON.parse(text); } catch (e) { console.warn("claudeUsage: bad output", text); }
            }
        }
    }
    Timer { interval: 60000; running: true; repeat: true; triggeredOnStart: true; onTriggered: proc.running = true }

    // Card with a hairline border.
    Rectangle {
        anchors.fill: parent
        radius: Theme.cornerRadius * root.s
        color: root.paper ? "#FFFFFF" : root.glass ? Qt.rgba(0.09, 0.09, 0.10, 0.14) : Qt.rgba(0.04, 0.04, 0.05, 0.62)
        border.width: 1
        border.color: root.soft(root.paper ? 0.08 : root.glass ? 0.28 : 0.18)
    }

    // Drop an icon.png into this folder to replace the crab.
    Image {
        id: customIcon
        source: Qt.resolvedUrl("clawd.png")
        width: root.iconSize * root.s
        height: width
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 20 * root.s
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        visible: status === Image.Ready
    }

    // Pinch: original static pixel crab (fallback when there is no icon.png).
    Item {
        id: crab
        visible: customIcon.status !== Image.Ready
        readonly property var pixels: [".XX.......XX.", "X.X.......X.X", ".XX..X.X..XX.", "..X..X.X..X..", "..XXXXXXXXX..", ".XXXXXXXXXXX.", ".XXXXXXXXXXX.", "..X.X...X.X..", ".X..X...X..X."]
        readonly property real px: 4 * root.s
        width: 13 * px
        height: 9 * px
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 20 * root.s
        Repeater {
            model: 117
            Rectangle {
                readonly property int r: Math.floor(index / 13)
                readonly property int c: index % 13
                x: c * crab.px; y: r * crab.px
                width: crab.px; height: crab.px
                color: root.accent
                visible: crab.pixels[r][c] === "X"
            }
        }
    }

    component Meter: Column {
        id: meter
        property string label
        property var limit
        readonly property real pct: limit?.utilization ?? 0
        width: parent.width
        spacing: 6 * root.s
        Item {
            width: parent.width
            height: big.height
            Text {
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 4 * root.s
                text: meter.label
                color: root.soft(0.72)
                font.pixelSize: 10 * root.s
                font.letterSpacing: 2.5 * root.s
                font.weight: Font.Medium
            }
            Text {
                id: big
                anchors.right: parent.right
                text: meter.limit ? Math.round(meter.pct) + "%" : "—"
                color: root.ink
                font.pixelSize: 26 * root.s
                font.weight: Font.Light
            }
        }
        Rectangle {
            width: parent.width; height: Math.max(2, 3 * root.s); radius: height / 2
            color: root.soft(root.paper ? 0.1 : 0.2)
            Rectangle {
                width: parent.width * Math.min(meter.pct, 100) / 100; height: parent.height; radius: height / 2
                color: meter.pct >= 90 ? Theme.error : meter.pct >= 75 ? root.accent : root.ink
                Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
            }
        }
        Text {
            text: root.resetIn(meter.limit?.resets_at)
            color: root.soft(0.6)
            font.pixelSize: 10 * root.s
        }
    }

    Column {
        anchors.fill: parent
        anchors.margins: 20 * root.s
        spacing: 14 * root.s

        Column {
            spacing: 2 * root.s
            // Reserve the icon's height so the meters flow below it instead of under it.
            height: Math.max(implicitHeight, customIcon.visible ? customIcon.height : crab.height)
            Text { text: "CLAUDE"; color: root.ink; font.pixelSize: 15 * root.s; font.letterSpacing: 5 * root.s; font.weight: Font.DemiBold }
            Text {
                text: root.usage && !root.usage.ok ? "limits unavailable" : "usage"
                color: root.usage && !root.usage.ok ? root.accent : root.soft(0.6)
                font.pixelSize: 10 * root.s; font.letterSpacing: 1.5 * root.s
            }
        }
        Meter { label: "SESSION"; limit: root.usage?.session }
        Meter { label: "WEEKLY"; limit: root.usage?.week }
        Text {
            width: parent.width
            elide: Text.ElideRight
            color: root.soft(0.72)
            font.pixelSize: 10 * root.s
            font.letterSpacing: 1 * root.s
            textFormat: Text.StyledText
            text: root.usage?.tokens ? `<font color="${root.ink}">${root.fmt(root.usage.tokens.total)}</font> tokens  ·  <font color="${root.ink}">${root.fmt(root.usage.tokens.today)}</font> today` : ""
        }
    }
}
