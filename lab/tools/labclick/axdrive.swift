// axdrive — inspect and drive cTrader through the Accessibility API.
//
// The macOS 27 grant is destination-scoped: this process may use AX on cTrader
// even though global CGEventPost is still denied. AX can press buttons, switch
// tabs and set fields, which is all the lab needs.
//
// Usage:
//   axdrive dump [maxDepth]        print the AX tree of cTrader's windows
//   axdrive find <text>            print nodes whose title/value/description match
//   axdrive press <path>           press the node at a 0/2/1-style path
//   axdrive press-text <text>      press the first matching pressable node
//   axdrive set <path> <value>     set AXValue on a node
//   axdrive focus                  bring cTrader to the front

import AppKit
import ApplicationServices
import Foundation

let defaultBundleIDs = ["com.spotware.ctmac", "com.spotware.ctrader"]

// The driver is not cTrader-specific any more: any app that exposes an AX tree
// can be walked with AXDRIVE_APP=<bundle id>. Default stays cTrader so every
// existing invocation keeps working.
func targetApp() -> NSRunningApplication? {
    let env = ProcessInfo.processInfo.environment["AXDRIVE_APP"]
    let bundleIDs = env.map { [$0] } ?? defaultBundleIDs
    for id in bundleIDs {
        if let app = NSRunningApplication.runningApplications(withBundleIdentifier: id).first {
            return app
        }
    }
    return nil
}

func ctraderApp() -> NSRunningApplication? { targetApp() }

func attr(_ element: AXUIElement, _ name: String) -> Any? {
    var value: CFTypeRef?
    let err = AXUIElementCopyAttributeValue(element, name as CFString, &value)
    guard err == .success else { return nil }
    return value
}

func text(_ element: AXUIElement, _ name: String) -> String? {
    guard let value = attr(element, name) else { return nil }
    if let s = value as? String { return s }
    if let n = value as? NSNumber { return n.stringValue }
    return nil
}

func children(_ element: AXUIElement) -> [AXUIElement] {
    (attr(element, kAXChildrenAttribute as String) as? [AXUIElement]) ?? []
}

func actions(_ element: AXUIElement) -> [String] {
    var names: CFArray?
    let err = AXUIElementCopyActionNames(element, &names)
    guard err == .success, let list = names as? [String] else { return [] }
    return list
}

func describe(_ element: AXUIElement) -> String {
    let role = text(element, kAXRoleAttribute as String) ?? "?"
    let subrole = text(element, kAXSubroleAttribute as String) ?? ""
    let title = text(element, kAXTitleAttribute as String) ?? ""
    let desc = text(element, kAXDescriptionAttribute as String) ?? ""
    let value = text(element, kAXValueAttribute as String) ?? ""
    let ident = text(element, kAXIdentifierAttribute as String) ?? ""
    let acts = actions(element).joined(separator: ",")
    var parts = [role]
    if !subrole.isEmpty { parts.append("sub=\(subrole)") }
    if !title.isEmpty { parts.append("title=\"\(title)\"") }
    if !desc.isEmpty { parts.append("desc=\"\(desc)\"") }
    if !value.isEmpty { parts.append("value=\"\(value.prefix(80))\"") }
    if !ident.isEmpty { parts.append("id=\(ident)") }
    if !acts.isEmpty { parts.append("actions=[\(acts)]") }
    return parts.joined(separator: " ")
}

func frame(_ element: AXUIElement) -> String {
    var point = CGPoint.zero
    var size = CGSize.zero
    if let rawP = attr(element, kAXPositionAttribute as String),
       let rawS = attr(element, kAXSizeAttribute as String) {
        let p = rawP as! AXValue
        let s = rawS as! AXValue
        if AXValueGetType(p) == .cgPoint, AXValueGetValue(p, .cgPoint, &point),
           AXValueGetType(s) == .cgSize, AXValueGetValue(s, .cgSize, &size) {
            return "@\(Int(point.x)),\(Int(point.y)) \(Int(size.width))x\(Int(size.height))"
        }
    }
    return ""
}

func at(_ root: AXUIElement, _ path: String) -> AXUIElement? {
    var node = root
    for part in path.split(separator: "/") where !part.isEmpty {
        guard let index = Int(part), index < children(node).count else { return nil }
        node = children(node)[index]
    }
    return node
}

func dump(_ element: AXUIElement, path: String, depth: Int, maxDepth: Int) {
    let indent = String(repeating: "  ", count: depth)
    print("\(indent)\(path)  \(describe(element)) \(frame(element))")
    if depth >= maxDepth { return }
    for (i, child) in children(element).enumerated() {
        dump(child, path: path.isEmpty ? "\(i)" : "\(path)/\(i)", depth: depth + 1, maxDepth: maxDepth)
    }
}

func walk(_ element: AXUIElement, path: String, visit: (AXUIElement, String) -> Bool) -> Bool {
    if visit(element, path) { return true }
    for (i, child) in children(element).enumerated() {
        if walk(child, path: path.isEmpty ? "\(i)" : "\(path)/\(i)", visit: visit) { return true }
    }
    return false
}

func containsText(_ element: AXUIElement, _ needle: String, depth: Int = 0) -> Bool {
    if depth > 12 { return false }
    for name in [kAXTitleAttribute as String, kAXDescriptionAttribute as String, kAXValueAttribute as String] {
        if let value = text(element, name), value.caseInsensitiveCompare(needle) == .orderedSame {
            return true
        }
    }
    for child in children(element) {
        if containsText(child, needle, depth: depth + 1) { return true }
    }
    return false
}

func findPluginRow(_ root: AXUIElement, _ name: String) -> AXUIElement? {
    var found: AXUIElement?
    _ = walk(root, path: "") { element, _ in
        if text(element, kAXRoleAttribute as String) == "AXRow", containsText(element, name) {
            found = element
            return true
        }
        return false
    }
    return found
}

func findSwitch(_ row: AXUIElement) -> AXUIElement? {
    var found: AXUIElement?
    _ = walk(row, path: "") { element, _ in
        let subrole = text(element, kAXSubroleAttribute as String)
        if subrole == kAXSwitchSubrole as String { found = element; return true }
        return false
    }
    return found
}

func pressSwitch(_ element: AXUIElement) {
    _ = AXUIElementPerformAction(element, kAXPressAction as CFString)
}


guard let app = ctraderApp() else {
    print("target app not running")
    exit(3)
}

let axApp = AXUIElementCreateApplication(app.processIdentifier)

// Every walk of cTrader's tree crosses dozens of remote calls. Without a bound
// a single unresponsive window (a modal sheet, a backtest mid-run) blocks each
// call for the system default of several seconds, and a whole walk can hang for
// minutes. Fail fast instead: a missing node is a retry, a hung driver is not.
if let seconds = ProcessInfo.processInfo.environment["AXDRIVE_TIMEOUT"],
   let value = Float(seconds) {
    AXUIElementSetMessagingTimeout(axApp, value)
}

var windowsValue: CFTypeRef?
let winErr = AXUIElementCopyAttributeValue(axApp, kAXWindowsAttribute as CFString, &windowsValue)
guard winErr == .success else {
    print("AX access denied: \(winErr.rawValue)")
    exit(4)
}

let windows = (windowsValue as? [AXUIElement]) ?? []
let args = Array(CommandLine.arguments.dropFirst())
let command = args.first ?? "dump"

switch command {
case "focus":
    app.activate(options: [.activateAllWindows, .activateIgnoringOtherApps])
    print("focused \(app.localizedName ?? "cTrader")")

case "action":
    guard args.count > 2 else { exit(2) }
    guard let element = windows.compactMap({ at($0, args[1]) }).first else {
        print("no node at \(args[1])")
        exit(2)
    }
    let err = AXUIElementPerformAction(element, args[2] as CFString)
    print("action \(args[2]) result: \(err.rawValue)")

case "select":
    guard args.count > 1 else { exit(2) }
    guard let element = windows.compactMap({ at($0, args[1]) }).first else {
        print("no node at \(args[1])")
        exit(2)
    }
    let err = AXUIElementSetAttributeValue(element, kAXSelectedAttribute as CFString, kCFBooleanTrue)
    print("select result: \(err.rawValue)")

case "toggle-plugin":
    guard args.count > 1 else { exit(2) }
    let name = args[1]
    var window: AXUIElement?
    for candidate in windows {
        if findPluginRow(candidate, name) != nil { window = candidate; break }
    }
    guard let root = window else {
        print("plugin row not found: \(name)")
        exit(2)
    }

    func switchNow() -> AXUIElement? {
        guard let row = findPluginRow(root, name) else { return nil }
        return findSwitch(row)
    }

    guard let first = switchNow() else {
        print("switch not found for \(name)")
        exit(2)
    }
    let initial = text(first, kAXValueAttribute as String) ?? "0"
    print("plugin \(name): switch currently \(initial)")

    // A transition OFF -> ON is what triggers the access-request sheet. If the
    // switch is already ON, cycle it OFF and then back ON. Re-find the switch
    // after every press: the row is rebuilt when its warning icon changes.
    if initial == "1" {
        pressSwitch(first)
        usleep(1_500_000)
    }

    guard let second = switchNow() else {
        print("switch disappeared after first press")
        exit(2)
    }
    pressSwitch(second)

    usleep(500_000)
    let final = switchNow().flatMap { text($0, kAXValueAttribute as String) } ?? "?"
    print("plugin \(name): switch now \(final)")
    if final != "1" {
        print("could not leave the switch ON")
        exit(2)
    }
    print("toggled \(name)")

case "sheet-allow":
    var allowed = false
    for window in windows {
        _ = walk(window, path: "") { element, _ in
            let ident = text(element, kAXIdentifierAttribute as String) ?? ""
            if ident == "RequestAccessRightsWindow_AllowButton" {
                _ = AXUIElementPerformAction(element, kAXPressAction as CFString)
                allowed = true
                return true
            }
            return false
        }
        if allowed { break }
    }
    print(allowed ? "allowed" : "no-request-sheet")
    if !allowed { exit(2) }

case "dumpat":
    guard args.count > 1 else { exit(2) }
    let depth = args.count > 2 ? Int(args[2]) ?? 8 : 8
    guard let node = windows.compactMap({ at($0, args[1]) }).first else {
        print("no node at \(args[1])")
        exit(2)
    }
    dump(node, path: args[1], depth: 0, maxDepth: depth)

case "dump":
    let depth = args.count > 1 ? Int(args[1]) ?? 6 : 6
    for (i, window) in windows.enumerated() {
        dump(window, path: "w\(i)", depth: 0, maxDepth: depth)
    }

case "find":
    guard args.count > 1 else { exit(2) }
    let needle = args.dropFirst().joined(separator: " ").lowercased()
    for window in windows {
        _ = walk(window, path: "") { element, path in
            let hay = [text(element, kAXTitleAttribute as String) ?? "",
                       text(element, kAXDescriptionAttribute as String) ?? "",
                       text(element, kAXValueAttribute as String) ?? ""]
                .joined(separator: " ").lowercased()
            if hay.contains(needle) {
                print("\(path)  \(describe(element)) \(frame(element))")
            }
            return false
        }
    }

case "press", "press-text":
    let target: AXUIElement?
    if command == "press" {
        guard args.count > 1 else { exit(2) }
        target = windows.compactMap { at($0, args[1]) }.first
        if target == nil { print("no node at path \(args[1])"); exit(2) }
    } else {
        guard args.count > 1 else { exit(2) }
        let needle = args.dropFirst().joined(separator: " ").lowercased()
        var found: AXUIElement?
        var foundPath = ""
        for window in windows {
            _ = walk(window, path: "") { element, path in
                let hay = [text(element, kAXTitleAttribute as String) ?? "",
                           text(element, kAXDescriptionAttribute as String) ?? "",
                           text(element, kAXValueAttribute as String) ?? ""]
                    .joined(separator: " ").lowercased()
                if hay.contains(needle), actions(element).contains(kAXPressAction as String) {
                    found = element
                    foundPath = path
                    return true
                }
                return false
            }
            if found != nil { break }
        }
        if found == nil { print("no pressable node matching \(needle)"); exit(2) }
        print("pressing \(foundPath)  \(describe(found!))")
        target = found
    }
    if let element = target {
        let err = AXUIElementPerformAction(element, kAXPressAction as CFString)
        print("press result: \(err.rawValue)")
    }

case "focused-set":
    guard args.count > 1 else { exit(2) }
    guard let element = windows.compactMap({ at($0, args[1]) }).first else { exit(2) }
    let err = AXUIElementSetAttributeValue(element, kAXFocusedAttribute as CFString, kCFBooleanTrue)
    print("focused-set result: \(err.rawValue)")

case "press-id":
    guard args.count > 1 else { exit(2) }
    let needle = args[1]
    var hit: AXUIElement?
    for window in windows {
        _ = walk(window, path: "") { element, _ in
            let ident = text(element, kAXIdentifierAttribute as String) ?? ""
            if ident.contains(needle), actions(element).contains(kAXPressAction as String) {
                hit = element
                return true
            }
            return false
        }
        if hit != nil { break }
    }
    if let element = hit {
        let err = AXUIElementPerformAction(element, kAXPressAction as CFString)
        print("press-id result: \(err.rawValue)")
    } else {
        print("no pressable node with id containing \(needle)")
        exit(2)
    }

case "set":
    guard args.count > 2 else { exit(2) }
    guard let element = windows.compactMap({ at($0, args[1]) }).first else { exit(2) }
    let err = AXUIElementSetAttributeValue(element, kAXValueAttribute as CFString, args[2] as CFString)
    print("set result: \(err.rawValue)")

default:
    print("unknown command")
    exit(2)
}
