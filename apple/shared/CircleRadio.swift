import CoreBluetooth
import Foundation

protocol CircleRadioDelegate: AnyObject {
    func circleRadioDidUpdate()
}

/// BLE central and peripheral for one circle instance.
/// One outbound connection at a time. No reply is a normal result.
final class CircleRadio: NSObject, CBCentralManagerDelegate, CBPeripheralManagerDelegate, CBPeripheralDelegate {
    weak var delegate: CircleRadioDelegate?
    let store: CircleStore
    let roleLabel: String
    var canRunModel: Bool
    private let reasoner: CircleReasoner

    private var central: CBCentralManager!
    private var peripheralManager: CBPeripheralManager!
    private var rxCharacteristic: CBMutableCharacteristic?
    private var txCharacteristic: CBMutableCharacteristic?

    private var seenPeripherals: [UUID: CBPeripheral] = [:]
    private var connected: CBPeripheral?
    private var remoteRX: CBCharacteristic?
    private var remoteTX: CBCharacteristic?
    private var outbound: [Data] = []
    private var writing = false
    private var notifyQueue: [Data] = []
    private var subscribedCentral: CBCentral?
    private let reassembler = CircleReassembler()
    private var pendingChat: String?
    private var exchangeTimer: Timer?
    private var helloTimer: Timer?
    private(set) var status = "starting"
    private var readyToScan = false
    private var readyToAdvertise = false

    init(store: CircleStore, roleLabel: String, canRunModel: Bool, modelPath: String?) {
        self.store = store
        self.roleLabel = roleLabel
        self.canRunModel = canRunModel
        self.reasoner = ModelReasoner(modelPath: modelPath)
        super.init()
    }

    func start(restoreCentral: String?, restorePeripheral: String?) {
        var centralOptions: [String: Any] = [:]
        var peripheralOptions: [String: Any] = [:]
        if let restoreCentral {
            centralOptions[CBCentralManagerOptionRestoreIdentifierKey] = restoreCentral
        }
        if let restorePeripheral {
            peripheralOptions[CBPeripheralManagerOptionRestoreIdentifierKey] = restorePeripheral
        }
        central = CBCentralManager(delegate: self, queue: .main, options: centralOptions.isEmpty ? nil : centralOptions)
        peripheralManager = CBPeripheralManager(delegate: self, queue: .main, options: peripheralOptions.isEmpty ? nil : peripheralOptions)
        helloTimer = Timer.scheduledTimer(withTimeInterval: 20, repeats: true) { [weak self] _ in
            self?.connectIfIdle()
        }
    }

    func sendChat(_ body: String) {
        pendingChat = body
        status = "will send"
        delegate?.circleRadioDidUpdate()
        connectIfIdle()
    }

    private func publish() {
        delegate?.circleRadioDidUpdate()
    }

    private func startScanIfReady() {
        guard readyToScan, central.state == .poweredOn else { return }
        central.scanForPeripherals(withServices: [CBUUID(string: CircleProtocol.serviceUUID)], options: [
            CBCentralManagerScanOptionAllowDuplicatesKey: false
        ])
        status = "looking"
        publish()
    }

    private func startAdvertisingIfReady() {
        guard readyToAdvertise, peripheralManager.state == .poweredOn else { return }
        peripheralManager.startAdvertising([
            CBAdvertisementDataServiceUUIDsKey: [CBUUID(string: CircleProtocol.serviceUUID)]
        ])
    }

    private func connectIfIdle() {
        guard connected == nil, central.state == .poweredOn else { return }
        guard let peripheral = seenPeripherals.values.first else { return }
        connected = peripheral
        peripheral.delegate = self
        status = "connecting"
        publish()
        central.connect(peripheral, options: nil)
        armTimeout(8)
    }

    private func armTimeout(_ seconds: TimeInterval) {
        exchangeTimer?.invalidate()
        exchangeTimer = Timer.scheduledTimer(withTimeInterval: seconds, repeats: false) { [weak self] _ in
            self?.finishExchange()
        }
    }

    private func finishExchange() {
        exchangeTimer?.invalidate()
        if let connected {
            central.cancelPeripheralConnection(connected)
        }
        connected = nil
        remoteRX = nil
        remoteTX = nil
        outbound.removeAll()
        writing = false
        reassembler.reset()
        startScanIfReady()
        startAdvertisingIfReady()
    }

    private func enqueueEnvelope(_ message: CircleMessage, toCentral: Bool) {
        guard let envelope = try? CircleBytes.encode(message),
              let fragments = try? CircleBytes.fragment(envelope) else { return }
        if toCentral {
            outbound.append(contentsOf: fragments)
            pumpWrites()
        } else {
            notifyQueue.append(contentsOf: fragments)
            pumpNotify()
        }
    }

    private func makeMessage(kind: UInt8, recipient: Data, body: String, broadcast: Bool) -> CircleMessage {
        CircleMessage(
            kind: kind,
            senderId: store.circleId,
            recipientId: broadcast ? CircleBytes.zeroId() : recipient,
            messageId: CircleBytes.randomId(),
            body: body,
            broadcast: broadcast
        )
    }

    private func pumpWrites() {
        guard !writing, let connected, let remoteRX, let fragment = outbound.first else { return }
        writing = true
        connected.writeValue(fragment, for: remoteRX, type: .withResponse)
    }

    private func pumpNotify() {
        guard let txCharacteristic, let fragment = notifyQueue.first else { return }
        let centrals = subscribedCentral.map { [$0] }
        let sent = peripheralManager.updateValue(fragment, for: txCharacteristic, onSubscribedCentrals: centrals)
        if sent {
            notifyQueue.removeFirst()
            if !notifyQueue.isEmpty {
                pumpNotify()
            }
        }
    }

    private func handleEnvelope(_ data: Data) {
        guard let message = try? CircleBytes.decode(data) else { return }
        guard message.senderId != store.circleId else { return }
        guard message.addressed(to: store.circleId) else { return }
        let added = store.remember(message)
        publish()
        guard added else { return }
        let request = ReasonRequest(incoming: message, recent: [], localId: store.circleId, canRunModel: canRunModel)
        let decision = applyHideLimit(reasoner.decide(request))
        // A relay decision is not carried out in this slice. The stub never
        // relays, and a later model runner can send the stored gossip on a
        // later connection without changing the envelope.
        _ = decision.relay
        guard decision.reply else { return }
        let reply = makeMessage(kind: CircleProtocol.kindReply, recipient: message.senderId, body: decision.text, broadcast: false)
        if connected != nil && remoteRX != nil {
            enqueueEnvelope(reply, toCentral: true)
        } else {
            enqueueEnvelope(reply, toCentral: false)
        }
        armTimeout(4)
    }

    private func handleFragment(_ fragment: Data) {
        do {
            if let envelope = try reassembler.push(fragment) {
                handleEnvelope(envelope)
            }
        } catch {
            reassembler.reset()
        }
    }

    // MARK: Central

    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        readyToScan = central.state == .poweredOn
        if readyToScan {
            startScanIfReady()
        } else {
            status = "bluetooth off"
            publish()
        }
    }

    func centralManager(_ central: CBCentralManager, willRestoreState dict: [String: Any]) {
        if let peripherals = dict[CBCentralManagerRestoredStatePeripheralsKey] as? [CBPeripheral] {
            for peripheral in peripherals {
                seenPeripherals[peripheral.identifier] = peripheral
                peripheral.delegate = self
            }
        }
    }

    func centralManager(_ central: CBCentralManager, didDiscover peripheral: CBPeripheral, advertisementData: [String: Any], rssi RSSI: NSNumber) {
        seenPeripherals[peripheral.identifier] = peripheral
        connectIfIdle()
    }

    func centralManager(_ central: CBCentralManager, didConnect peripheral: CBPeripheral) {
        status = "connected"
        publish()
        peripheral.discoverServices([CBUUID(string: CircleProtocol.serviceUUID)])
        armTimeout(8)
    }

    func centralManager(_ central: CBCentralManager, didFailToConnect peripheral: CBPeripheral, error: Error?) {
        finishExchange()
    }

    func centralManager(_ central: CBCentralManager, didDisconnectPeripheral peripheral: CBPeripheral, error: Error?) {
        if connected?.identifier == peripheral.identifier {
            connected = nil
            remoteRX = nil
            remoteTX = nil
            outbound.removeAll()
            writing = false
            reassembler.reset()
        }
        startScanIfReady()
        startAdvertisingIfReady()
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverServices error: Error?) {
        guard let service = peripheral.services?.first(where: { $0.uuid == CBUUID(string: CircleProtocol.serviceUUID) }) else {
            finishExchange()
            return
        }
        peripheral.discoverCharacteristics([
            CBUUID(string: CircleProtocol.rxUUID),
            CBUUID(string: CircleProtocol.txUUID)
        ], for: service)
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverCharacteristicsFor service: CBService, error: Error?) {
        for characteristic in service.characteristics ?? [] {
            if characteristic.uuid == CBUUID(string: CircleProtocol.rxUUID) {
                remoteRX = characteristic
            } else if characteristic.uuid == CBUUID(string: CircleProtocol.txUUID) {
                remoteTX = characteristic
                peripheral.setNotifyValue(true, for: characteristic)
            }
        }
        if remoteRX == nil || remoteTX == nil {
            finishExchange()
        }
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateNotificationStateFor characteristic: CBCharacteristic, error: Error?) {
        guard characteristic.isNotifying, remoteRX != nil else { return }
        let body: String
        let kind: UInt8
        if let pendingChat {
            body = pendingChat
            kind = CircleProtocol.kindChat
            self.pendingChat = nil
        } else {
            body = roleLabel
            kind = CircleProtocol.kindHello
        }
        enqueueEnvelope(makeMessage(kind: kind, recipient: CircleBytes.zeroId(), body: body, broadcast: true), toCentral: true)
        armTimeout(6)
    }

    func peripheral(_ peripheral: CBPeripheral, didWriteValueFor characteristic: CBCharacteristic, error: Error?) {
        writing = false
        if error != nil {
            finishExchange()
            return
        }
        if !outbound.isEmpty {
            outbound.removeFirst()
        }
        pumpWrites()
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateValueFor characteristic: CBCharacteristic, error: Error?) {
        guard let value = characteristic.value else { return }
        handleFragment(value)
    }

    // MARK: Peripheral manager

    func peripheralManagerDidUpdateState(_ peripheral: CBPeripheralManager) {
        guard peripheral.state == .poweredOn else {
            readyToAdvertise = false
            return
        }
        let rx = CBMutableCharacteristic(
            type: CBUUID(string: CircleProtocol.rxUUID),
            properties: [.write, .writeWithoutResponse],
            value: nil,
            permissions: [.writeable]
        )
        let tx = CBMutableCharacteristic(
            type: CBUUID(string: CircleProtocol.txUUID),
            properties: [.notify],
            value: nil,
            permissions: [.readable]
        )
        rxCharacteristic = rx
        txCharacteristic = tx
        let service = CBMutableService(type: CBUUID(string: CircleProtocol.serviceUUID), primary: true)
        service.characteristics = [rx, tx]
        peripheral.add(service)
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, willRestoreState dict: [String: Any]) {
        readyToAdvertise = peripheral.state == .poweredOn
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, didAdd service: CBService, error: Error?) {
        readyToAdvertise = error == nil
        startAdvertisingIfReady()
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, central: CBCentral, didSubscribeTo characteristic: CBCharacteristic) {
        subscribedCentral = central
        status = "peer subscribed"
        publish()
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, central: CBCentral, didUnsubscribeFrom characteristic: CBCharacteristic) {
        if subscribedCentral?.identifier == central.identifier {
            subscribedCentral = nil
        }
        reassembler.reset()
    }

    func peripheralManager(_ peripheral: CBPeripheralManager, didReceiveWrite requests: [CBATTRequest]) {
        for request in requests {
            if request.characteristic.uuid == CBUUID(string: CircleProtocol.rxUUID), let value = request.value {
                handleFragment(value)
            }
            peripheral.respond(to: request, withResult: .success)
        }
    }

    func peripheralManagerIsReady(toUpdateSubscribers peripheral: CBPeripheralManager) {
        pumpNotify()
    }
}
