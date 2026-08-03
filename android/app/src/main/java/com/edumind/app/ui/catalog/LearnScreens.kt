package com.edumind.app.ui.catalog

import com.edumind.app.data.model.TopicDto
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.School
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun SubjectListScreen(
    onOpenSubject: (subjectId: String, stage: String) -> Unit,
    viewModel: SubjectListViewModel = hiltViewModel(),
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("EduMind · 学") },
            )
        },
    ) { padding ->
        when {
            state.loading && state.catalog == null -> LoadingBox(Modifier.padding(padding))
            state.error != null && state.catalog == null -> ErrorBox(
                message = state.error!!,
                onRetry = viewModel::refresh,
                modifier = Modifier.padding(padding),
            )
            else -> {
                LazyColumn(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(padding),
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    item {
                        Text("选择学段", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(8.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            state.catalog?.stages.orEmpty().forEach { stage ->
                                FilterChip(
                                    selected = state.stage == stage.id,
                                    onClick = { viewModel.selectStage(stage.id) },
                                    label = { Text(stage.name) },
                                    leadingIcon = if (state.stage == stage.id) {
                                        { Icon(Icons.Default.School, contentDescription = null) }
                                    } else null,
                                )
                            }
                        }
                    }
                    item {
                        val stats = state.catalog?.index
                        if (stats != null) {
                            Text(
                                "知识库 ${stats.topicCount} 篇 · 练习 ${stats.practiceCount} 题",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                    items(viewModel.subjectsForStage()) { subject ->
                        val available = subject.status == "available" || subject.configured
                        Card(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable(enabled = available) {
                                    onOpenSubject(subject.id, state.stage)
                                },
                            colors = CardDefaults.cardColors(
                                containerColor = if (available) {
                                    MaterialTheme.colorScheme.surface
                                } else {
                                    MaterialTheme.colorScheme.surfaceVariant
                                },
                            ),
                        ) {
                            Row(
                                Modifier.padding(16.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(subject.name, fontWeight = FontWeight.SemiBold)
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        subject.description.orEmpty(),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                    if (!available) {
                                        Spacer(Modifier.height(6.dp))
                                        Text(
                                            "即将开放",
                                            color = MaterialTheme.colorScheme.tertiary,
                                            style = MaterialTheme.typography.labelMedium,
                                        )
                                    }
                                }
                                if (!available) {
                                    Icon(Icons.Default.Lock, contentDescription = "即将开放")
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun TopicListScreen(
    subject: String,
    stage: String,
    onBack: () -> Unit,
    onOpenTopic: (String) -> Unit,
    viewModel: TopicListViewModel = hiltViewModel(),
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()
    val subjectLabel = when (subject) {
        "math" -> "数学"
        "chinese" -> "语文"
        else -> subject
    }
    val stageLabel = when (stage) {
        "primary" -> "小学"
        "junior" -> "初中"
        "senior" -> "高中"
        else -> stage
    }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("$stageLabel · $subjectLabel") },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "返回")
                    }
                },
            )
        },
    ) { padding ->
        when {
            state.loading -> LoadingBox(Modifier.padding(padding))
            state.error != null -> ErrorBox(state.error!!, viewModel::refresh, Modifier.padding(padding))
            else -> LazyColumn(
                Modifier
                    .fillMaxSize()
                    .padding(padding),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                item {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        FilterChip(
                            selected = state.selectedChapter == null,
                            onClick = { viewModel.selectChapter(null) },
                            label = { Text("全部") },
                        )
                        state.chapters.forEach { ch ->
                            FilterChip(
                                selected = state.selectedChapter == ch,
                                onClick = { viewModel.selectChapter(ch) },
                                label = { Text(ch) },
                            )
                        }
                    }
                }
                items(viewModel.filteredTopics(), key = { it.id }) { topic ->
                    Card(
                        Modifier
                            .fillMaxWidth()
                            .clickable { onOpenTopic(topic.id) },
                    ) {
                        Column(Modifier.padding(14.dp)) {
                            Text(topic.title, fontWeight = FontWeight.Medium)
                            Spacer(Modifier.height(4.dp))
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                AssistChip(onClick = {}, label = { Text(topic.typeLabel()) }, enabled = false)
                                if (!topic.chapter.isNullOrBlank()) {
                                    Text(
                                        topic.chapter,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TopicDetailScreen(
    topicId: String,
    onBack: () -> Unit,
    onAskAi: (subject: String, stage: String, topicId: String, title: String) -> Unit,
    onPractice: (subject: String, stage: String, topicId: String) -> Unit,
    viewModel: TopicDetailViewModel = hiltViewModel(),
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(state.topic?.title ?: "知识点") },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "返回")
                    }
                },
                actions = {
                    IconButton(onClick = viewModel::toggleFavorite) {
                        Icon(
                            if (state.isFavorite) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                            contentDescription = "收藏",
                        )
                    }
                },
            )
        },
    ) { padding ->
        when {
            state.loading -> LoadingBox(Modifier.padding(padding))
            state.error != null -> ErrorBox(state.error!!, viewModel::refresh, Modifier.padding(padding))
            state.topic != null -> {
                val topic = state.topic!!
                val stage = topic.stage ?: topic.stages.firstOrNull() ?: "junior"
                LazyColumn(
                    Modifier
                        .fillMaxSize()
                        .padding(padding)
                        .padding(horizontal = 16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    item {
                        Text(
                            topic.content.orEmpty().ifBlank { "（暂无正文）" },
                            style = MaterialTheme.typography.bodyLarge,
                        )
                    }
                    item {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(
                                onClick = {
                                    onAskAi(topic.subject, stage, topic.id, topic.title)
                                },
                                modifier = Modifier.weight(1f),
                            ) { Text("问 AI 讲解") }
                            OutlinedButton(
                                onClick = { onPractice(topic.subject, stage, topic.id) },
                                modifier = Modifier.weight(1f),
                            ) { Text("去做题") }
                        }
                        Spacer(Modifier.height(8.dp))
                        OutlinedButton(
                            onClick = viewModel::markLearned,
                            modifier = Modifier.fillMaxWidth(),
                            enabled = !state.isLearned,
                        ) {
                            Icon(Icons.Default.CheckCircle, contentDescription = null)
                            Spacer(Modifier.padding(4.dp))
                            Text(if (state.isLearned) "已标记掌握" else "标记已学")
                        }
                        Spacer(Modifier.height(24.dp))
                    }
                }
            }
        }
    }
}

private fun TopicDto.typeLabel(): String = when (type) {
    "example" -> "例题"
    "exam" -> "考点"
    else -> "知识点"
}

@Composable
fun LoadingBox(modifier: Modifier = Modifier) {
    Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator()
    }
}

@Composable
fun ErrorBox(message: String, onRetry: () -> Unit, modifier: Modifier = Modifier) {
    Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(message, color = MaterialTheme.colorScheme.error)
            Spacer(Modifier.height(12.dp))
            Button(onClick = onRetry) { Text("重试") }
        }
    }
}
