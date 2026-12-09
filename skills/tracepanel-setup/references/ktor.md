# Ktor

Signs: `io.ktor:ktor-server-*` dependencies in `build.gradle(.kts)` /
`pom.xml`; `embeddedServer(...)` or `EngineMain` and `fun Application.module()`;
`application.conf` / `application.yaml` with a `ktor` block. Supported: Ktor 3,
Java 17+.

## Install

`<version>`: the latest `dev.tracepanel:tracepanel-ktor` from
tracepanel.dev/docs/java or Maven Central (0.16.0 at the time of writing).

```kotlin
// build.gradle.kts
dependencies {
    // On in Ktor's development mode only, off in production.
    implementation("dev.tracepanel:tracepanel-ktor:<version>")
}
```

Maven: the same coordinates as a normal `<dependency>`.

```bash
echo ".tracepanel/" >> .gitignore
```

The dependency goes into the production build, where Tracepanel stays off.

## Wire it

Ktor has no dependency injection for Tracepanel to find the DataSource or the
HTTP client by, so hand them over. A working setup looks like (Exposed on
Hikari, CIO client):

```kotlin
// Application.kt
import dev.tracepanel.core.Jdbc
import dev.tracepanel.ktor.Tracepanel
import dev.tracepanel.ktor.TracepanelClient

fun Application.module() {
    // The DataSource's SQL recorded
    val db = Database.connect(Jdbc.dataSource(dataSource(), "default"))
    val http = HttpClient(CIO) {
        install(ClientContentNegotiation) { json(Json { ignoreUnknownKeys = true }) }
        install(TracepanelClient)
    }

    install(Tracepanel)
    install(ContentNegotiation) { json() }
    install(StatusPages) { /* ... */ }
    routing { /* ... */ }
}
```

`Jdbc.dataSource(ds, "default")` wraps any `javax.sql.DataSource` (Hikari,
etc.); use the wrapped one wherever the app opens connections (Exposed,
jOOQ, plain JDBC).

Optional, to name the signed-in user:

```kotlin
import dev.tracepanel.ktor.tracepanelUser

customer?.also { tracepanelUser(it.id.toString(), it.email) } // inside a call
```

## Run

Tracepanel is on in Ktor's development mode: `-Dio.ktor.development=true` or
`ktor.development` in the config. `TRACEPANEL_ENABLED=1` forces it on,
`TRACEPANEL_ENABLED=0` off. A working setup turns development mode on for
`./gradlew run`:

```kotlin
// build.gradle.kts
application {
    mainClass = "shop.ApplicationKt"
    applicationDefaultJvmArgs = listOf("-Dio.ktor.development=true")
}
```

```bash
./gradlew run
```

The agent: on first start the SDK downloads the agent of its own version for
the platform (Maven Central `dev.tracepanel:tracepanel-agent`, else npm),
checks its checksum and caches it in `~/.cache/tracepanel/`
(`TRACEPANEL_CACHE_DIR` moves it). Offline it runs `tracepanel-agent` from
`PATH`; `TRACEPANEL_AGENT_BIN` names another binary. Mirror:
`TRACEPANEL_MAVEN_REPOSITORY`; proxy: `HTTPS_PROXY` or the JVM's proxy.

## Confirm traces

```bash
curl -i http://127.0.0.1:8080/api/catalog/products
```

- The response carries `Tracepanel-Id` and `Server-Timing`.
- HTML pages (`respondText`, `respondHtml`) and Swagger UI (`swaggerUI(...)`)
  get a badge that opens the panel.
- The console is on the app itself: `http://127.0.0.1:8080/__tracepanel__/`.
- The store is `.tracepanel/` in the app's working directory; `TRACEPANEL_DIR`
  moves it.
- The MCP tool `find_traces` lists the call.

## MCP command

The Java SDK is at 0.16 until its next release. The agent of 0.16 has no
`mcp install` and only the tools that read traces (no `request`, `check`,
`report` or `annotate`). Connect the agent of the SDK's version by hand, from
the project directory:

```bash
claude mcp add --scope project tracepanel -- npx -y @tracepanel/agent@0.16.0 mcp
```

Other clients get the same command (`npx`, args `["-y",
"@tracepanel/agent@0.16.0", "mcp"]`), as [mcp-by-hand.md](mcp-by-hand.md)
shows. `mcp install` and the tools that verify a change come to Java with its
next release.

## Pitfalls

- No development mode, no traces. Passing `-Dio.ktor.development=true` to
  `./gradlew` sets it on Gradle's JVM, not the app's; use
  `applicationDefaultJvmArgs`, the `run` task's `jvmArgs`, or
  `ktor.development` in the config.
- `applicationDefaultJvmArgs` also goes into the start scripts that
  `installDist`/`distZip` build. If those are the production artifact, set the
  flag only on the `run` task instead.
- SQL from a DataSource not passed through `Jdbc.dataSource(...)` and calls
  from an `HttpClient` without `install(TracepanelClient)` are not recorded.
- Console only answers localhost. In a container set
  `TRACEPANEL_CONSOLE_REMOTE=1`.
