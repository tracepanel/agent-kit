# Micronaut

Signs: `io.micronaut` dependencies or the `io.micronaut.application` /
`io.micronaut.platform` Gradle plugins in `build.gradle(.kts)` / `pom.xml`;
`Micronaut.run(...)` in the main class; `application.yml` /
`application.properties` with `micronaut.application.name`. Supported:
Micronaut 4.10 (Java 17+) and 5 (Java 25), with Netty.

## Install

`<version>`: the latest `dev.tracepanel:tracepanel-micronaut` from
tracepanel.dev/docs/java or Maven Central. Micronaut comes with the Java
SDK's next release: Maven Central has the SDK at 0.16.0, with Spring Boot
and Ktor only. Without `tracepanel-micronaut` there, tell the user and stop.

With the Micronaut Gradle plugin, `developmentOnly` already exists:

```kotlin
// build.gradle.kts
dependencies {
    developmentOnly("dev.tracepanel:tracepanel-micronaut:<version>")
}
```

Without the Micronaut Gradle plugin (plain `java` + `application`), a working
setup declares `developmentOnly` itself and puts it on `run` only:

```kotlin
// build.gradle.kts
val developmentOnly = configurations.dependencyScope("developmentOnly")
val developmentRuntimeClasspath = configurations.resolvable("developmentRuntimeClasspath") {
    extendsFrom(configurations.runtimeClasspath.get(), developmentOnly.get())
    attributes.attribute(Usage.USAGE_ATTRIBUTE, objects.named(Usage.JAVA_RUNTIME))
}

dependencies {
    add(developmentOnly.name, "dev.tracepanel:tracepanel-micronaut:<version>")
}

tasks.run {
    classpath = files(sourceSets.main.get().output, developmentRuntimeClasspath)
    // pass -Dmicronaut.environments=dev from the Gradle command line to the app
    systemProperty("micronaut.environments", providers.systemProperty("micronaut.environments").orElse("").get())
}
```

Maven: add `dev.tracepanel:tracepanel-micronaut` in a profile only
development runs use, as for Spring Boot (`<profile><id>dev</id>...`).

```bash
echo ".tracepanel/" >> .gitignore
```

## Wire it

No code. Micronaut finds Tracepanel's beans by itself:

- each request, named by route, with the controller method; the trace follows
  the request onto Micronaut's executors and, with `micronaut-reactor`,
  Reactor threads;
- errors a controller throws (4xx answers are not errors);
- every `DataSource` bean's SQL and transactions, Micronaut Data's
  `@Transactional` included;
- calls through Micronaut's HTTP clients, `@Client` interfaces included;
- the request's principal (Micronaut Security or your own).

## Run

Tracepanel turns on in a `dev`, `development` or `local` environment.
`TRACEPANEL_ENABLED=1` forces it on, `TRACEPANEL_ENABLED=0` off.

```bash
MICRONAUT_ENVIRONMENTS=dev ./gradlew run
# or, with the systemProperty pass-through above:
./gradlew run -Dmicronaut.environments=dev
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
- HTML pages and Swagger UI get a badge that opens the panel.
- The console is on the app itself: `http://127.0.0.1:8080/__tracepanel__/`.
- The store is `.tracepanel/` in the app's working directory; `TRACEPANEL_DIR`
  moves it.
- The MCP tool `find_traces` lists the request.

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

- Without the `dev`/`development`/`local` environment Tracepanel stays off and
  logs that once. `./gradlew run -Dmicronaut.environments=dev` sets the
  property on Gradle's JVM, not the app's, unless `tasks.run` passes it on (as
  above); `MICRONAUT_ENVIRONMENTS=dev` always reaches the app.
- A `DataSource` factory that declares its bean as a pool class (e.g.
  `HikariDataSource`) instead of `DataSource` stays unwrapped; the log says so.
  Declare the bean type as `javax.sql.DataSource`.
- Not recorded in Micronaut yet: tasks, scheduled jobs, Redis, messaging.
- Console only answers localhost. In a container set
  `TRACEPANEL_CONSOLE_REMOTE=1`.
- A frontend dev server in front of the API should proxy `/__tracepanel__/**`
  (with WebSockets) to the Micronaut app, next to `/api/**`.
