// Plugins resolve from Maven Central first (Spring Boot and dependency-management publish their plugin markers
// there), and from the Gradle Plugin Portal only as a fallback. With the portal alone, the Docker build's
// `gradlew dependencies` (no Gradle cache) failed on 2026-12-01 with "Could not find
// spring-boot-loader-tools:3.2.0" at plugins.gradle.org/m2 while CI's cached gradle test still passed.
pluginManagement {
    repositories {
        mavenCentral()
        gradlePluginPortal()
    }
}

rootProject.name = "mock-backend"
