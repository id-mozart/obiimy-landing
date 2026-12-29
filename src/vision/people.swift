import Foundation
import Vision
import AppKit
// usage: people <dir>  → one JSON line per image: {"f":..., "humans":n, "hmax":area, "faces":n, "labels":{...}}
let dir = CommandLine.arguments[1]
let files = try FileManager.default.contentsOfDirectory(atPath: dir).filter { $0.hasSuffix(".jpg") }.sorted()
for f in files {
    let url = URL(fileURLWithPath: dir + "/" + f)
    guard let img = NSImage(contentsOf: url), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("{\"f\":\"\(f)\",\"err\":1}"); continue }
    let h = VNDetectHumanRectanglesRequest(); h.upperBodyOnly = false
    let fc = VNDetectFaceRectanglesRequest()
    let cl = VNClassifyImageRequest()
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([h, fc, cl])
    let hs = (h.results ?? []).filter { $0.confidence > 0.3 }
    let hmax = hs.map { Double($0.boundingBox.width * $0.boundingBox.height) }.max() ?? 0
    let faces = (fc.results ?? []).filter { $0.confidence > 0.5 }.count
    var labels: [String: Double] = [:]
    for o in (cl.results ?? []) where ["people", "adult", "woman", "man", "portrait", "child", "clothing", "hand", "neck", "face"].contains(o.identifier) { labels[o.identifier] = Double(o.confidence) }
    let lj = labels.map { "\"\($0.key)\":\(String(format: "%.3f", $0.value))" }.joined(separator: ",")
    print("{\"f\":\"\(f)\",\"humans\":\(hs.count),\"hmax\":\(String(format: "%.3f", hmax)),\"faces\":\(faces),\"labels\":{\(lj)}}")
}
