package com.edumind.app.data.repository

import com.edumind.app.data.local.FavoriteEntity
import com.edumind.app.data.local.LearningDao
import com.edumind.app.data.local.ProgressEntity
import com.edumind.app.data.local.UserPreferences
import com.edumind.app.data.local.WrongQuestionEntity
import com.edumind.app.data.model.CatalogResponse
import com.edumind.app.data.model.ChatBlockingResponse
import com.edumind.app.data.model.ChatRequest
import com.edumind.app.data.model.PracticeDto
import com.edumind.app.data.model.TopicDto
import com.edumind.app.data.model.TopicsResponse
import com.edumind.app.data.remote.ChatStreamClient
import com.edumind.app.data.remote.EduMindApi
import com.edumind.app.data.remote.StreamEvent
import kotlinx.coroutines.flow.Flow
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class EduMindRepository @Inject constructor(
    private val api: EduMindApi,
    private val streamClient: ChatStreamClient,
    private val dao: LearningDao,
    private val prefs: UserPreferences,
) {
    suspend fun ensureUserId(): String = prefs.ensureUserId()

    fun preferredStage(): Flow<String> = prefs.preferredStage
    fun preferredSubject(): Flow<String> = prefs.preferredSubject
    suspend fun setStage(stage: String) = prefs.setPreferredStage(stage)
    suspend fun setSubject(subject: String) = prefs.setPreferredSubject(subject)

    suspend fun catalog(): CatalogResponse = api.catalog()

    suspend fun topics(subject: String, stage: String, type: String? = null): TopicsResponse =
        api.topics(subject = subject, stage = stage, type = type)

    suspend fun topicDetail(id: String): TopicDto = api.topicDetail(id)

    suspend fun practices(subject: String?, stage: String?, topicId: String? = null): List<PracticeDto> =
        api.practices(subject = subject, stage = stage, topicId = topicId).practices

    suspend fun health() = api.health()

    suspend fun chatBlocking(
        subject: String,
        query: String,
        user: String,
        conversationId: String?,
        stage: String?,
        topicId: String?,
    ): ChatBlockingResponse {
        val inputs = buildMap {
            if (!stage.isNullOrBlank()) put("stage", stage)
            if (!topicId.isNullOrBlank()) put("topic_id", topicId)
        }
        return api.chatBlocking(
            ChatRequest(
                subject = subject,
                query = query,
                user = user,
                conversationId = conversationId,
                responseMode = "blocking",
                inputs = inputs,
            ),
        )
    }

    fun chatStreaming(
        subject: String,
        query: String,
        user: String,
        conversationId: String?,
        stage: String?,
        topicId: String?,
    ): Flow<StreamEvent> = streamClient.streamChat(
        subject = subject,
        query = query,
        user = user,
        conversationId = conversationId,
        stage = stage,
        topicId = topicId,
    )

    fun favorites(): Flow<List<FavoriteEntity>> = dao.observeFavorites()
    fun progress(): Flow<List<ProgressEntity>> = dao.observeProgress()
    fun wrongQuestions(): Flow<List<WrongQuestionEntity>> = dao.observeWrong()
    fun learnedCount(): Flow<Int> = dao.observeLearnedCount()
    fun wrongCount(): Flow<Int> = dao.observeWrongCount()
    fun isFavorite(topicId: String): Flow<Boolean> = dao.observeIsFavorite(topicId)
    fun isLearned(topicId: String): Flow<Boolean> = dao.observeIsLearned(topicId)

    suspend fun toggleFavorite(topic: TopicDto, stage: String) {
        // best-effort: caller may check state first
        dao.upsertFavorite(
            FavoriteEntity(
                topicId = topic.id,
                title = topic.title,
                subject = topic.subject,
                stage = stage,
            ),
        )
    }

    suspend fun removeFavorite(topicId: String) = dao.removeFavorite(topicId)

    suspend fun setFavorite(topic: TopicDto, stage: String, favorite: Boolean) {
        if (favorite) {
            dao.upsertFavorite(
                FavoriteEntity(
                    topicId = topic.id,
                    title = topic.title,
                    subject = topic.subject,
                    stage = stage,
                ),
            )
        } else {
            dao.removeFavorite(topic.id)
        }
    }

    suspend fun markLearned(topic: TopicDto, stage: String) {
        dao.markLearned(
            ProgressEntity(
                topicId = topic.id,
                title = topic.title,
                subject = topic.subject,
                stage = stage,
            ),
        )
    }

    suspend fun recordWrong(
        practice: PracticeDto,
        userAnswer: String,
        subject: String,
        stage: String,
    ) {
        dao.upsertWrong(
            WrongQuestionEntity(
                practiceId = practice.id,
                topicId = practice.topicId,
                prompt = practice.prompt,
                correctAnswer = practice.answer,
                userAnswer = userAnswer,
                subject = subject,
                stage = stage,
            ),
        )
    }

    suspend fun clearWrong(practiceId: String) = dao.removeWrong(practiceId)
}
