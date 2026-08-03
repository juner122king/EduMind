package com.edumind.app.ui.practice

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.edumind.app.data.local.WrongQuestionEntity
import com.edumind.app.data.model.PracticeDto
import com.edumind.app.data.repository.EduMindRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class PracticeUiState(
    val loading: Boolean = true,
    val error: String? = null,
    val practices: List<PracticeDto> = emptyList(),
    val wrongItems: List<WrongQuestionEntity> = emptyList(),
    val wrongCount: Int = 0,
    val showWrongOnly: Boolean = false,
    val subject: String = "math",
    val stage: String = "junior",
    val topicId: String = "",
)

@HiltViewModel
class PracticeViewModel @Inject constructor(
    private val repo: EduMindRepository,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {

    private val _ui = MutableStateFlow(
        PracticeUiState(
            subject = savedStateHandle.get<String>("subject")?.takeIf { it.isNotBlank() } ?: "math",
            stage = savedStateHandle.get<String>("stage")?.takeIf { it.isNotBlank() } ?: "junior",
            topicId = savedStateHandle.get<String>("topicId").orEmpty(),
        ),
    )
    val ui: StateFlow<PracticeUiState> = _ui.asStateFlow()

    init {
        viewModelScope.launch {
            repo.wrongQuestions().collect { list ->
                _ui.update { it.copy(wrongItems = list, wrongCount = list.size) }
            }
        }
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _ui.update { it.copy(loading = true, error = null) }
            val subject = _ui.value.subject.takeIf { it.isNotBlank() }
            val stage = _ui.value.stage.takeIf { it.isNotBlank() }
            val topicId = _ui.value.topicId.takeIf { it.isNotBlank() }
            runCatching {
                repo.practices(subject = subject, stage = stage, topicId = topicId)
            }.onSuccess { list ->
                _ui.update { it.copy(loading = false, practices = list) }
            }.onFailure { e ->
                _ui.update { it.copy(loading = false, error = e.message ?: "加载失败") }
            }
        }
    }

    fun showWrongOnly(show: Boolean) {
        _ui.update { it.copy(showWrongOnly = show) }
    }

    fun checkAnswer(practice: PracticeDto, userAnswer: String): Boolean {
        val normalizedUser = userAnswer.trim().lowercase().replace("\\s+".toRegex(), "")
        val normalizedAns = practice.answer.trim().lowercase().replace("\\s+".toRegex(), "")
        val ok = when {
            normalizedAns.isBlank() -> true // self-check
            normalizedUser.isBlank() -> false
            normalizedAns.contains(normalizedUser) || normalizedUser.contains(normalizedAns) -> true
            else -> false
        }
        if (!ok && userAnswer.isNotBlank()) {
            viewModelScope.launch {
                repo.recordWrong(
                    practice = practice,
                    userAnswer = userAnswer,
                    subject = _ui.value.subject.ifBlank { "math" },
                    stage = _ui.value.stage.ifBlank { "junior" },
                )
            }
        } else if (ok) {
            viewModelScope.launch { repo.clearWrong(practice.id) }
        }
        return ok
    }

    fun clearWrong(practiceId: String) {
        viewModelScope.launch { repo.clearWrong(practiceId) }
    }
}
