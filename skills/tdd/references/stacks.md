# Stack notes

## .NET (xUnit)
- Run: `dotnet test` (one project: `dotnet test tests/<Module>.Tests`). Filter: `--filter "FullyQualifiedName~Checkout"`.
- API acceptance tests: `WebApplicationFactory<Program>` (needs `public partial class Program;` in the API), with the database swapped for an in-memory provider or Testcontainers Postgres.
- In-memory EF does not enforce unique indexes, concurrency tokens the same way, or transactions. Test those invariants against a real Postgres (Testcontainers) in a separate category.
- Fake HTTP dependencies with a custom `HttpMessageHandler` that serves recorded JSON fixtures, injected through `AddHttpClient<T>().ConfigurePrimaryHttpMessageHandler(...)`.
- A test that is red for the right reason throws `NotImplementedException` or fails an assertion, never a compile error. Add the empty member first so the test compiles.

## Python (pytest)
- Run: `pytest -q`; one test: `pytest -q -k checkout`. Fail fast: `-x`.
- Fakes: small classes that implement the same `Protocol`, not `unittest.mock` on internals. Use `responses` or `respx` for HTTP fixtures.
- Use `tmp_path` for files, and Testcontainers or a docker-compose service for database invariants.

## TypeScript (vitest or jest)
- Run: `npx vitest run`; watch: `npx vitest`.
- Fake HTTP with `msw` at the network layer, and depend on interfaces in the code so fakes can be injected.

## Opt-in live smoke tests (any stack)
Guard them behind an environment variable (for example `LIVE_SMOKE=1` plus the real keys), keep them out of the default run, and list in the checkpoint whether they have ever passed.
