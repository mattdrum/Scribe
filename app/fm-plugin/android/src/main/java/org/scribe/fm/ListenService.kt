package org.scribe.fm

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.IBinder
import android.os.Process

/**
 * Keeps the microphone open while the activity is in the background.
 * UNPROCESSED is preferred (no AGC); VOICE_RECOGNITION is the fallback.
 */
class ListenService : Service() {
    @Volatile private var running = false
    private var thread: Thread? = null
    private val statusHandler = android.os.Handler(android.os.Looper.getMainLooper())
    private var shownStatus = ""
    private val statusTick = object : Runnable {
        override fun run() {
            if (!running) return
            val status = try { ScribeModem.nativeListenStatus() } catch (_: UnsatisfiedLinkError) { "" }
            if (status.isNotEmpty() && status != shownStatus) {
                shownStatus = status
                getSystemService(NotificationManager::class.java).notify(1, notification(status))
            }
            statusHandler.postDelayed(this, 1000)
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val note = notification()
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(1, note, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } else {
            startForeground(1, note)
        }
        if (!running) {
            running = true
            thread = Thread { record() }.also { it.start() }
            statusHandler.postDelayed(statusTick, 500)
        }
        return START_STICKY
    }

    override fun onDestroy() {
        running = false
        statusHandler.removeCallbacks(statusTick)
        thread?.join(500)
        super.onDestroy()
    }

    private fun notification(status: String = "Listening for a bulletin"): Notification {
        val mgr = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) {
            val ch = NotificationChannel("scribe-fm", "SCRIBE listen", NotificationManager.IMPORTANCE_LOW)
            mgr.createNotificationChannel(ch)
        }
        val b = if (Build.VERSION.SDK_INT >= 26) {
            Notification.Builder(this, "scribe-fm")
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        return b.setContentTitle("SCRIBE")
            .setContentText(status)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setOngoing(true)
            .build()
    }

    private fun record() {
        Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO)
        val opened = openRecord()
        if (opened == null) {
            stopSelf()
            return
        }
        val (rec, rate) = opened
        val buf = ShortArray(rec.sampleRate.coerceAtLeast(rate) / 20)
        try {
            rec.startRecording()
            while (running) {
                val n = rec.read(buf, 0, buf.size)
                if (n > 0) ScribeModem.nativeFeed(buf, n, rate)
            }
        } catch (_: SecurityException) {
        } finally {
            try { rec.stop() } catch (_: IllegalStateException) {}
            rec.release()
        }
    }

    private fun openRecord(): Pair<AudioRecord, Int>? {
        val sources = intArrayOf(
            MediaRecorder.AudioSource.UNPROCESSED,
            MediaRecorder.AudioSource.VOICE_RECOGNITION
        )
        val rates = intArrayOf(48000, 8000)
        for (source in sources) {
            for (rate in rates) {
                val min = AudioRecord.getMinBufferSize(rate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
                if (min <= 0) continue
                try {
                    val rec = AudioRecord(source, rate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, min * 2)
                    if (rec.state == AudioRecord.STATE_INITIALIZED) return rec to rate
                    rec.release()
                } catch (_: IllegalArgumentException) {
                } catch (_: SecurityException) {
                    return null
                }
            }
        }
        return null
    }
}
