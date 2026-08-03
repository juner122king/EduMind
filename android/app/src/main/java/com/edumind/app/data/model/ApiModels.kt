package com.edumind.app.data.model

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class CatalogResponse(
    val stages: List<StageDto> = emptyList(),
    val subjects: List<SubjectDto> = emptyList(),
    val index: IndexStatsDto? = null,
)

@JsonClass(generateAdapter = true)
data class StageDto(
    val id: String,
    val name: String,
    val description: String? = null,
)

@JsonClass(generateAdapter = true)
data class SubjectDto(
    val id: String,
    val name: String,
    val description: String? = null,
    val stages: List<String> = emptyList(),
    val configured: Boolean = false,
    val status: String = "coming_soon",
    @Json(name = "chat_enabled") val chatEnabled: Boolean = false,
)

@JsonClass(generateAdapter = true)
data class IndexStatsDto(
    @Json(name = "topic_count") val topicCount: Int = 0,
    @Json(name = "practice_count") val practiceCount: Int = 0,
    @Json(name = "generated_at") val generatedAt: String? = null,
    val version: String? = null,
)

@JsonClass(generateAdapter = true)
data class TopicsResponse(
    val count: Int = 0,
    val chapters: List<ChapterDto> = emptyList(),
    val topics: List<TopicDto> = emptyList(),
)

@JsonClass(generateAdapter = true)
data class ChapterDto(
    val name: String,
    val count: Int = 0,
)

@JsonClass(generateAdapter = true)
data class TopicDto(
    val id: String,
    val title: String,
    val subject: String,
    val stages: List<String> = emptyList(),
    val stage: String? = null,
    val grade: String? = null,
    val chapter: String? = null,
    val type: String = "knowledge",
    val path: String? = null,
    val author: String? = null,
    val category: String? = null,
    val content: String? = null,
)

@JsonClass(generateAdapter = true)
data class PracticesResponse(
    val count: Int = 0,
    val practices: List<PracticeDto> = emptyList(),
)

@JsonClass(generateAdapter = true)
data class PracticeDto(
    val id: String,
    @Json(name = "topic_id") val topicId: String,
    val prompt: String,
    val answer: String = "",
    val type: String = "short_answer",
)

@JsonClass(generateAdapter = true)
data class ChatRequest(
    val subject: String,
    val query: String,
    val user: String,
    @Json(name = "conversation_id") val conversationId: String? = null,
    @Json(name = "response_mode") val responseMode: String = "blocking",
    val inputs: Map<String, String> = emptyMap(),
)

@JsonClass(generateAdapter = true)
data class ChatBlockingResponse(
    val answer: String? = null,
    @Json(name = "conversation_id") val conversationId: String? = null,
    @Json(name = "message_id") val messageId: String? = null,
    val subject: String? = null,
    val metadata: Map<String, Any?>? = null,
    val event: String? = null,
    val message: String? = null,
)

@JsonClass(generateAdapter = true)
data class HealthResponse(
    val status: String? = null,
    val dify: Map<String, Any?>? = null,
)

@JsonClass(generateAdapter = true)
data class ParametersResponse(
    val subject: String? = null,
    @Json(name = "opening_statement") val openingStatement: String? = null,
    @Json(name = "suggested_questions") val suggestedQuestions: List<String>? = null,
)
