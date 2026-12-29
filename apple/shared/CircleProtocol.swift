import Foundation

enum CircleProtocol {
    static let version: UInt8 = 1
    static let maxBody = 160
    static let maxFragment = 20
    static let fragmentHeader = 3
    static let fragmentPayload = 17
    static let envelopeHeader = 53
    static let crcSize = 2
    static let maxEnvelope = envelopeHeader + maxBody + crcSize
    static let idSize = 16

    static let serviceUUID = "93ffdf4a-f206-42e5-a6b5-fc49c2eb31a8"
    static let rxUUID = "bbffe742-54a2-44d4-a6b4-2129abd47330"
    static let txUUID = "9810437d-6b40-4336-8d77-2c30fead8cb9"
    static let cannedReply = "heard you"

    static let kindHello: UInt8 = 0
    static let kindChat: UInt8 = 1
    static let kindGossip: UInt8 = 2
    static let kindReply: UInt8 = 3

    static let flagBroadcast: UInt8 = 0x01
    static let fragStart: UInt8 = 0x01
    static let fragEnd: UInt8 = 0x02
}

struct CircleProtocolError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

struct CircleMessage: Equatable {
    var version: UInt8 = CircleProtocol.version
    var kind: UInt8
    var senderId: Data
    var recipientId: Data
    var messageId: Data
    var body: String
    var broadcast: Bool

    func addressed(to circleId: Data) -> Bool {
        broadcast || recipientId == circleId
    }
}

enum CircleBytes {
    static func crc16(_ data: Data) -> UInt16 {
        var crc: UInt16 = 0xFFFF
        for byte in data {
            crc ^= UInt16(byte) << 8
            for _ in 0..<8 {
                if crc & 0x8000 != 0 {
                    crc = (crc << 1) ^ 0x1021
                } else {
                    crc = crc << 1
                }
            }
        }
        return crc
    }

    static func idToHex(_ raw: Data) -> String {
        let hex = raw.map { String(format: "%02x", $0) }.joined()
        let chars = Array(hex)
        func slice(_ start: Int, _ end: Int) -> String { String(chars[start..<end]) }
        return "\(slice(0, 8))-\(slice(8, 12))-\(slice(12, 16))-\(slice(16, 20))-\(slice(20, 32))"
    }

    static func idFromHex(_ text: String) throws -> Data {
        let cleaned = text.replacingOccurrences(of: "-", with: "").lowercased()
        guard cleaned.count == 32 else { throw CircleProtocolError("circle id must be 32 hex digits") }
        var data = Data()
        var index = cleaned.startIndex
        for _ in 0..<16 {
            let next = cleaned.index(index, offsetBy: 2)
            guard let value = UInt8(cleaned[index..<next], radix: 16) else {
                throw CircleProtocolError("bad hex")
            }
            data.append(value)
            index = next
        }
        return data
    }

    static func randomId() -> Data {
        var bytes = [UInt8](repeating: 0, count: 16)
        for i in 0..<16 { bytes[i] = UInt8.random(in: 0...255) }
        return Data(bytes)
    }

    static func zeroId() -> Data { Data(repeating: 0, count: 16) }

    static func encode(_ message: CircleMessage) throws -> Data {
        guard message.version == CircleProtocol.version else { throw CircleProtocolError("unsupported version") }
        guard [CircleProtocol.kindHello, CircleProtocol.kindChat, CircleProtocol.kindGossip, CircleProtocol.kindReply].contains(message.kind) else {
            throw CircleProtocolError("unknown kind")
        }
        guard message.senderId.count == 16, message.recipientId.count == 16, message.messageId.count == 16 else {
            throw CircleProtocolError("ids must be 16 bytes")
        }
        var flags: UInt8 = 0
        if message.broadcast {
            guard message.recipientId == zeroId() else { throw CircleProtocolError("broadcast recipient must be zero") }
            flags = CircleProtocol.flagBroadcast
        } else if message.recipientId == zeroId() {
            throw CircleProtocolError("recipient is required unless broadcast")
        }
        guard let body = message.body.data(using: .utf8) else { throw CircleProtocolError("body must be utf-8") }
        guard body.count <= CircleProtocol.maxBody else { throw CircleProtocolError("body too long") }
        var payload = Data()
        payload.append(message.version)
        payload.append(message.kind)
        payload.append(flags)
        payload.append(message.senderId)
        payload.append(message.recipientId)
        payload.append(message.messageId)
        payload.append(UInt8(body.count & 0xFF))
        payload.append(UInt8((body.count >> 8) & 0xFF))
        payload.append(body)
        let crc = crc16(payload)
        payload.append(UInt8(crc & 0xFF))
        payload.append(UInt8((crc >> 8) & 0xFF))
        return payload
    }

    static func decode(_ data: Data) throws -> CircleMessage {
        guard data.count >= CircleProtocol.envelopeHeader + CircleProtocol.crcSize else {
            throw CircleProtocolError("envelope too short")
        }
        guard data.count <= CircleProtocol.maxEnvelope else { throw CircleProtocolError("envelope too long") }
        let bodyLen = Int(data[51]) | (Int(data[52]) << 8)
        let expected = CircleProtocol.envelopeHeader + bodyLen + CircleProtocol.crcSize
        guard bodyLen <= CircleProtocol.maxBody, data.count == expected else {
            throw CircleProtocolError("bad body length")
        }
        let given = UInt16(data[data.count - 2]) | (UInt16(data[data.count - 1]) << 8)
        guard crc16(Data(data.prefix(data.count - 2))) == given else { throw CircleProtocolError("bad crc") }
        let version = data[0]
        let kind = data[1]
        let flags = data[2]
        guard version == CircleProtocol.version else { throw CircleProtocolError("unsupported version") }
        guard [CircleProtocol.kindHello, CircleProtocol.kindChat, CircleProtocol.kindGossip, CircleProtocol.kindReply].contains(kind) else {
            throw CircleProtocolError("unknown kind")
        }
        guard flags & ~CircleProtocol.flagBroadcast == 0 else { throw CircleProtocolError("reserved flag bits") }
        let broadcast = flags & CircleProtocol.flagBroadcast != 0
        let sender = Data(data[3..<19])
        let recipient = Data(data[19..<35])
        let messageId = Data(data[35..<51])
        if broadcast && recipient != zeroId() { throw CircleProtocolError("broadcast recipient must be zero") }
        if !broadcast && recipient == zeroId() { throw CircleProtocolError("recipient is required unless broadcast") }
        let rawBody = Data(data[53..<(53 + bodyLen)])
        guard let body = String(data: rawBody, encoding: .utf8) else { throw CircleProtocolError("body must be utf-8") }
        return CircleMessage(version: version, kind: kind, senderId: sender, recipientId: recipient, messageId: messageId, body: body, broadcast: broadcast)
    }

    static func fragment(_ envelope: Data) throws -> [Data] {
        guard !envelope.isEmpty else { throw CircleProtocolError("empty envelope") }
        var fragments: [Data] = []
        var offset = 0
        var seq: UInt8 = 0
        while offset < envelope.count {
            let end = min(offset + CircleProtocol.fragmentPayload, envelope.count)
            let chunk = envelope.subdata(in: offset..<end)
            offset = end
            var flags: UInt8 = 0
            if seq == 0 { flags |= CircleProtocol.fragStart }
            if offset >= envelope.count { flags |= CircleProtocol.fragEnd }
            var fragment = Data([flags, seq, UInt8(chunk.count)])
            fragment.append(chunk)
            fragments.append(fragment)
            if seq == 255 && offset < envelope.count { throw CircleProtocolError("too many fragments") }
            seq &+= 1
        }
        return fragments
    }
}

final class CircleReassembler {
    private var buffer = Data()
    private var nextSeq: UInt8 = 0
    private var open = false

    func reset() {
        buffer = Data()
        nextSeq = 0
        open = false
    }

    func push(_ fragment: Data) throws -> Data? {
        guard fragment.count >= CircleProtocol.fragmentHeader, fragment.count <= CircleProtocol.maxFragment else {
            reset()
            throw CircleProtocolError("bad fragment length")
        }
        let flags = fragment[0]
        let seq = fragment[1]
        let payloadLen = Int(fragment[2])
        if flags & ~(CircleProtocol.fragStart | CircleProtocol.fragEnd) != 0 {
            reset()
            throw CircleProtocolError("reserved fragment bits")
        }
        guard payloadLen >= 1, payloadLen <= CircleProtocol.fragmentPayload, fragment.count == CircleProtocol.fragmentHeader + payloadLen else {
            reset()
            throw CircleProtocolError("bad fragment payload length")
        }
        let payload = fragment.subdata(in: CircleProtocol.fragmentHeader..<fragment.count)
        if flags & CircleProtocol.fragStart != 0 {
            buffer = Data()
            nextSeq = 0
            open = true
        }
        guard open else { throw CircleProtocolError("fragment without start") }
        guard seq == nextSeq else {
            reset()
            throw CircleProtocolError("fragment sequence gap")
        }
        guard buffer.count + payload.count <= CircleProtocol.maxEnvelope else {
            reset()
            throw CircleProtocolError("envelope too long")
        }
        buffer.append(payload)
        nextSeq &+= 1
        if flags & CircleProtocol.fragEnd != 0 {
            let done = buffer
            reset()
            return done
        }
        return nil
    }
}
