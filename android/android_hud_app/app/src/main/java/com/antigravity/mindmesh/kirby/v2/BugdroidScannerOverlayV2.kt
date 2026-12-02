package com.antigravity.mindmesh.kirby.v2

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.RectF
import android.os.Build
import android.view.View
import android.view.WindowManager

/**
 * Bugdroid_Scanner (v2): Click-passthrough, low-alpha masking & scanning reticle overlay.
 * Uses FLAG_NOT_TOUCHABLE | FLAG_NOT_FOCUSABLE so underlying touch input is never blocked.
 */
data class RedactionBox(
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
    val label: String = "REDACTED"
)

class BugdroidScannerOverlayV2(context: Context) : View(context) {

    var scanActive: Boolean = false
    var scanProgressY: Float = 0.0f
    var scanModeLabel: String = "uiautomator/OCR"
    var redactionBoxes: List<RedactionBox> = emptyList()

    private val gridPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(38, 61, 220, 132) // low-alpha Bugdroid green
        style = Paint.Style.STROKE
        strokeWidth = 1.5f
    }

    private val sweepPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(110, 0, 229, 255)
        style = Paint.Style.STROKE
        strokeWidth = 3.0f
    }

    private val maskPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(165, 10, 14, 18) // dark translucent privacy mask
        style = Paint.Style.FILL
    }

    private val labelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.argb(200, 61, 220, 132)
        textSize = 26f
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        if (!scanActive && redactionBoxes.isEmpty()) return

        val w = width.toFloat()
        val h = height.toFloat()

        if (scanActive) {
            // Subtle reticle grid
            val step = 120f
            var x = step
            while (x < w) {
                canvas.drawLine(x, 0f, x, h, gridPaint)
                x += step
            }
            var y = step
            while (y < h) {
                canvas.drawLine(0f, y, w, y, gridPaint)
                y += step
            }
            val sweepY = (scanProgressY.coerceIn(0f, 1f)) * h
            canvas.drawLine(0f, sweepY, w, sweepY, sweepPaint)
            canvas.drawText("BUGDROID_SCAN [$scanModeLabel]", 24f, (sweepY - 12f).coerceAtLeast(36f), labelPaint)
        }

        for (box in redactionBoxes) {
            val rect = RectF(box.left * w, box.top * h, box.right * w, box.bottom * h)
            canvas.drawRect(rect, maskPaint)
            canvas.drawRect(rect, gridPaint)
            canvas.drawText(box.label, rect.left + 8f, rect.top + 28f, labelPaint)
        }
    }

    companion object {
        fun createOverlayLayoutParams(): WindowManager.LayoutParams {
            val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            } else {
                @Suppress("DEPRECATION")
                WindowManager.LayoutParams.TYPE_PHONE
            }
            return WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.MATCH_PARENT,
                type,
                WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
            )
        }
    }
}
