// Smallest useful service. ASP.NET Core ends open requests by itself after SIGTERM. Address: ASPNETCORE_URLS=http://127.0.0.1:8080
var app = WebApplication.CreateBuilder(args).Build();
app.MapGet("/slow", async () => { await Task.Delay(1500); return new { runtime = "dotnet", status = "ok" }; });
app.MapFallback(() => new { runtime = "dotnet", status = "ok" });
app.Run();
