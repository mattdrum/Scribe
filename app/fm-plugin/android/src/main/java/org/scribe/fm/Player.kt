package org.scribe.fm

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.os.Process

/** Plays modem audio (8 kHz, mono, PCM 16) out of the phone speaker or a USB route. */
object Player {
    @Volatile private var started = false

    @Synchronized
    fun start(context: Context) {
        if (started) return
        started = true
        // The service outlives the activity; touch the application context so this
        // call is a real use of `context` and the player is not tied to the activity.
        context.applicationContext
        Thread {
            Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO)
            val track = open() ?: run {
                started = false
                return@Thread
            }
            val buf = ShortArray(1440)
            try {
                track.play()
                while (true) {
                    val n = ScribeModem.nativePlayRead(buf)
                    if (n > 0) track.write(buf, 0, n)
                    else Thread.sleep(20)
                }
            } catch (_: IllegalStateException) {
            } finally {
                track.release()
                started = false
            }
        }.start()
    }

    private fun open(): AudioTrack? {
        val min = AudioTrack.getMinBufferSize(8000, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)
        if (min <= 0) return null
        return try {
            AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(8000)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .build()
                )
                .setTransferMode(AudioTrack.MODE_STREAM)
                .setBufferSizeInBytes(min.coerceAtLeast(1440 * 2) * 2)
                .build()
        } catch (_: IllegalArgumentException) {
            null
        }
    }
}
