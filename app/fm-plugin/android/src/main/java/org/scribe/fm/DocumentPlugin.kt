package org.scribe.fm

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import android.util.Base64
import androidx.activity.result.ActivityResult
import app.tauri.annotation.ActivityCallback
import app.tauri.annotation.Command
import app.tauri.annotation.InvokeArg
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.JSObject
import app.tauri.plugin.Plugin

@InvokeArg
class SaveDocumentArgs {
    lateinit var name: String
    lateinit var mime: String
    lateinit var data: String
}

// Android grants access to the document the operator chooses. No storage permission is needed.
@TauriPlugin
class DocumentPlugin(private val activity: Activity) : Plugin(activity) {
    @Command
    fun saveDocument(invoke: Invoke) {
        val args = invoke.parseArgs(SaveDocumentArgs::class.java)
        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = args.mime
            putExtra(Intent.EXTRA_TITLE, args.name)
        }
        startActivityForResult(invoke, intent, "afterSave")
    }

    @Command
    fun openDocument(invoke: Invoke) {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*" // Providers do not agree on a MIME type for .sbrd files.
        }
        startActivityForResult(invoke, intent, "afterOpen")
    }

    private fun withDocument(invoke: Invoke, result: ActivityResult, io: (Uri, JSObject) -> Unit) {
        if (result.resultCode == Activity.RESULT_CANCELED) {
            val reply = JSObject()
            reply.put("cancelled", true)
            invoke.resolve(reply)
            return
        }
        val uri = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || uri == null) {
            invoke.reject("Android did not return a document.")
            return
        }
        Thread {
            try {
                val reply = JSObject()
                activity.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
                    if (it.moveToFirst()) reply.put("name", it.getString(0))
                }
                io(uri, reply)
                invoke.resolve(reply)
            } catch (e: Exception) {
                invoke.reject(e.message ?: "Could not access the selected file.")
            }
        }.start()
    }

    @ActivityCallback
    fun afterSave(invoke: Invoke, result: ActivityResult) = withDocument(invoke, result) { uri, _ ->
        val bytes = Base64.decode(invoke.parseArgs(SaveDocumentArgs::class.java).data, Base64.DEFAULT)
        val out = activity.contentResolver.openOutputStream(uri, "wt") ?: error("Cannot write this file.")
        out.use { it.write(bytes) }
    }

    @ActivityCallback
    fun afterOpen(invoke: Invoke, result: ActivityResult) = withDocument(invoke, result) { uri, reply ->
        val input = activity.contentResolver.openInputStream(uri) ?: error("Cannot read this file.")
        input.use { reply.put("data", Base64.encodeToString(it.readBytes(), Base64.NO_WRAP)) }
    }
}
