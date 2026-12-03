package org.scribe.fm

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.os.Build
import app.tauri.annotation.Command
import app.tauri.annotation.Permission
import app.tauri.annotation.PermissionCallback
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.Plugin
import app.tauri.PermissionState

@TauriPlugin(
    permissions = [
        Permission(strings = [Manifest.permission.RECORD_AUDIO], alias = "audio"),
        Permission(strings = [Manifest.permission.POST_NOTIFICATIONS], alias = "notify")
    ]
)
class FmPlugin(private val activity: Activity) : Plugin(activity) {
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
