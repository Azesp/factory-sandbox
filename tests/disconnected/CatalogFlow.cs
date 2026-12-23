using System.Data;
using System.Net;
using System.Text.Json;
using Azesp.DbOps;
using Azesp.DbOps.Abstractions;
using Azesp.DbOps.Tests;
using Azesp.TestOps;
using Xunit;

public sealed class CatalogFlow
{
    private static readonly Guid Tenant = Guid.Parse("01900000-0000-7000-8000-000000000010");

    private sealed class CatalogHandler(DataTable products) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            Assert.Equal(HttpMethod.Get, request.Method);
            var address = request.RequestUri!;
            Assert.StartsWith("/products/", address.AbsolutePath);
            string? body = await GoodLooks.Catalog.DetailAsync(products, Tenant, address.Segments.Last(), "id,name", token);
            return body is null ? new(HttpStatusCode.NotFound) : new(HttpStatusCode.OK) { Content = new StringContent(body) };
        }
    }

    [Fact, Trait("Category", "Integration"), Trait("Scenario", "Positive")]
    [Trait("Description", "Deploy the Forge catalog once and verify the generated public projection through TestOps.")]
    public async Task DisconnectedCatalog()
    {
        var token = TestContext.Current.CancellationToken;
        var directory = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"));
        Azesp.Forge.Catalog.Create(directory);
        var script = JsonSerializer.Deserialize<MigrationScript>(
            File.ReadAllText(Path.Combine(directory, "migrations", "0001-products.json")))!;
        var checks = JsonSerializer.Deserialize<ApiAssertion[]>(File.ReadAllText(Path.Combine(directory, "checks.json")))!;
        using var connection = new InMemoryConnection(new());
        connection.Open();
        var runner = new MigrationRunner();
        Assert.Equal(1, runner.Deploy([script], connection).AppliedCount);
        Assert.Equal(1, runner.Deploy([script], connection).SkippedCount);
        Assert.Equal(ScriptStatus.ChecksumMismatch, Assert.Single(
            runner.Deploy([script with { Sql = script.Sql + " " }], connection).Scripts).Status);
        var row = Assert.Single(connection.Db.State.Tables["products"]!.Rows.Cast<DataRow>());
        using var snapshot = new DataTable();
        snapshot.Columns.Add("Tenant", typeof(Guid));
        snapshot.Columns.Add("Published", typeof(bool));
        snapshot.Columns.Add("PublicId", typeof(Guid));
        snapshot.Columns.Add("DisplayName");
        snapshot.Rows.Add(Tenant, true, row["public_id"], row["name"]);
        var id = "01900000-0000-7000-8000-000000000001";
        Assert.Null(await GoodLooks.Catalog.DetailAsync(snapshot, Guid.NewGuid(), id, "id,name", token));
        await Assert.ThrowsAsync<ArgumentException>(() =>
            GoodLooks.Catalog.DetailAsync(snapshot, Tenant, id, "id,cost", token));
        using var api = new ApiRunner(new HttpClient(new CatalogHandler(snapshot)) { BaseAddress = new Uri("http://localhost/") });
        var expected = new Dictionary<string, JsonElement>
        {
            ["id"] = JsonSerializer.SerializeToElement(id),
            ["name"] = JsonSerializer.SerializeToElement("Tea")
        };
        var item = checks[0] with { ExpectedValues = expected };
        var report = await api.RunAsync([item, checks[1]], token);
        Assert.Equal(2, report.PassedCount);
        Assert.True(report.Success);
        expected["name"] = JsonSerializer.SerializeToElement("Wrong");
        Assert.False((await api.RunAsync([item], token)).Success);
        expected["name"] = JsonSerializer.SerializeToElement("Tea");
        expected["id"] = JsonSerializer.SerializeToElement(Guid.Empty);
        Assert.False((await api.RunAsync([item], token)).Success);
    }
}
