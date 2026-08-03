package com.edumind.app.ui.catalog

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.edumind.app.data.model.CatalogResponse
import com.edumind.app.data.model.SubjectDto
import com.edumind.app.data.model.TopicDto
import com.edumind.app.data.repository.EduMindRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SubjectListUiState(
    val loading: Boolean = true,
    val error: String? = null,
    val catalog: CatalogResponse? = null,
    val stage: String = "junior",
)

@HiltViewModel
class SubjectListViewModel @Inject constructor(
    private val repo: EduMindRepository,
) : ViewModel() {
    private val _ui = MutableStateFlow(SubjectListUiState())
    val ui: StateFlow<SubjectListUiState> = _ui.asStateFlow()

    init {
        viewModelScope.launch {
            repo.ensureUserId()
            repo.preferredStage().collect { stage ->
                _ui.value = _ui.value.copy(stage = stage)
            }
        }
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _ui.value = _ui.value.copy(loading = true, error = null)
            runCatching { repo.catalog() }
                .onSuccess { _ui.value = _ui.value.copy(loading = false, catalog = it) }
                .onFailure {
                    _ui.value = _ui.value.copy(
                        loading = false,
                        error = it.message ?: "加载失败",
                    )
                }
        }
    }

    fun selectStage(stage: String) {
        viewModelScope.launch {
            repo.setStage(stage)
            _ui.value = _ui.value.copy(stage = stage)
        }
    }

    fun subjectsForStage(): List<SubjectDto> {
        val stage = _ui.value.stage
        return _ui.value.catalog?.subjects.orEmpty().filter { s ->
            s.stages.isEmpty() || stage in s.stages
        }
    }
}

data class TopicListUiState(
    val loading: Boolean = true,
    val error: String? = null,
    val topics: List<TopicDto> = emptyList(),
    val chapters: List<String> = emptyList(),
    val selectedChapter: String? = null,
)

@HiltViewModel
class TopicListViewModel @Inject constructor(
    private val repo: EduMindRepository,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {
    val subject: String = savedStateHandle["subject"] ?: "math"
    val stage: String = savedStateHandle["stage"] ?: "junior"

    private val _ui = MutableStateFlow(TopicListUiState())
    val ui: StateFlow<TopicListUiState> = _ui.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _ui.value = _ui.value.copy(loading = true, error = null)
            runCatching { repo.topics(subject, stage) }
                .onSuccess { resp ->
                    _ui.value = _ui.value.copy(
                        loading = false,
                        topics = resp.topics,
                        chapters = resp.chapters.map { it.name },
                    )
                }
                .onFailure {
                    _ui.value = _ui.value.copy(loading = false, error = it.message ?: "加载失败")
                }
        }
    }

    fun selectChapter(chapter: String?) {
        _ui.value = _ui.value.copy(selectedChapter = chapter)
    }

    fun filteredTopics(): List<TopicDto> {
        val ch = _ui.value.selectedChapter
        return if (ch.isNullOrBlank()) _ui.value.topics
        else _ui.value.topics.filter { it.chapter == ch }
    }
}

data class TopicDetailUiState(
    val loading: Boolean = true,
    val error: String? = null,
    val topic: TopicDto? = null,
    val isFavorite: Boolean = false,
    val isLearned: Boolean = false,
)

@HiltViewModel
class TopicDetailViewModel @Inject constructor(
    private val repo: EduMindRepository,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {
    val topicId: String = savedStateHandle["topicId"] ?: ""

    private val _ui = MutableStateFlow(TopicDetailUiState())
    val ui: StateFlow<TopicDetailUiState> = _ui.asStateFlow()

    val isFavorite = repo.isFavorite(topicId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), false)
    val isLearned = repo.isLearned(topicId)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), false)

    init {
        viewModelScope.launch {
            isFavorite.collect { fav -> _ui.value = _ui.value.copy(isFavorite = fav) }
        }
        viewModelScope.launch {
            isLearned.collect { learned -> _ui.value = _ui.value.copy(isLearned = learned) }
        }
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _ui.value = _ui.value.copy(loading = true, error = null)
            runCatching { repo.topicDetail(topicId) }
                .onSuccess { _ui.value = _ui.value.copy(loading = false, topic = it) }
                .onFailure {
                    _ui.value = _ui.value.copy(loading = false, error = it.message ?: "加载失败")
                }
        }
    }

    fun toggleFavorite() {
        val topic = _ui.value.topic ?: return
        val stage = topic.stage ?: topic.stages.firstOrNull() ?: "junior"
        viewModelScope.launch {
            repo.setFavorite(topic, stage, !_ui.value.isFavorite)
        }
    }

    fun markLearned() {
        val topic = _ui.value.topic ?: return
        val stage = topic.stage ?: topic.stages.firstOrNull() ?: "junior"
        viewModelScope.launch { repo.markLearned(topic, stage) }
    }
}
