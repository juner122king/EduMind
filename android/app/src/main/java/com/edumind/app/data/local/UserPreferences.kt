package com.edumind.app.data.local

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

private val Context.dataStore by preferencesDataStore(name = "edumind_prefs")

@Singleton
class UserPreferences @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    private val keyUserId = stringPreferencesKey("user_id")
    private val keyStage = stringPreferencesKey("preferred_stage")
    private val keySubject = stringPreferencesKey("preferred_subject")

    val userId: Flow<String> = context.dataStore.data.map { prefs ->
        prefs[keyUserId] ?: ""
    }

    val preferredStage: Flow<String> = context.dataStore.data.map { prefs ->
        prefs[keyStage] ?: "junior"
    }

    val preferredSubject: Flow<String> = context.dataStore.data.map { prefs ->
        prefs[keySubject] ?: "math"
    }

    suspend fun ensureUserId(): String {
        var id = ""
        context.dataStore.edit { prefs ->
            val existing = prefs[keyUserId]
            if (existing.isNullOrBlank()) {
                val created = "android:${UUID.randomUUID()}"
                prefs[keyUserId] = created
                id = created
            } else {
                id = existing
            }
        }
        return id
    }

    suspend fun setPreferredStage(stage: String) {
        context.dataStore.edit { it[keyStage] = stage }
    }

    suspend fun setPreferredSubject(subject: String) {
        context.dataStore.edit { it[keySubject] = subject }
    }
}
