## Overview

Add support for generating projects in Rust, Java/Kotlin, and C# (in addition to existing Python and JavaScript/TypeScript).

## Scope

### In Scope

- Rust support (Actix, Rocket, Axum frameworks)
- Java/Kotlin support (Spring Boot, Micronaut frameworks)
- C# support (.NET, ASP.NET Core frameworks)
- Language detection from requirements
- Framework-specific code generation
- Language-specific testing and linting

### Out of Scope

- Ruby, PHP, Go (future tiers)
- Custom framework support
- Language mixing (polyglot projects)

## Features

**Language Detection**:

- Parse requirements for language keywords
- If not specified, ask during plan generation
- Architecture agent recommends language based on requirements

**Rust Support**:

- Frameworks: Actix, Rocket, Axum
- Package manager: cargo
- Testing: cargo test
- Linting: clippy
- Formatting: rustfmt

**Java/Kotlin Support**:

- Frameworks: Spring Boot, Micronaut
- Package manager: maven, gradle
- Testing: JUnit
- Linting: Checkstyle, ktlint
- Formatting: google-java-format, ktfmt

**C# Support**:

- Frameworks: .NET, ASP.NET Core
- Package manager: NuGet
- Testing: xUnit, NUnit
- Linting: StyleCop
- Formatting: dotnet format

**Code Generation**:

- Language-specific templates
- Framework-specific boilerplate
- Idiomatic code for each language
- Language-specific best practices

## Acceptance Criteria

✅ Rust projects can be generated with Actix/Rocket/Axum  
✅ Java/Kotlin projects can be generated with Spring Boot/Micronaut  
✅ C# projects can be generated with .NET/ASP.NET Core  
✅ Language detection works from requirements  
✅ Framework-specific code generated correctly  
✅ Tests generated for each language  
✅ Linting and formatting work for each language  
✅ Package management works for each language

## References

- **Epic Brief**: spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7 (Multi-Language Support)
- **Requirements**: spec:239555f7-7d67-4360-bd72-e944a23373b1/bcc51910-dbc4-4ffa-9293-bbccb3d3399b (Language & Technology Selection)

## Dependencies

- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Fix Docker & CLI Setup]
- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Implement Core Agent System] (Architecture agent for language selection)
- ticket:239555f7-7d67-4360-bd72-e944a23373b1/[Implement Package Manager MCP]

## Estimated Effort

3-4 days (per language, can be parallelized)