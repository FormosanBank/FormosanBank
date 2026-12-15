#!/usr/bin/env swift
import AppKit
import Foundation
import Vision

struct OCRLine: Codable {
    let text: String
    let confidence: Float
    let x: Double
    let y: Double
    let width: Double
    let height: Double
}

func fail(_ message: String) -> Never {
    fputs(message + "\n", stderr)
    exit(1)
}

var imagePath: String?
var outputJSON = false
var languageCorrection = false
var language: String?
var index = 1

while index < CommandLine.arguments.count {
    let argument = CommandLine.arguments[index]
    if argument == "--json" {
        outputJSON = true
        index += 1
    } else if argument == "--language-correction" {
        languageCorrection = true
        index += 1
    } else if argument == "--language" {
        guard index + 1 < CommandLine.arguments.count else {
            fail("--language requires a BCP-47 language tag")
        }
        language = CommandLine.arguments[index + 1]
        index += 2
    } else if imagePath == nil {
        imagePath = argument
        index += 1
    } else {
        fail("Unexpected argument: \(argument)")
    }
}

guard let imagePath else {
    fail("Usage: vision_ocr [--json] [--language-correction] [--language <tag>] <image-path>")
}

let imageURL = URL(fileURLWithPath: imagePath)
guard let image = NSImage(contentsOf: imageURL) else {
    fail("Could not load image: \(imageURL.path)")
}

var imageRect = NSRect(origin: .zero, size: image.size)
guard let cgImage = image.cgImage(forProposedRect: &imageRect, context: nil, hints: nil) else {
    fail("Could not create CGImage for: \(imageURL.path)")
}

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = languageCorrection
request.recognitionLanguages = [language ?? "en-US"]
request.minimumTextHeight = 0.01

let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
try handler.perform([request])

let observations = request.results ?? []
let sorted = observations.sorted {
    if abs($0.boundingBox.maxY - $1.boundingBox.maxY) > 0.01 {
        return $0.boundingBox.maxY > $1.boundingBox.maxY
    }
    return $0.boundingBox.minX < $1.boundingBox.minX
}

let lines = sorted.compactMap { observation -> OCRLine? in
    guard let candidate = observation.topCandidates(1).first else {
        return nil
    }
    let box = observation.boundingBox
    return OCRLine(
        text: candidate.string,
        confidence: candidate.confidence,
        x: box.origin.x,
        y: box.origin.y,
        width: box.size.width,
        height: box.size.height
    )
}

if outputJSON {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    guard let data = try? encoder.encode(lines),
          let json = String(data: data, encoding: .utf8) else {
        fail("Could not encode OCR results as JSON")
    }
    print(json)
} else {
    for line in lines {
        print(line.text)
    }
}
