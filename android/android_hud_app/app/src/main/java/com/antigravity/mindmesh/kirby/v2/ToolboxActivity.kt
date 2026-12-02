package com.antigravity.mindmesh.kirby.v2

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.net.HttpURLConnection
import java.net.URL

/**
 * Separate Toolbox UX Screen (v2) for Node pyServe (:8088) and WebSocket/SSE (:8765) requisites.
 * Auth0rization validation is intentionally deferred.
 */
class ToolboxActivity : Activity() {

    private val scope = CoroutineScope(Dispatchers.IO)
    private lateinit var statusText: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = ScrollView(this).apply {
            setBackgroundColor(0xFF0A0C12.toInt())
        }
        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(32, 48, 32, 48)
        }

        val title = TextView(this).apply {
            text = "🧰 MindMesh Node Toolbox"
            setTextColor(0xFF00E5FF.toInt())
            textSize = 20f
            typeface = Typeface.DEFAULT_BOLD
        }
        val authNote = TextView(this).apply {
            text = "Auth0rization Validation: DEFERRED (placeholder)"
            setTextColor(0xFF8B949E.toInt())
            textSize = 12f
            setPadding(0, 8, 0, 24)
        }
        statusText = TextView(this).apply {
            text = "Status: Ready"
            setTextColor(Color.WHITE)
            textSize = 13f
            setPadding(0, 16, 0, 24)
        }

        val btnPyServe = makeButton("🐍 Launch / Ping pyServe (:8088)", 0xFF3DDC84.toInt()) {
            pingEndpoint("pyServe :8088", "http://127.0.0.1:8088/health")
        }
        val btnWsRelay = makeButton("🔌 Launch / Ping WebSocket & SSE (:8765)", 0xFF00E5FF.toInt()) {
            pingEndpoint("WS/SSE :8765", "http://127.0.0.1:8765/events")
        }
        val btnBack = makeButton("← Back to HUD", 0xFFFF79C6.toInt()) {
            finish()
        }

        container.addView(title)
        container.addView(authNote)
        container.addView(btnPyServe)
        container.addView(btnWsRelay)
        container.addView(statusText)
        container.addView(btnBack)
        root.addView(container)
        setContentView(root)
    }

    private fun makeButton(label: String, strokeColor: Int, onClick: () -> Unit): Button {
        return Button(this).apply {
            text = label
            setTextColor(Color.WHITE)
            textSize = 14f
            background = GradientDrawable().apply {
                setColor(0xFF141A24.toInt())
                cornerRadius = 20f
                setStroke(2, strokeColor)
            }
            setPadding(28, 20, 28, 20)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { setMargins(0, 0, 0, 18) }
            setOnClickListener { onClick() }
        }
    }

    private fun pingEndpoint(name: String, urlStr: String) {
        statusText.text = "Checking $name..."
        scope.launch {
            val result = runCatching {
                val conn = (URL(urlStr).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 1500
                    readTimeout = 1500
                    requestMethod = "GET"
                }
                val code = conn.responseCode
                conn.disconnect()
                "$name: ONLINE (HTTP $code)"
            }.getOrElse { err ->
                "$name: OFFLINE (${err.javaClass.simpleName})"
            }
            withContext(Dispatchers.Main) {
                statusText.text = result
                Toast.makeText(this@ToolboxActivity, result, Toast.LENGTH_SHORT).show()
            }
        }
    }
}
