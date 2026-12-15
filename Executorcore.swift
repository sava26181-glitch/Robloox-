import Foundation

enum CoreError: Error, LocalizedError {
    case noCoreAttached
    case notConnected
    case executionFailed(String)

    var errorDescription: String? {
        switch self {
        case .noCoreAttached: return "Ядро не подключено"
        case .notConnected: return "Нет соединения с игрой"
        case .executionFailed(let msg): return "Ошибка выполнения: \(msg)"
        }
    }
}

struct ExecutionResult {
    let output: String
    let success: Bool
}

protocol ExecutorCore {
    var isConnected: Bool { get }
    var coreName: String { get }
    func connect() async throws
    func disconnect()
    func execute(script: String) async throws -> ExecutionResult
}

final class DeltaCore: ExecutorCore {
    private(set) var isConnected: Bool = false
    let coreName = "Delta"

    private let funcNames = [
        "delta_execute", "delta_run", "DeltaExecute",
        "delta_execute_script", "execute_script", "run_script",
        "lua_execute", "lua_run", "luau_execute"
    ]
    private let methodNames = [
        "executeScript:", "execute:", "runScript:", "run:", "eval:", "doString:"
    ]
    private let classNames = [
        "DeltaCore", "DeltaAPI", "DeltaExecutor", "Executor", "LuaExecutor"
    ]

    private var executeFn: (@convention(c) (UnsafePointer<CChar>) -> UnsafePointer<CChar>)?
    private var executeClass: NSObject.Type?
    private var executeSelector: Selector?

    func connect() async throws {
        for name in funcNames {
            if let sym = dlsym(UnsafeMutableRawPointer(bitPattern: -2), name) {
                executeFn = unsafeBitCast(sym, to: (@convention(c) (UnsafePointer<CChar>) -> UnsafePointer<CChar>).self)
                isConnected = true
                return
            }
        }
        for clsName in classNames {
            if let cls = NSClassFromString(clsName) as? NSObject.Type {
                for selName in methodNames {
                    let sel = NSSelectorFromString(selName)
                    if cls.responds(to: sel) {
                        executeClass = cls
                        executeSelector = sel
                        isConnected = true
                        return
                    }
                }
            }
        }
        throw CoreError.noCoreAttached
    }

    func disconnect() {
        isConnected = false
        executeFn = nil
        executeClass = nil
        executeSelector = nil
    }

    func execute(script: String) async throws -> ExecutionResult {
        guard isConnected else { throw CoreError.notConnected }
        if let fn = executeFn {
            let result = script.withCString { fn($0) }
            let out = String(cString: result)
            return ExecutionResult(output: out.isEmpty ? "OK" : out, success: true)
        }
        if let cls = executeClass, let sel = executeSelector {
            let res = cls.perform(sel, with: script)
            if let str = res?.takeUnretainedValue() as? String {
                return ExecutionResult(output: str, success: true)
            }
            return ExecutionResult(output: "Выполнено через \(cls)", success: true)
        }
        throw CoreError.executionFailed("Не найден API Дельты")
    }
}

@MainActor
final class CoreManager: ObservableObject {
    @Published private(set) var isConnected: Bool = false
    @Published private(set) var statusText: String = "Ядро не подключено"
    @Published private(set) var lastError: String?

    private var core: ExecutorCore = DeltaCore()

    func attach(core: ExecutorCore) {
        self.core = core
        statusText = core.isConnected ? "Подключено" : "Ядро не подключено"
    }

    func connect() async {
        do {
            try await core.connect()
            isConnected = core.isConnected
            statusText = isConnected ? "Подключено к \(core.coreName)" : "Ядро не подключено"
            lastError = nil
        } catch {
            isConnected = false
            statusText = "Ядро не подключено"
            lastError = error.localizedDescription
        }
    }

    func disconnect() {
        core.disconnect()
        isConnected = false
        statusText = "Ядро не подключено"
    }

    func execute(_ script: String) async -> ExecutionResult {
        guard isConnected else {
            lastError = CoreError.noCoreAttached.localizedDescription
            return ExecutionResult(output: "Ядро не подключено, запуск заблокирован", success: false)
        }
        do {
            return try await core.execute(script: script)
        } catch {
            lastError = error.localizedDescription
            return ExecutionResult(output: error.localizedDescription, success: false)
        }
    }
}
