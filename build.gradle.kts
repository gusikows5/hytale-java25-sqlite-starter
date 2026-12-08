plugins {
    java
    id("com.gradleup.shadow") version "9.0.0-beta12"
}

group = "gg.orbisforge"
version = "1.0.0"

java {
    toolchain {
        languageVersion.set(JavaLanguageVersion.of(25))
    }
}

repositories {
    mavenCentral()
    maven("https://maven.hytale-modding.info/releases")
}

dependencies {
    // Official Hytale Server Java 25 API — strictly compileOnly (never shade into plugin JAR!)
    compileOnly("com.hypixel.hytale:Server:0.7.7")

    // SQLite WAL JDBC driver — MUST exclude org.slf4j so it never collides with HytaleServer's logger
    implementation("org.xerial:sqlite-jdbc:3.49.1.0") {
        exclude(group = "org.slf4j", module = "slf4j-api")
    }
    implementation("com.google.code.gson:gson:2.11.0")
}

tasks.shadowJar {
    archiveClassifier.set("")
    // CRITICAL 1: Strip any transitive SLF4J classes/service descriptors
    exclude("org/slf4j/**")
    exclude("META-INF/services/org.slf4j.*")
    exclude("META-INF/maven/org.slf4j/**")

    // CRITICAL 2: Relocate Gson, NEVER relocate org.sqlite (native .so/.dll JNI binding requires org.sqlite.*)
    relocate("com.google.gson", "gg.orbisforge.starter.shaded.gson")
}
