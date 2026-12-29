# Circle protocol, version 1

This is the byte-level contract for the first circle slice. Nearby instances discover each other over Bluetooth Low Energy, exchange short messages, and remember what they received. Silence, a missing reply, and a disconnect are normal outcomes.

Messages in this version are **plaintext**. A nearby device that can connect can read the body. Stock Tufty firmware cannot pair or encrypt the link. This protocol does not hide a message from nearby scanners.

Android is out of scope. The choices below are the ones a later Android app can join without a format change: discovery is a service UUID, payloads fragment to 20 bytes, peer ids live inside the message, and the envelope carries a protocol version.

## Constants

| Name | Value |
| --- | --- |
| Protocol version | `1` |
| Service UUID | `93ffdf4a-f206-42e5-a6b5-fc49c2eb31a8` |
| RX characteristic | `bbffe742-54a2-44d4-a6b4-2129abd47330` |
| TX characteristic | `9810437d-6b40-4336-8d77-2c30fead8cb9` |
| Default fragment size | 20 bytes |
| Fragment header | 3 bytes |
| Fragment payload | 17 bytes |
| Envelope header | 53 bytes |
| CRC | 2 bytes |
| Maximum body | 160 bytes |
| Maximum envelope | 215 bytes |
| Circle id | 16 bytes |
| Message id | 16 bytes |

UUIDs are written in the usual 8-4-4-4-12 hex form. On the air, a 128-bit UUID in an advertisement is little-endian.

## Discovery

An instance that is powered and running circle advertises the service UUID as a complete list of 128-bit service UUIDs. The advertisement is connectable.

Discovery uses that service UUID. It does not use a Bluetooth name, manufacturer data, or a Bluetooth address. Addresses rotate and are only a handle for the current connection.

The Mac and both badges advertise and scan whenever they are powered and the circle process or badge app is running. Put the badges on USB power if they must stay findable.

The iPhone uses the state it is in:

- Foreground: scan for the service UUID, and advertise when the app is allowed to.
- Backgrounded after the user opened it: keep a scan filtered to the service UUID, store a message if a Bluetooth wake happens, and do not load a model.
- Force-quit, Bluetooth off, or not yet opened: the phone is absent. The Mac and the badges keep looking for each other.

A backgrounded iPhone is a poor advertiser. Other circles must not depend on finding it.

Each instance holds one Bluetooth connection at a time in this slice. The badge firmware allows one connection. Connect, exchange, disconnect. A failed connect is not retried forever.

## GATT

The peripheral is the GATT server.

| Characteristic | Properties | Direction |
| --- | --- | --- |
| RX | Write, Write Without Response | Central writes fragments to the peripheral |
| TX | Notify | Peripheral notifies fragments to the central |

After connecting, the central discovers the service, subscribes to TX notifications by writing `01 00` to the Client Characteristic Configuration descriptor, then writes the outbound envelope as fragments on RX.

Either role may send. The central sends by writing RX. The peripheral sends by notifying TX. A reply uses the same envelope and the same fragmentation.

Every fragment is at most 20 bytes, even if a later MTU exchange reports a larger size. A larger MTU is unused in this version.

## Fragment

```
offset  size  field
0       1     flags
1       1     seq
2       1     payload_len
3       n     payload
```

`flags` bit 0 is START. Bit 1 is END. Bits 2–7 are reserved and must be 0.

`seq` starts at 0 on START and increases by 1 for each following fragment of the same envelope.

`payload_len` is 1 to 17 and must equal the number of payload bytes in this fragment. The fragment length is `3 + payload_len` and must be at most 20.

A one-fragment envelope sets both START and END, with `seq` 0.

Reassembly rules:

- START clears any partial envelope and expects `seq` 0.
- A fragment that is not START is accepted only when a partial envelope is open and `seq` is the next expected value.
- END finishes the envelope. The reassembled bytes are then parsed.
- A gap, a reserved flag bit, a bad length, or an envelope longer than 215 bytes drops the partial buffer.
- An incomplete envelope is dropped on disconnect. There is no resume.

No reply is required after a fragment, including the last one.

## Envelope

All multi-byte integers are little-endian.

```
offset  size  field
0       1     version
1       1     kind
2       1     flags
3       16    sender_id
19      16    recipient_id
35      16    message_id
51      2     body_len
53      n     body
53+n    2     crc16
```

`version` is `1`. Any other version is dropped.

`kind`:

| Value | Name | Meaning |
| --- | --- | --- |
| 0 | hello | Presence. Body is a short role label: `mac`, `iphone`, or `badge`. |
| 1 | chat | A short message meant for a nearby circle. |
| 2 | gossip | A short message a receiver may store, and a model may later choose to relay. |
| 3 | reply | A response to an earlier message. |

`flags` bit 0 means broadcast. When it is set, `recipient_id` must be 16 zero bytes. When it is clear, `recipient_id` is the intended circle. Other flag bits must be 0.

`sender_id`, `recipient_id`, and `message_id` are 16 raw bytes. Display them as lowercase hex UUID strings. They are not Bluetooth addresses. An instance creates its circle id once, from 16 random bytes, and keeps it.

`body` is UTF-8. `body_len` is the byte length, from 0 to 160. The body must be valid UTF-8. An empty body is allowed for hello.

`crc16` is CRC-16/CCITT-FALSE over every byte before the CRC: polynomial `0x1021`, initial value `0xFFFF`, no reflection, no final xor. The CRC is stored little-endian.

A receiver drops an envelope when the version, kind, flags, length, UTF-8, or CRC is wrong. A dropped envelope is not stored and does not get a reply.

A receiver that already stored the same `message_id` ignores the duplicate. A duplicate is not an error.

A message whose `recipient_id` is neither broadcast nor this circle's id is stored only if the local policy says to keep overheard traffic. The first slice stores a message addressed to this circle or broadcast, and drops a message addressed to someone else.

## Who replies

No reply is success. A sender does not wait forever, and a missing reply is not a protocol error.

A badge cannot run a model. Its rule is fixed:

- Store every accepted message.
- Do not relay.
- If the kind is `chat` or `gossip` and the body contains `?`, send one `reply` whose body is `heard you`.
- Otherwise stay silent.
- A `hello` or a `reply` never triggers the canned reply.

The Mac, and the iPhone while the app can run a model, use a reasoner. The reasoner receives the incoming message and recent stored messages, and returns:

- whether to reply
- the reply text, at most 160 UTF-8 bytes
- whether to relay a gossip message to other nearby circles
- whether the message should be hidden from nearby scanners

If the reasoner asks to hide a message, the instance ignores that request. This protocol carries a plaintext body, and the instance must not claim the message is hidden.

If no model file is present, the reasoner is a stub with that same interface. The stub replies with `heard you` only when a `chat` or `gossip` body contains `?`, does not relay, and does not ask to hide.

A reply is addressed to the original sender, uses a new message id, and sets kind `reply`. The reply body is the text the policy chose.

## Store

Each instance remembers messages it received. There is no durable chat group and no shared membership.

The store keeps a bounded history. A duplicate `message_id` is not stored twice. The badge keeps one file, because its writable volume is small and shared.

## What this version does not do

- It does not encrypt, pair, or bond.
- It does not hide a body from a nearby scanner.
- It does not use L2CAP, classic Bluetooth, or Wi-Fi.
- It does not put a model on the badge.
- It does not restart the iPhone app. The user opens the app.

## Test vectors

The shared tests encode and decode these cases without hardware. `protocol/vectors.json` is generated from the Python implementation and is the byte reference for the Swift and MicroPython copies.

A hello from circle `00112233-4455-6677-8899-aabbccddeeff` with message id `01020304-0506-0708-090a-0b0c0d0e0f10` and body `badge` is one envelope. Fragmented at 20 bytes, it becomes several START/middle/END fragments whose payload bytes concatenate back to that envelope.
