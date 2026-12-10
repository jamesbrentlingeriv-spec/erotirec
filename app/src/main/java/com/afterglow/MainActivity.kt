package com.afterglow

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private val Ink = Color(0xFF2D1D28)
private val Berry = Color(0xFF913F66)
private val Rose = Color(0xFFF9EDF2)
private val Muted = Color(0xFF766B72)

private val genreOptions = listOf(
    "Romantasy", "Paranormal romance", "Dark romance", "Erotic romance",
    "Urban fantasy", "Fantasy", "Sci-fi romance", "Historical romance",
)
private val storyTagOptions = listOf(
    "Slow burn", "Enemies to lovers", "Friends to lovers", "Fated mates",
    "Forbidden love", "Morally gray", "Found family", "Vampires", "Shifters",
    "Witches", "Demons", "Why choose", "Power dynamics", "BDSM",
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(
                colorScheme = lightColorScheme(
                    primary = Berry,
                    onPrimary = Color.White,
                    secondary = Color(0xFFBC8051),
                    background = Color(0xFFFFFAFC),
                    surface = Color.White,
                    onSurface = Ink,
                )
            ) {
                AfterglowScreen()
            }
        }
    }
}

private data class Book(
    val title: String,
    val authors: List<String>,
    val description: String,
    val year: String,
    val source: String,
    val catalogUrl: String,
    val pdfUrl: String?,
    val oceanPdfUrl: String?,
    val auralibryAudiobookUrl: String?,
    val reason: String,
    val stores: Map<String, String>,
)

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun AfterglowScreen() {
    var keywords by remember { mutableStateOf("") }
    var selectedGenres by remember { mutableStateOf(setOf<String>()) }
    var customGenres by remember { mutableStateOf("") }
    var selectedTags by remember { mutableStateOf(setOf<String>()) }
    var customTags by remember { mutableStateOf("") }
    var authors by remember { mutableStateOf("") }
    var ageConfirmed by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var books by remember { mutableStateOf(emptyList<Book>()) }
    var sources by remember { mutableStateOf(emptyList<String>()) }
    val scope = rememberCoroutineScope()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 20.dp),
    ) {
        Column(modifier = Modifier.padding(top = 24.dp, bottom = 16.dp)) {
            Text(
                "AFTERGLOW  ·  18+",
                style = MaterialTheme.typography.labelLarge,
                color = Berry,
                fontWeight = FontWeight.Bold,
            )
            Text(
                "Find your next\nfavorite read.",
                style = MaterialTheme.typography.headlineLarge,
                fontWeight = FontWeight.Bold,
                color = Ink,
            )
            Text(
                "Thoughtful erotica recommendations, tailored to your mood.",
                style = MaterialTheme.typography.bodyMedium,
                color = Muted,
                modifier = Modifier.padding(top = 6.dp),
            )
        }

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Card(
                    shape = RoundedCornerShape(24.dp),
                    colors = CardDefaults.cardColors(containerColor = Rose),
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        OutlinedTextField(
                            value = keywords,
                            onValueChange = { keywords = it },
                            modifier = Modifier.fillMaxWidth(),
                            label = { Text("What is the story about?") },
                            placeholder = { Text("e.g. A dangerous alliance, fierce heroine, high heat...") },
                            minLines = 2,
                            keyboardOptions = KeyboardOptions(
                                capitalization = KeyboardCapitalization.Sentences,
                            ),
                        )
                        Text("Genres", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("Choose any that fit, or add your own.", style = MaterialTheme.typography.bodySmall, color = Muted)
                        TagPicker(
                            options = genreOptions,
                            selected = selectedGenres,
                            onSelectionChanged = { selectedGenres = it },
                        )
                        OutlinedTextField(
                            value = customGenres,
                            onValueChange = { customGenres = it },
                            modifier = Modifier.fillMaxWidth(),
                            label = { Text("More genres (comma-separated)") },
                            placeholder = { Text("Gothic romance, sword and sorcery") },
                            singleLine = true,
                        )
                        Text("Story tags & tropes", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("Pick multiple tropes, themes, or character types.", style = MaterialTheme.typography.bodySmall, color = Muted)
                        TagPicker(
                            options = storyTagOptions,
                            selected = selectedTags,
                            onSelectionChanged = { selectedTags = it },
                        )
                        OutlinedTextField(
                            value = customTags,
                            onValueChange = { customTags = it },
                            modifier = Modifier.fillMaxWidth(),
                            label = { Text("Add your own story tags") },
                            placeholder = { Text("Possessive hero, secret identity") },
                            singleLine = true,
                        )
                        OutlinedTextField(
                            value = authors,
                            onValueChange = { authors = it },
                            modifier = Modifier.fillMaxWidth(),
                            label = { Text("Authors (optional)") },
                            placeholder = { Text("Ilona Andrews, Joe Abercrombie") },
                            singleLine = true,
                        )
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Checkbox(
                                checked = ageConfirmed,
                                onCheckedChange = { ageConfirmed = it },
                            )
                            Text(
                                "I confirm I am 18 or older.",
                                style = MaterialTheme.typography.bodySmall,
                                color = Ink,
                            )
                        }
                        Button(
                            onClick = {
                                error = null
                                loading = true
                                scope.launch {
                                    try {
                                        val response = withContext(Dispatchers.IO) {
                                            searchBooks(
                                                keywords = keywords,
                                                genres = (selectedGenres + splitValues(customGenres)).toList(),
                                                tags = (selectedTags + splitValues(customTags)).toList(),
                                                authors = splitValues(authors),
                                            )
                                        }
                                        books = response.first
                                        sources = response.second
                                    } catch (exception: Exception) {
                                        error = exception.message ?: "Search failed. Please try again."
                                    } finally {
                                        loading = false
                                    }
                                }
                            },
                            modifier = Modifier.fillMaxWidth(),
                            enabled = ageConfirmed && !loading,
                        ) {
                            if (loading) {
                                CircularProgressIndicator(
                                    modifier = Modifier.size(18.dp),
                                    strokeWidth = 2.dp,
                                    color = Color.White,
                                )
                                Spacer(Modifier.size(8.dp))
                            }
                            Text(if (loading) "Finding your next read..." else "Find recommendations")
                        }
                        if (!ageConfirmed) {
                            Text(
                                "Confirm your age to search adult book recommendations.",
                                color = Muted,
                                style = MaterialTheme.typography.labelSmall,
                            )
                        }
                    }
                }
            }

            error?.let { message ->
                item {
                    Text(
                        message,
                        color = MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }

            if (books.isNotEmpty()) {
                item {
                    Column {
                        Text(
                            "Picked for you",
                            style = MaterialTheme.typography.titleLarge,
                            fontWeight = FontWeight.Bold,
                            color = Ink,
                        )
                        Text(
                            "Searched ${sources.joinToString(" and ")}",
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted,
                        )
                    }
                }
                items(books) { book ->
                    BookCard(book)
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TagPicker(
    options: List<String>,
    selected: Set<String>,
    onSelectionChanged: (Set<String>) -> Unit,
) {
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        options.forEach { option ->
            FilterChip(
                selected = option in selected,
                onClick = {
                    onSelectionChanged(if (option in selected) selected - option else selected + option)
                },
                label = { Text(option) },
            )
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BookCard(book: Book) {
    val context = LocalContext.current
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
    ) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(book.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
            val byline = book.authors.joinToString().ifBlank { "Author not listed" }
            Text(
                byline + if (book.year.isNotBlank()) " · ${book.year}" else "",
                style = MaterialTheme.typography.bodyMedium,
                color = Muted,
            )
            Text(book.reason, style = MaterialTheme.typography.bodyMedium, color = Ink)
            if (book.description.isNotBlank()) {
                Text(
                    book.description.take(320) + if (book.description.length > 320) "…" else "",
                    style = MaterialTheme.typography.bodySmall,
                    color = Muted,
                )
            }
            Text("Catalog: ${book.source}", style = MaterialTheme.typography.labelSmall, color = Muted)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                if (book.catalogUrl.isNotBlank()) {
                    LinkChip("Book details") { openLink(context, book.catalogUrl) }
                }
                book.stores.forEach { (name, url) ->
                    LinkChip(name) { openLink(context, url) }
                }
                book.pdfUrl?.let { pdf ->
                    LinkChip("Free PDF from Google Books") { openLink(context, pdf) }
                }
                book.oceanPdfUrl?.let { pdf ->
                    LinkChip("Ocean of PDF") { openLink(context, pdf) }
                }
                book.auralibryAudiobookUrl?.let { audiobook ->
                    LinkChip("Listen to Audiobook") { openLink(context, audiobook) }
                }
            }
        }
    }
}

@Composable
private fun LinkChip(label: String, onClick: () -> Unit) {
    FilterChip(
        selected = false,
        onClick = onClick,
        label = { Text(label) },
    )
}

private fun openLink(context: android.content.Context, url: String) {
    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
}

private fun splitValues(value: String): List<String> =
    value.split(",", ";").map { it.trim() }.filter { it.isNotBlank() }

private fun searchBooks(
    keywords: String,
    genres: List<String>,
    tags: List<String>,
    authors: List<String>,
): Pair<List<Book>, List<String>> {
    val url = URL("${BuildConfig.API_BASE_URL.trimEnd('/')}/recommend")
    val connection = (url.openConnection() as HttpURLConnection).apply {
        requestMethod = "POST"
        connectTimeout = 15_000
        readTimeout = 45_000
        doOutput = true
        setRequestProperty("Content-Type", "application/json; charset=utf-8")
    }
    try {
        val body = JSONObject()
            .put("keywords", keywords)
            .put("genres", JSONArray(genres))
            .put("tags", JSONArray(tags))
            .put("authors", JSONArray(authors))
        connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
        val status = connection.responseCode
        val stream = if (status in 200..299) connection.inputStream else connection.errorStream
        val text = stream?.bufferedReader()?.use { it.readText() }.orEmpty().trim()
        val payload = if (text.isNotEmpty()) {
            try {
                JSONObject(text)
            } catch (_: JSONException) {
                null
            }
        } else {
            null
        }
        if (status !in 200..299) {
            val detail = payload?.optString("detail")?.takeIf { it.isNotBlank() }
                ?: if (text.isNotBlank()) {
                    "Search failed (HTTP $status): ${text.take(300)}"
                } else {
                    "No error details were returned."
                }
            throw IllegalStateException(detail)
        }
        val resultPayload = payload
            ?: throw IllegalStateException("Unexpected non-JSON response from server (HTTP $status).")
        val recommendationArray = resultPayload.optJSONArray("recommendations") ?: JSONArray()
        val results = (0 until recommendationArray.length()).mapNotNull { index ->
            recommendationArray.optJSONObject(index)?.toBook()
        }
        if (results.isEmpty()) throw IllegalStateException("No matching books were found.")
        val sourceArray = resultPayload.optJSONArray("sources_searched") ?: JSONArray()
        val searchedSources = (0 until sourceArray.length()).map { sourceArray.optString(it) }
        return results to searchedSources
    } finally {
        connection.disconnect()
    }
}

private fun JSONObject.toBook(): Book {
    val authorArray = optJSONArray("authors") ?: JSONArray()
    val stores = buildMap {
        val storeObject = optJSONObject("marketplace_links") ?: JSONObject()
        val keys = storeObject.keys()
        while (keys.hasNext()) {
            val key = keys.next()
            val value = storeObject.optString(key)
            if (value.isNotBlank()) put(key, value)
        }

        val storeArray = optJSONArray("stores") ?: JSONArray()
        for (index in 0 until storeArray.length()) {
            val store = storeArray.optJSONObject(index)
            if (store != null) {
                val name = store.optString("name")
                    .ifBlank { store.optString("label") }
                val url = store.optString("url")
                    .ifBlank { store.optString("link") }
                if (name.isNotBlank() && url.isNotBlank()) put(name, url)
            }
        }
    }
    return Book(
        title = optString("title", "Untitled"),
        authors = (0 until authorArray.length()).map { authorArray.optString(it) },
        description = optString("description"),
        year = optString("year").ifBlank { optString("published_year") },
        source = optString("source", "Catalog"),
        catalogUrl = optString("catalog_url"),
        pdfUrl = optString("pdf_url").takeIf { it.isNotBlank() && it != "null" },
        oceanPdfUrl = optString("ocean_pdf_url").takeIf { it.isNotBlank() && it != "null" },
        auralibryAudiobookUrl = optString("auralibry_audiobook_url").takeIf { it.isNotBlank() && it != "null" },
        reason = optString("reason"),
        stores = stores,
    )
}
