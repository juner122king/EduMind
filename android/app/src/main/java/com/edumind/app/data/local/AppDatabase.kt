package com.edumind.app.data.local

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "favorites")
data class FavoriteEntity(
    @PrimaryKey val topicId: String,
    val title: String,
    val subject: String,
    val stage: String,
    val savedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "progress")
data class ProgressEntity(
    @PrimaryKey val topicId: String,
    val title: String,
    val subject: String,
    val stage: String,
    val learnedAt: Long = System.currentTimeMillis(),
)

@Entity(tableName = "wrong_questions")
data class WrongQuestionEntity(
    @PrimaryKey val practiceId: String,
    val topicId: String,
    val prompt: String,
    val correctAnswer: String,
    val userAnswer: String,
    val subject: String,
    val stage: String,
    val savedAt: Long = System.currentTimeMillis(),
)

@Dao
interface LearningDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertFavorite(item: FavoriteEntity)

    @Query("DELETE FROM favorites WHERE topicId = :topicId")
    suspend fun removeFavorite(topicId: String)

    @Query("SELECT * FROM favorites ORDER BY savedAt DESC")
    fun observeFavorites(): Flow<List<FavoriteEntity>>

    @Query("SELECT EXISTS(SELECT 1 FROM favorites WHERE topicId = :topicId)")
    fun observeIsFavorite(topicId: String): Flow<Boolean>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun markLearned(item: ProgressEntity)

    @Query("SELECT * FROM progress ORDER BY learnedAt DESC")
    fun observeProgress(): Flow<List<ProgressEntity>>

    @Query("SELECT EXISTS(SELECT 1 FROM progress WHERE topicId = :topicId)")
    fun observeIsLearned(topicId: String): Flow<Boolean>

    @Query("SELECT COUNT(*) FROM progress")
    fun observeLearnedCount(): Flow<Int>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertWrong(item: WrongQuestionEntity)

    @Query("DELETE FROM wrong_questions WHERE practiceId = :practiceId")
    suspend fun removeWrong(practiceId: String)

    @Query("SELECT * FROM wrong_questions ORDER BY savedAt DESC")
    fun observeWrong(): Flow<List<WrongQuestionEntity>>

    @Query("SELECT COUNT(*) FROM wrong_questions")
    fun observeWrongCount(): Flow<Int>
}

@Database(
    entities = [FavoriteEntity::class, ProgressEntity::class, WrongQuestionEntity::class],
    version = 1,
    exportSchema = false,
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun learningDao(): LearningDao
}
