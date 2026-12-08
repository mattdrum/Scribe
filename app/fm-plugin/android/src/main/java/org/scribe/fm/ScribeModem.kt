package org.scribe.fm

/**
 * JNI into the SCRIBE FM modem. The shared library is the Tauri cdylib
 * (`libscribe_viewer_lib.so`), which is already loaded by the time a command runs.
 */
class ScribeModem {
    companion object {
        init {
            try {
                System.loadLibrary("scribe_viewer_lib")
            } catch (_: UnsatisfiedLinkError) {
                System.loadLibrary("scribe_viewer")
            }
        }

        @JvmStatic external fun nativeFeed(samples: ShortArray, n: Int, rate: Int): Int
        @JvmStatic external fun nativePlayRead(dst: ShortArray): Int
        /** Current plain-English listen status line. */
        @JvmStatic external fun nativeListenStatus(): String
    }
}
