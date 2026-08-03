package com.edumind.app.ui.chat

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.edumind.app.data.repository.EduMindRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.net.URLDecoder
import java.util.UUID
import javax.inject.Inject

enum class ChatRole { User, Assistant }

data class ChatMessage(
    val id: String = UUID.randomUUID().toString(),
    val role: ChatRole,
    val text: String,
    val streaming: Boolean = false,
)

data class ChatUiState(
    val subject: String = "math",
    val stage: String = "junior",
    val topicId: String = "",
    val seedTitle: String = "",
    val messages: List<ChatMessage> = emptyList(),
    val conversationId: String? = null,
    val sending: Boolean = false,
    val error: String? = null,
)

@HiltViewModel
class ChatViewModel @Inject constructor(
    private val repo: EduMindRepository,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {

    private val _ui = MutableStateFlow(
        ChatUiState(
            subject = savedStateHandle.get<String>("subject")?.takeIf { it.isNotBlank() } ?: "math",
            stage = savedStateHandle.get<String>("stage")?.takeIf { it.isNotBlank() } ?: "junior",
            topicId = savedStateHandle.get<String>("topicId").orEmpty(),
            seedTitle = savedStateHandle.get<String>("title")
                ?.let { runCatching { URLDecoder.decode(it, "UTF-8") }.getOrDefault(it) }
                .orEmpty(),
        ),
    )
    val ui: StateFlow<ChatUiState> = _ui.asStateFlow()

    private var streamJob: Job? = null
    private var userId: String = ""

    init {
        viewModelScope.launch {
            userId = repo.ensureUserId()
            if (_ui.value.stage == "junior") {
                repo.preferredStage().collect { stage ->
                    if (_ui.value.messages.isEmpty() && savedStateHandle.get<String>("stage").isNullOrBlank()) {
                        _ui.update { it.copy(stage = stage) }
                    }
                }
            }
        }
    }

    fun setSubject(subject: String) {
        _ui.update {
            it.copy(
                subject = subject,
                conversationId = null,
                messages = emptyList(),
                error = null,
            )
        }
        viewModelScope.launch { repo.setSubject(subject) }
    }

    fun setStage(stage: String) {
        _ui.update { it.copy(stage = stage) }
        viewModelScope.launch { repo.setStage(stage) }
    }

    fun newConversation() {
        streamJob?.cancel()
        _ui.update {
            it.copy(
                messages = emptyList(),
                conversationId = null,
                sending = false,
                error = null,
                topicId = "",
                seedTitle = "",
            )
        }
    }

    fun send(query: String) {
        if (_ui.value.sending) return
        streamJob?.cancel()
        val userMsg = ChatMessage(role = ChatRole.User, text = query)
        val assistantId = UUID.randomUUID().toString()
        val assistantMsg = ChatMessage(id = assistantId, role = ChatRole.Assistant, text = "", streaming = true)
        _ui.update {
            it.copy(
                messages = it.messages + userMsg + assistantMsg,
                sending = true,
                error = null,
            )
        }

        streamJob = viewModelScope.launch {
            if (userId.isBlank()) userId = repo.ensureUserId()
            val stage = _ui.value.stage
            val subject = _ui.value.subject
            val topicId = _ui.value.topicId.takeIf { it.isNotBlank() }
            val conv = _ui.value.conversationId
            // Soft stage prefix helps retrieval when Dify variable not configured
            val fullQuery = if (query.contains("【学段")) query else "【学段：${stageLabel(stage)}】$query"

            try {
                repo.chatStreaming(
                    subject = subject,
                    query = fullQuery,
                    user = userId,
                    conversationId = conv,
                    stage = stage,
                    topicId = topicId,
                ).collect { event ->
                    when (event.event) {
                        "message", "agent_message" -> {
                            val delta = event.answer.orEmpty()
                            if (delta.isNotEmpty()) {
                                appendAssistant(assistantId, delta)
                            }
                            event.conversationId?.let { cid ->
                                _ui.update { s -> s.copy(conversationId = cid) }
                            }
                        }
                        "message_end" -> {
                            event.conversationId?.let { cid ->
                                _ui.update { s -> s.copy(conversationId = cid) }
                            }
                            finishAssistant(assistantId)
                        }
                        "error" -> {
                            val err = event.answer ?: "对话出错"
                            // fallback blocking
                            runCatching {
                                repo.chatBlocking(
                                    subject = subject,
                                    query = fullQuery,
                                    user = userId,
                                    conversationId = conv,
                                    stage = stage,
                                    topicId = topicId,
                                )
                            }.onSuccess { resp ->
                                setAssistantText(assistantId, resp.answer.orEmpty().ifBlank { err })
                                _ui.update { s ->
                                    s.copy(conversationId = resp.conversationId ?: s.conversationId)
                                }
                            }.onFailure {
                                setAssistantText(assistantId, err)
                                _ui.update { s -> s.copy(error = err) }
                            }
                            finishAssistant(assistantId)
                        }
                        else -> {
                            // ignore ping / node events
                        }
                    }
                }
                finishAssistant(assistantId)
                // if still empty, try blocking once
                val last = _ui.value.messages.find { it.id == assistantId }
                if (last != null && last.text.isBlank()) {
                    val resp = repo.chatBlocking(
                        subject = subject,
                        query = fullQuery,
                        user = userId,
                        conversationId = _ui.value.conversationId,
                        stage = stage,
                        topicId = topicId,
                    )
                    setAssistantText(assistantId, resp.answer ?: "（无回复）")
                    _ui.update { s -> s.copy(conversationId = resp.conversationId ?: s.conversationId) }
                }
            } catch (e: Exception) {
                setAssistantText(assistantId, e.message ?: "网络错误")
                _ui.update { s -> s.copy(error = e.message, sending = false) }
            } finally {
                _ui.update { s -> s.copy(sending = false) }
                finishAssistant(assistantId)
            }
        }
    }

    private fun appendAssistant(id: String, delta: String) {
        _ui.update { s ->
            s.copy(
                messages = s.messages.map {
                    if (it.id == id) it.copy(text = it.text + delta, streaming = true) else it
                },
            )
        }
    }

    private fun setAssistantText(id: String, text: String) {
        _ui.update { s ->
            s.copy(
                messages = s.messages.map {
                    if (it.id == id) it.copy(text = text, streaming = false) else it
                },
            )
        }
    }

    private fun finishAssistant(id: String) {
        _ui.update { s ->
            s.copy(
                messages = s.messages.map {
                    if (it.id == id) it.copy(streaming = false) else it
                },
                sending = false,
            )
        }
    }

    private fun stageLabel(stage: String): String = when (stage) {
        "primary" -> "小学"
        "junior" -> "初中"
        "senior" -> "高中"
        else -> stage
    }
}
