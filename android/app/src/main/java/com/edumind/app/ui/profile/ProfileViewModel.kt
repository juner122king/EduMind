package com.edumind.app.ui.profile

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.edumind.app.data.local.FavoriteEntity
import com.edumind.app.data.local.ProgressEntity
import com.edumind.app.data.repository.EduMindRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ProfileUiState(
    val userId: String = "",
    val stage: String = "junior",
    val favorites: List<FavoriteEntity> = emptyList(),
    val progress: List<ProgressEntity> = emptyList(),
    val learnedCount: Int = 0,
    val wrongCount: Int = 0,
    val healthText: String = "检测中…",
    val healthOk: Boolean = false,
)

@HiltViewModel
class ProfileViewModel @Inject constructor(
    private val repo: EduMindRepository,
) : ViewModel() {

    private val _ui = MutableStateFlow(ProfileUiState())
    val ui: StateFlow<ProfileUiState> = _ui.asStateFlow()

    init {
        viewModelScope.launch {
            val uid = repo.ensureUserId()
            _ui.update { it.copy(userId = uid) }
        }
        viewModelScope.launch {
            combine(
                repo.favorites(),
                repo.progress(),
                repo.learnedCount(),
                repo.wrongCount(),
                repo.preferredStage(),
            ) { fav, prog, learned, wrong, stage ->
                ProfileUiState(
                    userId = _ui.value.userId,
                    stage = stage,
                    favorites = fav,
                    progress = prog,
                    learnedCount = learned,
                    wrongCount = wrong,
                    healthText = _ui.value.healthText,
                    healthOk = _ui.value.healthOk,
                )
            }.collect { _ui.value = it }
        }
        viewModelScope.launch {
            runCatching { repo.health() }
                .onSuccess {
                    _ui.update { s ->
                        s.copy(healthText = "正常", healthOk = true)
                    }
                }
                .onFailure { e ->
                    _ui.update { s ->
                        s.copy(healthText = e.message ?: "不可达", healthOk = false)
                    }
                }
        }
    }
}
