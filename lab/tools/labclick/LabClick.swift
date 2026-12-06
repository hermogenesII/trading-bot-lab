// LabClick — a real .app bundle that can request Accessibility and post
// mouse/keyboard events to cTrader.
//
// Why a bundle: macOS 26+ only registers Accessibility requestors that are
// proper app bundles launched by LaunchServices. A bare CLI binary gets no
// prompt and no row in System Settings.
//
// Usage (from the bundle):
//   LabClick request           show the system Accessibility prompt
//   LabClick status            log AX/CG permission state
//   LabClick click X Y         move + left click at global screen points
//   LabClick move X Y
//   LabClick key <keycode> [cmd|shift|alt|ctrl]
//   LabClick type <text>

import AppKit
import ApplicationServices
import CoreGraphics
import Foundation

let home = NSHomeDirectory()
let logURL = URL(fileURLWithPath: home).appendingPathComponent("cAlgo/LabClick.log")

func log(_ message: String) {
    let stamp = ISO8601DateFormatter().string(from: Date())
    let line = "\(stamp)\t\(message)\n"
    do {
        try FileManager.default.createDirectory(
            at: URL(fileURLWithPath: home).appendingPathComponent("cAlgo"),
            withIntermediateDirectories: true)
        if let handle = try? FileHandle(forWritingTo: logURL) {
            handle.seekToEndOfFile()
            handle.write(line.data(using: .utf8)!)
            handle.closeFile()
        } else {
            try line.write(to: logURL, atomically: true, encoding: .utf8)
        }
    } catch { }
    print(message)
}

func permissionState() -> String {
    "AX=\(AXIsProcessTrusted()) CGPost=\(CGPreflightPostEventAccess()) CGListen=\(CGPreflightListenEventAccess())"
}

func postClick(_ point: CGPoint) {
    CGWarpMouseCursorPosition(point)
    usleep(200_000)
    let source = CGEventSource(stateID: .hidSystemState)
    CGEvent(mouseEventSource: source, mouseType: .mouseMoved,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
    usleep(60_000)
    CGEvent(mouseEventSource: source, mouseType: .leftMouseDown,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
    usleep(90_000)
    CGEvent(mouseEventSource: source, mouseType: .leftMouseUp,
            mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
}

func postKey(_ code: CGKeyCode, flags: CGEventFlags) {
    let source = CGEventSource(stateID: .hidSystemState)
    let down = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true)
    let up = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: false)
    down?.flags = flags
    up?.flags = flags
    down?.post(tap: .cghidEventTap)
    usleep(40_000)
    up?.post(tap: .cghidEventTap)
}

func postText(_ text: String) {
    let source = CGEventSource(stateID: .hidSystemState)
    for scalar in text.utf16 {
        var unit = scalar
        let down = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: true)
        down?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &unit)
        down?.post(tap: .cghidEventTap)
        let up = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: false)
        up?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &unit)
        up?.post(tap: .cghidEventTap)
    }
}

let args = Array(CommandLine.arguments.dropFirst())
guard let command = args.first else {
    print("usage: LabClick request|status|click|move|key|type ...")
    exit(2)
}

switch command {
case "request":
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    NSApp.activate(ignoringOtherApps: true)
    let trusted = AXIsProcessTrustedWithOptions(
        [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary)
    let cg = CGRequestPostEventAccess()
    log("request AX=\(trusted) CGRequest=\(cg) \(permissionState())")
    RunLoop.current.run(until: Date().addingTimeInterval(4))

case "status":
    log("status \(permissionState())")

case "click":
    guard args.count >= 3, let x = Double(args[1]), let y = Double(args[2]) else { exit(2) }
    postClick(CGPoint(x: x, y: y))
    log("click \(x) \(y) \(permissionState())")

case "move":
    guard args.count >= 3, let x = Double(args[1]), let y = Double(args[2]) else { exit(2) }
    CGWarpMouseCursorPosition(CGPoint(x: x, y: y))
    log("move \(x) \(y)")

case "key":
    guard args.count >= 2, let code = UInt16(args[1]) else { exit(2) }
    var flags: CGEventFlags = []
    if args.count >= 3 {
        for mod in args[2...] {
            switch mod {
            case "cmd": flags.insert(.maskCommand)
            case "shift": flags.insert(.maskShift)
            case "alt": flags.insert(.maskAlternate)
            case "ctrl": flags.insert(.maskControl)
            default: break
            }
        }
    }
    postKey(CGKeyCode(code), flags: flags)
    log("key \(code) \(flags.rawValue) \(permissionState())")

case "type":
    let text = args.dropFirst().joined(separator: " ")
    postText(text)
    log("type \(text.count) chars \(permissionState())")

default:
    print("unknown command \(command)")
    exit(2)
}
