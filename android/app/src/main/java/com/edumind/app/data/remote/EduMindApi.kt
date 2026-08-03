package com.edumind.app.data.remote

import com.edumind.app.data.model.CatalogResponse
import com.edumind.app.data.model.ChatBlockingResponse
import com.edumind.app.data.model.ChatRequest
import com.edumind.app.data.model.HealthResponse
import com.edumind.app.data.model.ParametersResponse
import com.edumind.app.data.model.PracticesResponse
import com.edumind.app.data.model.TopicDto
import com.edumind.app.data.model.TopicsResponse
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

interface EduMindApi {
    @GET("api/v1/health")
    suspend fun health(): HealthResponse

    @GET("api/v1/catalog")
    suspend fun catalog(): CatalogResponse

    @GET("api/v1/topics")
    suspend fun topics(
        @Query("subject") subject: String? = null,
        @Query("stage") stage: String? = null,
        @Query("type") type: String? = null,
        @Query("chapter") chapter: String? = null,
        @Query("q") q: String? = null,
    ): TopicsResponse

    @GET("api/v1/topics/{id}")
    suspend fun topicDetail(@Path("id") id: String): TopicDto

    @GET("api/v1/practices")
    suspend fun practices(
        @Query("subject") subject: String? = null,
        @Query("stage") stage: String? = null,
        @Query("topic_id") topicId: String? = null,
    ): PracticesResponse

    @GET("api/v1/parameters")
    suspend fun parameters(
        @Query("subject") subject: String,
        @Query("user") user: String,
    ): ParametersResponse

    @POST("api/v1/chat")
    suspend fun chatBlocking(@Body body: ChatRequest): ChatBlockingResponse
}
