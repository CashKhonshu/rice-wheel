import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

// The round button: one small arc per look, the active one in the accent colour.
Item {
    id: hub
    property var style: ({})
    property int count: 1
    property int active: 0
    property real turn: 0
    property bool plate: true
    property real sign: 1
    Behavior on sign { NumberAnimation { duration: 160; easing.type: Easing.InOutQuad } }
    width: 120; height: 120

    RectangularShadow { visible: hub.plate; anchors.fill: disc; radius: 60; blur: 34; offset: Qt.vector2d(0, 12); color: hub.style.shadow ?? "#381a1a22" }
    RectangularShadow { visible: hub.plate; anchors.fill: disc; radius: 60; blur: 8; offset: Qt.vector2d(0, 2); color: hub.style.shadow ?? "#261a1a22" }
    Rectangle { id: disc; visible: hub.plate; anchors.fill: parent; radius: 60; color: hub.style.hub ?? "#ffffff"; border { width: hub.style.rim ? 1 : 0; color: hub.style.rim ?? "transparent" } }
    Repeater {
        model: hub.count
        Shape {
            id: arc
            required property int index
            readonly property real step: 360 / hub.count
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            opacity: hub.sign
            scale: .7 + .3 * hub.sign
            rotation: hub.turn
            ShapePath {
                strokeColor: arc.index === hub.active ? hub.style.accent ?? "#ff4f18" : hub.style.ink ?? "#111113"
                strokeWidth: 5; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                PathAngleArc { centerX: 60; centerY: 60; radiusX: 17; radiusY: 17; startAngle: -90 + (arc.index - .5) * arc.step + 12.6; sweepAngle: arc.step - 25.2 }
            }
        }
    }
}
