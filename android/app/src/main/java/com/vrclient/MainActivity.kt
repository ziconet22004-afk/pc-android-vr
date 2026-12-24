package com.vrclient

import android.app.Activity
import android.content.Context
import android.graphics.*
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Bundle
import android.view.Gravity
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import java.io.DataInputStream
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.Socket

class MainActivity : Activity(), SensorEventListener {

    private var serverIp = ""
    private var running = false
    private lateinit var surfaceView: SurfaceView
    private var sensorManager: SensorManager? = null
    private var gyroSensor: Sensor? = null
    private var udpSocket: DatagramSocket? = null
    private var serverAddr: InetAddress? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

            sensorManager = getSystemService(Context.SENSOR_SERVICE) as? SensorManager
            gyroSensor = sensorManager?.getDefaultSensor(Sensor.TYPE_GYROSCOPE)

            val layout = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                setBackgroundColor(Color.parseColor("#242424"))
                setPadding(60, 60, 60, 60)
            }

            val ipInput = EditText(this).apply {
                hint = "IP адрес ПК (напр. 192.168.1.105)"
                setTextColor(Color.WHITE)
                setHintTextColor(Color.GRAY)
                textSize = 20f
            }

            val btnStart = Button(this).apply {
                text = "ПОДКЛЮЧИТЬСЯ (VR)"
                setBackgroundColor(Color.parseColor("#FF6600"))
                setTextColor(Color.WHITE)
                setOnClickListener {
                    serverIp = ipInput.text.toString().trim()
                    if (serverIp.isNotEmpty()) {
                        startVR()
                    }
                }
            }

            layout.addView(ipInput)
            layout.addView(btnStart)
            setContentView(layout)
        } catch (e: Exception) {
            val tv = TextView(this).apply {
                text = "Ошибка запуска:\n${e.message}"
                setTextColor(Color.WHITE)
                setBackgroundColor(Color.BLACK)
                setPadding(40, 40, 40, 40)
            }
            setContentView(tv)
        }
    }

    private fun startVR() {
        try {
            window.setFlags(
                WindowManager.LayoutParams.FLAG_FULLSCREEN,
                WindowManager.LayoutParams.FLAG_FULLSCREEN
            )
            surfaceView = SurfaceView(this)
            setContentView(surfaceView)
            running = true

            Thread {
                try {
                    udpSocket = DatagramSocket()
                    serverAddr = InetAddress.getByName(serverIp)
                } catch (_: Exception) {}
            }.start()

            gyroSensor?.let {
                sensorManager?.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME)
            }

            Thread {
                while (running) {
                    try {
                        val socket = Socket(serverIp, 5000)
                        socket.tcpNoDelay = true
                        val input = DataInputStream(socket.getInputStream())

                        while (running) {
                            val length = input.readInt()
                            if (length <= 0 || length > 2_000_000) continue
                            val data = ByteArray(length)
                            input.readFully(data)

                            val bmp = BitmapFactory.decodeByteArray(data, 0, length)
                            if (bmp != null) {
                                drawSBS(bmp)
                                bmp.recycle()
                            }
                        }
                        socket.close()
                    } catch (_: Exception) {
                        Thread.sleep(1000)
                    }
                }
            }.start()
        } catch (_: Exception) {}
    }

    private fun drawSBS(bmp: Bitmap) {
        val holder: SurfaceHolder = surfaceView.holder
        if (!holder.surface.isValid) return
        val canvas: Canvas = holder.lockCanvas() ?: return
        try {
            canvas.drawColor(Color.BLACK)

            val halfW = canvas.width / 2
            val h = canvas.height
            val aspect = bmp.width.toFloat() / bmp.height.toFloat()
            val drawW: Int
            val drawH: Int
            if (halfW.toFloat() / h > aspect) {
                drawH = h
                drawW = (h * aspect).toInt()
            } else {
                drawW = halfW
                drawH = (halfW / aspect).toInt()
            }
            val top = (h - drawH) / 2
            val leftOffset = (halfW - drawW) / 2

            val leftRect = Rect(leftOffset, top, leftOffset + drawW, top + drawH)
            val rightRect = Rect(halfW + leftOffset, top, halfW + leftOffset + drawW, top + drawH)

            canvas.drawBitmap(bmp, null, leftRect, null)
            canvas.drawBitmap(bmp, null, rightRect, null)
        } finally {
            holder.unlockCanvasAndPost(canvas)
        }
    }

    override fun onSensorChanged(event: SensorEvent?) {
        if (!running || event == null || serverAddr == null || udpSocket == null) return
        val dYaw = event.values[2] * 2.5f
        val dPitch = event.values[0] * 2.5f
        val msg = "$dYaw,$dPitch".toByteArray()
        Thread {
            try {
                val packet = DatagramPacket(msg, msg.size, serverAddr, 5001)
                udpSocket?.send(packet)
            } catch (_: Exception) {}
        }.start()
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    override fun onDestroy() {
        super.onDestroy()
        running = false
        sensorManager?.unregisterListener(this)
        udpSocket?.close()
    }
}
