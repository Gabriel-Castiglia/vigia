// Vigia: telling the Files panel when something changes on disk under its folders.
// Copyright (C) 2026 Gabriel Castiglia. Licensed under the GNU GPL, version 2 only.
// Date: December 13, 2026
// SPDX-License-Identifier: GPL-2.0-only

import CoreServices
import Foundation

/// An FSEvents stream over the panel folders (Windows: FileSystemWatcher; Linux: g_file_monitor_directory), so the
/// tree follows what other programs write, such as an AI writing notes into an open folder. FSEvents gathers a
/// burst of changes and calls once, `pause` after the first; the call comes on the main queue.
final class FolderWatcher {
    static let pause: CFTimeInterval = 0.3
    private let changed: () -> Void
    private var stream: FSEventStreamRef?

    init(changed: @escaping () -> Void) { self.changed = changed }
    deinit { stop() }

    /// Watches these folders instead of the ones before; an empty list only stops.
    func watch(_ folders: [String]) {
        stop()
        guard !folders.isEmpty else { return }
        // Unretained: stop() invalidates the stream before this object goes, and both run on the main queue.
        var context = FSEventStreamContext(version: 0, info: Unmanaged.passUnretained(self).toOpaque(),
                                           retain: nil, release: nil, copyDescription: nil)
        // File events give the name of each file changed, so a save's temporary can be told apart;
        // WatchRoot also reports a panel folder that is moved or deleted.
        let flags = FSEventStreamCreateFlags(kFSEventStreamCreateFlagUseCFTypes | kFSEventStreamCreateFlagFileEvents
                                             | kFSEventStreamCreateFlagWatchRoot)
        guard let s = FSEventStreamCreate(kCFAllocatorDefault, { _, info, _, paths, _, _ in
            guard let info else { return }
            let names = Unmanaged<NSArray>.fromOpaque(paths).takeUnretainedValue() as? [String]
            guard names.map(FolderWatcher.matters) ?? true else { return }
            Unmanaged<FolderWatcher>.fromOpaque(info).takeUnretainedValue().changed()
        }, &context, folders as CFArray, FSEventStreamEventId(kFSEventStreamEventIdSinceNow), FolderWatcher.pause, flags)
        else { return }
        FSEventStreamSetDispatchQueue(s, DispatchQueue.main)
        guard FSEventStreamStart(s) else { FSEventStreamInvalidate(s); FSEventStreamRelease(s); return }
        stream = s
    }

    func stop() {
        guard let s = stream else { return }
        stream = nil
        FSEventStreamStop(s)
        FSEventStreamInvalidate(s)
        FSEventStreamRelease(s)
    }

    /// False when every path is a temporary of AtomicFile: it lives a moment while a file is saved, and the tree
    /// never shows it.
    static func matters(_ paths: [String]) -> Bool {
        paths.contains { !AtomicFile.isTemporary(($0 as NSString).lastPathComponent) }
    }
}
