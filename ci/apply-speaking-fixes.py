from pathlib import Path
import re, sys
root = Path(sys.argv[1])

p = root/'app/src/main/java/com/example/ui/components/SvarComponents.kt'
s = p.read_text()
s = s.replace('onStartListening: () -> Unit,', 'onStartListening: (Int) -> Unit,')
s = s.replace('import androidx.compose.runtime.mutableStateOf', 'import androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.mutableIntStateOf')
s = s.replace('    var showTypedFallback by remember { mutableStateOf(false) }\n    var typedInput by remember { mutableStateOf("") }\n', '')
s = re.sub(r'\n            TextButton\(\n                onClick = \{ showTypedFallback = !showTypedFallback \},.*?\n            \}\n', '\n', s, count=1, flags=re.S)
s = re.sub(r'\n        if \(showTypedFallback\) \{.*?\n        \}\n    \}\n\}', '\n    }\n}', s, count=1, flags=re.S)
s = s.replace('    val svarColors = LocalSvarColors.current\n\n    val (statusLabel, statusColor)', '    val svarColors = LocalSvarColors.current\n    var selectedMinimum by remember { mutableIntStateOf(15) }\n\n    val (statusLabel, statusColor)')
s = s.replace('        Spacer(modifier = Modifier.height(8.dp))\n\n        LiveAudioVisualiser(', '''        Spacer(modifier = Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("Minimum speaking time", style = MaterialTheme.typography.labelSmall, color = svarColors.mutedText)
            listOf(15, 30, 60).forEach { seconds ->
                FilterChip(selected = selectedMinimum == seconds, onClick = { selectedMinimum = seconds },
                    label = { Text(if (seconds == 60) "1 min" else "$seconds sec") })
            }
        }
        LiveAudioVisualiser(''')
s = s.replace('                        onClick = onStartListening,', '                        onClick = { onStartListening(selectedMinimum) },')
s = s.replace('                        onClick = onStopListening,', '                        onClick = onStopListening,\n                        enabled = speechState.recordingElapsedSeconds >= speechState.minimumDurationSeconds,')
s = s.replace('Text("Stop & Evaluate", style = MaterialTheme.typography.labelLarge)', 'Text(if (speechState.recordingElapsedSeconds >= speechState.minimumDurationSeconds) "Stop & Evaluate" else "Speak ${speechState.minimumDurationSeconds.toInt()}s minimum", style = MaterialTheme.typography.labelLarge)')
p.write_text(s)

p = root/'app/src/main/java/com/example/ui/PracticeScreen.kt'
s = p.read_text().replace('onStartListening: () -> Unit,', 'onStartListening: (Int) -> Unit,')
s = re.sub(r'\n                                    TextButton\(onClick = onToggleRepeatText\) \{.*?\n                                    \}', '', s, count=1, flags=re.S)
s = re.sub(r'\n                                if \(state.showRepeatSentenceText\) \{.*?\n                                \}', '', s, count=1, flags=re.S)
s = s.replace('                            onStartListening = onStartListening,', '                            onStartListening = { minSeconds -> onStartListening(minSeconds) },')
p.write_text(s)

p = root/'app/src/main/java/com/example/ui/MockTestScreen.kt'
s = p.read_text().replace('onStartListening: () -> Unit,', 'onStartListening: (Int) -> Unit,')
s = s.replace('                            onStartListening = onStartListening,', '                            onStartListening = { minSeconds -> onStartListening(minSeconds) },')
p.write_text(s)

p = root/'app/src/main/java/com/example/MainActivity.kt'
s = p.read_text()
s = s.replace('onStartListening = {\n                                if (!hasMicPermission)', 'onStartListening = { minSeconds ->\n                                if (!hasMicPermission)', 1)
s = s.replace('speechEngine.startListening { transcript, elapsed ->\n                                        svarViewModel.evaluatePracticeSpeech', 'speechEngine.startListening(minSeconds) { transcript, elapsed ->\n                                        svarViewModel.evaluatePracticeSpeech', 1)
pos = s.find('AppScreen.MockTest')
head, tail = s[:pos], s[pos:]
tail = tail.replace('onStartListening = {\n                                if (!hasMicPermission)', 'onStartListening = { minSeconds ->\n                                if (!hasMicPermission)', 1)
tail = tail.replace('speechEngine.startListening { transcript, elapsed ->\n                                        svarViewModel.evaluateMockSpeech', 'speechEngine.startListening(minSeconds) { transcript, elapsed ->\n                                        svarViewModel.evaluateMockSpeech', 1)
p.write_text(head + tail)

p = root/'app/src/main/java/com/example/speech/SvarSpeechEngine.kt'
s = p.read_text().replace('import android.os.Bundle', 'import android.os.Bundle\nimport android.os.Handler\nimport android.os.Looper')
s = s.replace('    val recordingElapsedSeconds: Double = 0.0,', '    val recordingElapsedSeconds: Double = 0.0,\n    val minimumDurationSeconds: Double = 15.0,')
s = s.replace('    private var recordingStartMs: Long = 0L', '''    private var recordingStartMs: Long = 0L
    private val mainHandler = Handler(Looper.getMainLooper())
    private val elapsedTicker = object : Runnable {
        override fun run() {
            if (_state.value.micStatus == MicStatus.LISTENING) {
                val elapsed = (System.currentTimeMillis() - recordingStartMs) / 1000.0
                _state.update { it.copy(recordingElapsedSeconds = elapsed) }
                mainHandler.postDelayed(this, 250L)
            }
        }
    }''')
s = s.replace('fun startListening(onResult: (transcript: String, elapsedSeconds: Double) -> Unit)', 'fun startListening(minimumDurationSeconds: Int = 15, onResult: (transcript: String, elapsedSeconds: Double) -> Unit)')
s = s.replace('        recordingStartMs = System.currentTimeMillis()\n\n        speechRecognizer?.destroy()', '''        recordingStartMs = System.currentTimeMillis()
        mainHandler.removeCallbacks(elapsedTicker)
        _state.update { it.copy(recordingElapsedSeconds = 0.0, minimumDurationSeconds = minimumDurationSeconds.coerceIn(15, 60).toDouble(), partialTranscript = "", finalTranscript = "") }

        speechRecognizer?.destroy()''')
s = s.replace('                            statusMessage = "Listening... speak clearly"\n                        )\n                    }', '                            statusMessage = "Listening... speak clearly"\n                        )\n                    }\n                    mainHandler.removeCallbacks(elapsedTicker)\n                    mainHandler.post(elapsedTicker)')
s = s.replace('                    val elapsed = (System.currentTimeMillis() - recordingStartMs) / 1000.0\n                    _state.update { it.copy(partialTranscript = if (partial.isNotBlank()) partial else it.partialTranscript, recordingElapsedSeconds = elapsed) }', '                    val elapsed = (System.currentTimeMillis() - recordingStartMs) / 1000.0\n                    _state.update { it.copy(partialTranscript = if (partial.isNotBlank()) partial else it.partialTranscript, recordingElapsedSeconds = elapsed) }')
s = s.replace('    fun stopListeningAndSubmit() {\n        speechRecognizer?.stopListening()\n    }', '    fun stopListeningAndSubmit() {\n        if (_state.value.recordingElapsedSeconds < _state.value.minimumDurationSeconds) return\n        mainHandler.removeCallbacks(elapsedTicker)\n        speechRecognizer?.stopListening()\n    }')
s = s.replace('    fun destroy() {\n        activeResultCallback = null', '    fun destroy() {\n        mainHandler.removeCallbacks(elapsedTicker)\n        activeResultCallback = null')
p.write_text(s)
