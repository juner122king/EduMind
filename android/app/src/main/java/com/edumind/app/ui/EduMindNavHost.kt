package com.edumind.app.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Chat
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.filled.EditNote
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.edumind.app.ui.catalog.SubjectListScreen
import com.edumind.app.ui.catalog.TopicDetailScreen
import com.edumind.app.ui.catalog.TopicListScreen
import com.edumind.app.ui.chat.ChatScreen
import com.edumind.app.ui.practice.PracticeScreen
import com.edumind.app.ui.profile.ProfileScreen
import java.net.URLEncoder
import java.nio.charset.StandardCharsets

private data class Tab(val route: String, val label: String, val icon: ImageVector)

private val tabs = listOf(
    Tab("learn", "学", Icons.AutoMirrored.Filled.MenuBook),
    Tab("ask", "问", Icons.AutoMirrored.Filled.Chat),
    Tab("practice", "练", Icons.Filled.EditNote),
    Tab("me", "我", Icons.Filled.Person),
)

@Composable
fun EduMindNavHost() {
    val navController = rememberNavController()
    val backStack by navController.currentBackStackEntryAsState()
    val currentRoute = backStack?.destination?.route.orEmpty()

    val bottomVisible = currentRoute in setOf("learn", "ask", "practice", "me") ||
        currentRoute.startsWith("topics/") ||
        currentRoute.startsWith("chat/") ||
        currentRoute.startsWith("drill/")

    Scaffold(
        bottomBar = {
            if (bottomVisible) {
                NavigationBar {
                    tabs.forEach { tab ->
                        val selected = when (tab.route) {
                            "learn" -> currentRoute == "learn" ||
                                currentRoute.startsWith("topics/") ||
                                currentRoute.startsWith("topic/")
                            "ask" -> currentRoute == "ask" || currentRoute.startsWith("chat/")
                            "practice" -> currentRoute == "practice" || currentRoute.startsWith("drill/")
                            else -> currentRoute == tab.route
                        }
                        NavigationBarItem(
                            selected = selected,
                            onClick = {
                                navController.navigate(tab.route) {
                                    popUpTo(navController.graph.findStartDestination().id) {
                                        saveState = true
                                    }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            },
                            icon = { Icon(tab.icon, contentDescription = tab.label) },
                            label = { Text(tab.label) },
                        )
                    }
                }
            }
        },
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = "learn",
            modifier = Modifier.padding(padding),
        ) {
            composable("learn") {
                SubjectListScreen(
                    onOpenSubject = { subjectId, stage ->
                        navController.navigate("topics/$subjectId/$stage")
                    },
                )
            }
            composable(
                route = "topics/{subject}/{stage}",
                arguments = listOf(
                    navArgument("subject") { type = NavType.StringType },
                    navArgument("stage") { type = NavType.StringType },
                ),
            ) {
                TopicListScreen(
                    subject = it.arguments?.getString("subject").orEmpty(),
                    stage = it.arguments?.getString("stage").orEmpty(),
                    onBack = { navController.popBackStack() },
                    onOpenTopic = { id -> navController.navigate("topic/$id") },
                )
            }
            composable(
                route = "topic/{topicId}",
                arguments = listOf(navArgument("topicId") { type = NavType.StringType }),
            ) {
                TopicDetailScreen(
                    topicId = it.arguments?.getString("topicId").orEmpty(),
                    onBack = { navController.popBackStack() },
                    onAskAi = { subject, stage, id, title ->
                        val enc = URLEncoder.encode(title, StandardCharsets.UTF_8.toString())
                        navController.navigate("chat/$subject/$stage/$id/$enc") {
                            launchSingleTop = true
                        }
                    },
                    onPractice = { subject, stage, id ->
                        navController.navigate("drill/$subject/$stage/$id") {
                            launchSingleTop = true
                        }
                    },
                )
            }
            composable("ask") {
                ChatScreen(viewModel = hiltViewModel())
            }
            composable(
                route = "chat/{subject}/{stage}/{topicId}/{title}",
                arguments = listOf(
                    navArgument("subject") { type = NavType.StringType },
                    navArgument("stage") { type = NavType.StringType },
                    navArgument("topicId") { type = NavType.StringType },
                    navArgument("title") { type = NavType.StringType },
                ),
            ) {
                ChatScreen(viewModel = hiltViewModel())
            }
            composable("practice") {
                PracticeScreen(
                    onAskAi = { subject, stage, prompt ->
                        val enc = URLEncoder.encode(prompt.take(80), StandardCharsets.UTF_8.toString())
                        navController.navigate("chat/$subject/$stage/_/$enc")
                    },
                )
            }
            composable(
                route = "drill/{subject}/{stage}/{topicId}",
                arguments = listOf(
                    navArgument("subject") { type = NavType.StringType },
                    navArgument("stage") { type = NavType.StringType },
                    navArgument("topicId") { type = NavType.StringType },
                ),
            ) {
                PracticeScreen(
                    onAskAi = { subject, stage, prompt ->
                        val enc = URLEncoder.encode(prompt.take(80), StandardCharsets.UTF_8.toString())
                        navController.navigate("chat/$subject/$stage/_/$enc")
                    },
                )
            }
            composable("me") {
                ProfileScreen(
                    onOpenTopic = { id -> navController.navigate("topic/$id") },
                )
            }
        }
    }
}
