package com.edumind.app.ui.profile

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.edumind.app.BuildConfig

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProfileScreen(
    onOpenTopic: (String) -> Unit,
    viewModel: ProfileViewModel = hiltViewModel(),
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()

    Scaffold(
        topBar = { TopAppBar(title = { Text("我的") }) },
    ) { padding ->
        LazyColumn(
            Modifier
                .fillMaxSize()
                .padding(padding),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text("学习概况", fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.height(8.dp))
                        Text("已学知识点：${state.learnedCount}")
                        Text("收藏：${state.favorites.size}")
                        Text("错题：${state.wrongCount}")
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "设备用户：${state.userId.ifBlank { "生成中…" }}",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        Text(
                            "当前学段：${stageLabel(state.stage)}",
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
            }
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text("服务", fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.height(6.dp))
                        Text("API：${BuildConfig.API_BASE_URL}", style = MaterialTheme.typography.bodySmall)
                        Text(
                            "健康检查：${state.healthText}",
                            style = MaterialTheme.typography.bodySmall,
                            color = if (state.healthOk) MaterialTheme.colorScheme.primary
                            else MaterialTheme.colorScheme.error,
                        )
                    }
                }
            }
            item {
                Text("收藏", style = MaterialTheme.typography.titleMedium)
            }
            if (state.favorites.isEmpty()) {
                item {
                    Text("暂无收藏", color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
            items(state.favorites, key = { it.topicId }) { fav ->
                Card(
                    Modifier
                        .fillMaxWidth()
                        .clickable { onOpenTopic(fav.topicId) },
                ) {
                    Column(Modifier.padding(14.dp)) {
                        Text(fav.title, fontWeight = FontWeight.Medium)
                        Text(
                            "${fav.subject} · ${stageLabel(fav.stage)}",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
            item {
                Text("最近已学", style = MaterialTheme.typography.titleMedium)
            }
            items(state.progress.take(20), key = { it.topicId }) { p ->
                Card(
                    Modifier
                        .fillMaxWidth()
                        .clickable { onOpenTopic(p.topicId) },
                ) {
                    Column(Modifier.padding(14.dp)) {
                        Text(p.title)
                        Text(
                            stageLabel(p.stage),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }
        }
    }
}

private fun stageLabel(stage: String): String = when (stage) {
    "primary" -> "小学"
    "junior" -> "初中"
    "senior" -> "高中"
    else -> stage
}
