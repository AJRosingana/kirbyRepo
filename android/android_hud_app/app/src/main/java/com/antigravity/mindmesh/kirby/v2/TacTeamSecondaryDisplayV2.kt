package com.antigravity.mindmesh.kirby.v2

import android.app.Presentation
import android.content.Context
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.display.DisplayManager
import android.os.Build
import android.os.Bundle
import android.view.Display
import android.view.Gravity
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView

/**
 * Tac Team Secondary Display Emulation (v2).
 * Uses a real secondary Display via DisplayManager if available, or falls back to
 * a floating emulated secondary-display viewport on WindowManager.
 */
class TacTeamSecondaryDisplayV2(private val context: Context) {

    private var presentation: TacPresentation? = null
    private var emulatedView: LinearLayout? = null
    private val windowManager = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager

    fun isShowing(): Boolean = presentation != null || emulatedView != null

    fun toggle(): Boolean {
        if (isShowing()) {
            dismiss()
            return false
        }
        show()
        return true
    }

    fun show() {
        val dm = context.getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        val displays = dm.getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION)
        if (displays.isNotEmpty()) {
            presentation = TacPresentation(context, displays[0]).also { it.show() }
        } else {
            showEmulatedViewport()
        }
    }

    private fun showEmulatedViewport() {
        val container = buildTacTeamLayout(context, "EMULATED 2ND DISPLAY (1280x720)")
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }
        val params = WindowManager.LayoutParams(
            620,
            360,
            type,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.BOTTOM or Gravity.START
            x = 24
            y = 48
        }
        emulatedView = container
        windowManager.addView(container, params)
        currentBounds = android.graphics.Rect(params.x, params.y, params.x + params.width, params.y + params.height)
    }

    fun dismiss() {
        presentation?.dismiss()
        presentation = null
        emulatedView?.let {
            if (it.isAttachedToWindow) windowManager.removeView(it)
        }
        emulatedView = null
        currentBounds = null
    }

    private class TacPresentation(context: Context, display: Display) : Presentation(context, display) {
        override fun onCreate(savedInstanceState: Bundle?) {
            super.onCreate(savedInstanceState)
            setContentView(buildTacTeamLayout(context, "PHYSICAL/VIRTUAL 2ND DISPLAY (${display.name})"))
        }
    }

    companion object {
        @Volatile
        var currentBounds: android.graphics.Rect? = null
        @Volatile
        var lastCollisionMs: Long = 0L

        fun buildTacTeamLayout(context: Context, modeLabel: String): LinearLayout {
            return LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(24, 20, 24, 20)
                background = GradientDrawable().apply {
                    setColor(0xD90A0E14.toInt())
                    cornerRadius = 20f
                    setStroke(2, 0xFF00E5FF.toInt())
                }
                addView(TextView(context).apply {
                    text = "🐱 TAC TEAM — $modeLabel"
                    setTextColor(0xFF00E5FF.toInt())
                    textSize = 13f
                })
                addView(TextView(context).apply {
                    text = "Tac Companion: STANDBY | Bugdroid Swarm: 3 peers [generated]"
                    setTextColor(Color.WHITE)
                    textSize = 11.5f
                })
                addView(TextView(context).apply {
                    text = "SSE :8765 • HUD :8088 • Click-through reticle ready"
                    setTextColor(0xFF3DDC84.toInt())
                    textSize = 11f
                })
            }
        }
    }
}
