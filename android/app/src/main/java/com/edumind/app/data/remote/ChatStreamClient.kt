package com.edumind.app.data.remote

import com.edumind.app.BuildConfig
import com.squareup.moshi.Moshi
import com.squareup.moshi.Types
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import javax.inject.Inject
import javax.inject.Singleton

data class StreamEvent(
    val event: String,
    val answer: String? = null,
    val conversationId: String? = null,
    val messageId: String? = null,
    val raw: Map<String, Any?> = emptyMap(),
)

@Singleton
class ChatStreamClient @Inject constructor(
    private val okHttpClient: OkHttpClient,
    private val moshi: Moshi,
) {
    fun streamChat(
        subject: String,
        query: String,
        user: String,
        conversationId: String?,
        stage: String?,
        topicId: String?,
    ): Flow<StreamEvent> = flow {
        val inputs = mutableMapOf<String, String>()
        if (!stage.isNullOrBlank()) inputs["stage"] = stage
        if (!topicId.isNullOrBlank()) inputs["topic_id"] = topicId

        val inputsJson = JSONObject()
        inputs.forEach { (k, v) -> inputsJson.put(k, v) }
        val payload = JSONObject().apply {
            put("subject", subject)
            put("query", query)
            put("user", user)
            put("response_mode", "streaming")
            if (!conversationId.isNullOrBlank()) {
                put("conversation_id", conversationId)
            } else {
                put("conversation_id", JSONObject.NULL)
            }
            put("inputs", inputsJson)
        }

        val base = BuildConfig.API_BASE_URL.trimEnd('/') + "/"
        val requestBuilder = Request.Builder()
            .url(base + "api/v1/chat")
            .post(payload.toString().toRequestBody("application/json; charset=utf-8".toMediaType()))
            .header("Accept", "text/event-stream")

        val key = BuildConfig.API_KEY
        if (key.isNotBlank()) {
            requestBuilder.header("Authorization", "Bearer $key")
        }

        okHttpClient.newCall(requestBuilder.build()).execute().use { response ->
            if (!response.isSuccessful) {
                val body = response.body?.string().orEmpty()
                emit(
                    StreamEvent(
                        event = "error",
                        answer = "请求失败 HTTP ${response.code}: $body",
                    ),
                )
                return@use
            }
            val source = response.body?.source() ?: return@use
            val mapType = Types.newParameterizedType(
                Map::class.java,
                String::class.java,
                Any::class.java,
            )
            val adapter = moshi.adapter<Map<String, Any?>>(mapType)

            while (!source.exhausted()) {
                val line = source.readUtf8Line() ?: break
                if (!line.startsWith("data:")) continue
                val data = line.removePrefix("data:").trim()
                if (data.isEmpty() || data == "[DONE]") continue
                val map = runCatching { adapter.fromJson(data) }.getOrNull() ?: continue
                val event = (map["event"] as? String) ?: "message"
                val answer = map["answer"] as? String
                val conv = map["conversation_id"] as? String
                val mid = map["message_id"] as? String
                val message = map["message"] as? String
                emit(
                    StreamEvent(
                        event = event,
                        answer = answer ?: message,
                        conversationId = conv,
                        messageId = mid,
                        raw = map,
                    ),
                )
                if (event == "error" || event == "message_end") {
                    // keep reading until stream ends for any trailing events
                }
            }
        }
    }.flowOn(Dispatchers.IO)
}
