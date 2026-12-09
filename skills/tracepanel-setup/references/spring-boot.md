# Spring Boot

Signs: `org.springframework.boot` plugin in `build.gradle(.kts)` or
`spring-boot-starter-parent` / `spring-boot-starter-*` in `pom.xml`;
`@SpringBootApplication`; `application.properties` / `application.yml`.
Java or Kotlin. Supported: Spring Boot 3.5 and 4 with Spring MVC, Java 17+.
WebFlux apps are not supported.

## Install

`<version>`: the latest `dev.tracepanel:tracepanel-spring-boot` from
tracepanel.dev/docs/java or Maven Central (0.16.0 at the time of writing).

Gradle (Kotlin DSL; Groovy is the same with `developmentOnly '...'`):

```kotlin
// build.gradle.kts
dependencies {
    // Tracepanel: development only, so the app's production jar never holds it.
    developmentOnly("dev.tracepanel:tracepanel-spring-boot:<version>")
}
```

Maven, in a profile only development runs use:

```xml
<!-- pom.xml -->
<profiles>
  <profile>
    <id>dev</id>
    <dependencies>
      <dependency>
        <groupId>dev.tracepanel</groupId>
        <artifactId>tracepanel-spring-boot</artifactId>
        <version><version></version>
      </dependency>
    </dependencies>
  </profile>
</profiles>
```

```bash
echo ".tracepanel/" >> .gitignore
```

## Wire it

No code. Spring Boot picks Tracepanel up by auto-configuration. Recorded with
no setup as soon as the library is on the classpath:

- requests (named by route, controller method as a span), errors, the session,
  the Spring Security principal;
- JDBC: Spring Data JPA / Hibernate, `JdbcTemplate`, `JdbcClient`, jOOQ, with
  transactions;
- `RestClient`, `RestTemplate`, `WebClient`, the JDK `HttpClient` bean;
- Lettuce / Spring Data Redis and the cache, Spring Data MongoDB;
- `@Async` runs as tasks linked to the request; `@Scheduled`,
  `CommandLineRunner`, `ApplicationRunner` as jobs;
- `KafkaTemplate` / `RabbitTemplate` sends, `@KafkaListener` /
  `@RabbitListener` messages as traces of their own;
- Logback and Log4j 2 records.

Optional, only if the app has no Spring Security principal to name the user:

```java
Tracepanel.setUser(id, username);
```

## Run

Tracepanel turns on with a `dev`, `development` or `local` Spring profile, or
with Spring Boot DevTools on the classpath. `TRACEPANEL_ENABLED=1` forces it
on, `TRACEPANEL_ENABLED=0` off.

```bash
# Gradle
./gradlew bootRun --args='--spring.profiles.active=dev'

# Maven: -Pdev adds the dependency, the property turns on Spring's dev profile
./mvnw spring-boot:run -Pdev -Dspring-boot.run.profiles=dev
```

The agent: on first start the SDK downloads the agent of its own version for
the platform (Maven Central `dev.tracepanel:tracepanel-agent`, else npm),
checks its checksum and caches it in `~/.cache/tracepanel/`
(`TRACEPANEL_CACHE_DIR` moves it). Offline it runs `tracepanel-agent` from
`PATH`; `TRACEPANEL_AGENT_BIN` names another binary. Mirror:
`TRACEPANEL_MAVEN_REPOSITORY` (Gradle builds with a mirror need it; Maven
reads `~/.m2/settings.xml`); proxy: `HTTPS_PROXY` or the JVM's proxy settings.

## Confirm traces

```bash
curl -i http://127.0.0.1:8080/api/catalog/products
```

- The response carries `Tracepanel-Id` and `Server-Timing`.
- HTML pages and Swagger UI (`/swagger-ui/index.html`) get a badge that opens
  the panel.
- The console is on the app itself: `http://127.0.0.1:8080/__tracepanel__/`.
- The store is `.tracepanel/` in the app's working directory (the project
  directory under `bootRun` / `spring-boot:run`); `TRACEPANEL_DIR` moves it.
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

- The dependency alone does nothing: without the `dev`/`development`/`local`
  profile (or DevTools) Tracepanel stays off and logs that once.
- Maven needs both: `-Pdev` (Maven profile with the dependency) and
  `-Dspring-boot.run.profiles=dev` (Spring profile that turns it on).
- WebFlux is not supported; Spring MVC only.
- Console only answers localhost. In a container or on a shared dev server
  set `TRACEPANEL_CONSOLE_REMOTE=1`.
- A frontend dev server in front of the API (Angular `ng serve`, Vite) should
  proxy `/__tracepanel__/**` (with WebSockets) to the Spring app, next to
  `/api/**`, so the console and panel share the page's origin:

  ```js
  // proxy.conf.mjs (Angular)
  export default {
    "/api/**": { target, changeOrigin: false },
    "/__tracepanel__/**": { target, changeOrigin: false, ws: true },
  };
  ```

- An async Log4j 2 logger writes on another thread; its records are not in
  the trace.
