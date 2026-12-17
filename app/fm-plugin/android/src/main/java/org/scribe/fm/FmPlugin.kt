package org.scribe.fm

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.os.Build
import android.util.Base64
import androidx.activity.result.ActivityResult
import app.tauri.annotation.ActivityCallback
import app.tauri.annotation.InvokeArg
import app.tauri.plugin.JSObject
import app.tauri.annotation.Command
import app.tauri.annotation.Permission
import app.tauri.annotation.PermissionCallback
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.Plugin
import app.tauri.PermissionState

@InvokeArg
class ExportDocumentArgs {
    lateinit var name: String
    lateinit var bytes: String
}

@TauriPlugin(
    permissions = [
        Permission(strings = [Manifest.permission.RECORD_AUDIO], alias = "audio"),
        Permission(strings = [Manifest.permission.POST_NOTIFICATIONS], alias = "notify")
    ]
)
class FmPlugin(private val activity: Activity) : Plugin(activity) {
    @Command
    fun exportDocument(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(ExportDocumentArgs::class.java)
            val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                addCategory(Intent.CATEGORY_OPENABLE)
                type = when {
                    args.name.endsWith(".json", ignoreCase = true) -> "application/json"
                    args.name.endsWith(".csv", ignoreCase = true) -> "text/csv"
                    else -> "application/vnd.scribe"
                }
                putExtra(Intent.EXTRA_TITLE, args.name)
            }
            startActivityForResult(invoke, intent, "exportDocumentResult")
        } catch (error: Exception) {
            invoke.reject(error.message ?: "Could not open the document picker")
        }
    }

    @ActivityCallback
    fun exportDocumentResult(invoke: Invoke, result: ActivityResult) {
        if (result.resultCode == Activity.RESULT_CANCELED) {
            invoke.resolve(JSObject().apply { put("saved", false) })
            return
        }
        val uri = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || uri == null) {
            invoke.reject("No document destination was returned")
            return
        }
        Thread {
            try {
                val args = invoke.parseArgs(ExportDocumentArgs::class.java)
                val document = Base64.decode(args.bytes, Base64.NO_WRAP)
                val stream = activity.contentResolver.openOutputStream(uri, "wt")
                    ?: throw java.io.IOException("Document provider could not open the file")
                stream.use { it.write(document); it.flush() }
                invoke.resolve(JSObject().apply { put("saved", true) })
            } catch (error: Exception) {
                invoke.reject(error.message ?: "The document provider could not save the file")
            }
        }.start()
    }

    @Command
    fun play(invoke: Invoke) {
        Player.start(activity)
        invoke.resolve()
    }

    @Command
    fun startListen(invoke: Invoke) {
        if (getPermissionState("audio") != PermissionState.GRANTED) {
            requestPermissionForAlias("audio", invoke, "onAudio")
            return
        }
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notify") != PermissionState.GRANTED) {
            requestPermissionForAlias("notify", invoke, "onNotify")
            return
        }
        begin(invoke)
    }

    @PermissionCallback
    fun onAudio(invoke: Invoke) {
        if (getPermissionState("audio") != PermissionState.GRANTED) {
            invoke.reject("Microphone permission is required to listen")
            return
        }
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notify") != PermissionState.GRANTED) {
            requestPermissionForAlias("notify", invoke, "onNotify")
            return
        }
        begin(invoke)
    }

    @PermissionCallback
    fun onNotify(invoke: Invoke) {
        // A denied notification still lets the service try. Listening is the part that matters.
        begin(invoke)
    }

    private fun begin(invoke: Invoke) {
        Player.start(activity)
        val intent = Intent(activity, ListenService::class.java)
        if (Build.VERSION.SDK_INT >= 26) activity.startForegroundService(intent)
        else activity.startService(intent)
        invoke.resolve()
    }

    @Command
    fun stopListen(invoke: Invoke) {
        activity.stopService(Intent(activity, ListenService::class.java))
        invoke.resolve()
    }
}
