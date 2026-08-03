package com.edumind.app.ui.practice

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.edumind.app.ui.catalog.ErrorBox
import com.edumind.app.ui.catalog.LoadingBox

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PracticeScreen(
    onAskAi: (subject: String, stage: String, prompt: String) -> Unit,
    viewModel: PracticeViewModel = hiltViewModel(),
) {
    val state by viewModel.ui.collectAsStateWithLifecycle()
    val drafts = remember { mutableStateMapOf<String, String>() }
    val feedback = remember { mutableStateMapOf<String, String>() }

    Scaffold(
        topBar = { TopAppBar(title = { Text("练习 · 错题本") }) },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding),
        ) {
            Row(
                Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                FilterChip(
                    selected = !state.showWrongOnly,
                    onClick = { viewModel.showWrongOnly(false) },
                    label = { Text("练习") },
                )
                FilterChip(
                    selected = state.showWrongOnly,
                    onClick = { viewModel.showWrongOnly(true) },
                    label = { Text("错题本 (${state.wrongCount})") },
                )
            }

            when {
                state.loading -> LoadingBox()
                state.error != null -> ErrorBox(state.error!!, viewModel::refresh)
                state.showWrongOnly -> {
                    LazyColumn(
                        contentPadding = PaddingValues(16.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        if (state.wrongItems.isEmpty()) {
                            item { Text("暂无错题，去做几道练习吧。") }
                        }
                        items(state.wrongItems, key = { it.practiceId }) { w ->
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(14.dp)) {
                                    Text(w.prompt, fontWeight = FontWeight.Medium)
                                    Spacer(Modifier.height(6.dp))
                                    Text("你的作答：${w.userAnswer}", style = MaterialTheme.typography.bodySmall)
                                    Text("参考：${w.correctAnswer}", style = MaterialTheme.typography.bodySmall)
                                    Spacer(Modifier.height(8.dp))
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(onClick = {
                                            onAskAi(w.subject, w.stage, "请讲解这道题：${w.prompt}")
                                        }) { Text("问 AI") }
                                        Button(onClick = { viewModel.clearWrong(w.practiceId) }) {
                                            Text("已掌握")
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                else -> {
                    LazyColumn(
                        contentPadding = PaddingValues(16.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        if (state.practices.isEmpty()) {
                            item {
                                Text(
                                    "当前筛选下暂无例题。可在「学」中打开带「例题」标签的知识点。",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                        }
                        items(state.practices, key = { it.id }) { p ->
                            Card(Modifier.fillMaxWidth()) {
                                Column(Modifier.padding(14.dp)) {
                                    Text(p.prompt, fontWeight = FontWeight.Medium)
                                    Spacer(Modifier.height(8.dp))
                                    OutlinedTextField(
                                        value = drafts[p.id].orEmpty(),
                                        onValueChange = { drafts[p.id] = it },
                                        modifier = Modifier.fillMaxWidth(),
                                        placeholder = { Text("写下你的答案") },
                                        minLines = 2,
                                    )
                                    if (feedback[p.id] != null) {
                                        Spacer(Modifier.height(6.dp))
                                        Text(
                                            feedback[p.id]!!,
                                            color = MaterialTheme.colorScheme.primary,
                                            style = MaterialTheme.typography.bodySmall,
                                        )
                                    }
                                    Spacer(Modifier.height(8.dp))
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Button(onClick = {
                                            val ans = drafts[p.id].orEmpty()
                                            val ok = viewModel.checkAnswer(p, ans)
                                            feedback[p.id] = if (ok) {
                                                "不错！参考：${p.answer}"
                                            } else {
                                                "再想想。参考：${p.answer}"
                                            }
                                        }) { Text("对照答案") }
                                        OutlinedButton(onClick = {
                                            onAskAi(
                                                state.subject.ifBlank { "math" },
                                                state.stage.ifBlank { "junior" },
                                                "请讲解这道题：${p.prompt}",
                                            )
                                        }) { Text("问 AI") }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
