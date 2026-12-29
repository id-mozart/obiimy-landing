import Foundation
import Vision
import AppKit
// usage: people <dir>  → one JSON line per image: {"f":..., "humans":n, "hmax":area, "faces":n, "fbox":[x0,y0,x1,y1], "labels":{...}}
// fbox: the union of the faces, 0…1 from the top left (29.12.2026, the crop of square photos on the model: src/shopify_focus.py)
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
    let fr = (fc.results ?? []).filter { $0.confidence > 0.5 }
    let faces = fr.count
    var fbox = ""
    if !fr.isEmpty {
        let x0 = fr.map { Double($0.boundingBox.minX) }.min()!, x1 = fr.map { Double($0.boundingBox.maxX) }.max()!
        let y0 = 1 - fr.map { Double($0.boundingBox.maxY) }.max()!, y1 = 1 - fr.map { Double($0.boundingBox.minY) }.min()!
        fbox = ",\"fbox\":[" + [x0, y0, x1, y1].map { String(format: "%.3f", $0) }.joined(separator: ",") + "]"
    }
    var labels: [String: Double] = [:]
    for o in (cl.results ?? []) where ["people", "adult", "woman", "man", "portrait", "child", "clothing", "hand", "neck", "face"].contains(o.identifier) { labels[o.identifier] = Double(o.confidence) }
    let lj = labels.map { "\"\($0.key)\":\(String(format: "%.3f", $0.value))" }.joined(separator: ",")
    print("{\"f\":\"\(f)\",\"humans\":\(hs.count),\"hmax\":\(String(format: "%.3f", hmax)),\"faces\":\(faces)\(fbox),\"labels\":{\(lj)}}")
}
