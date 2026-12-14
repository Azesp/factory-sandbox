using System;
using System.Threading.Tasks;
using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;
public sealed class DatabaseTests
{
    [Fact]
    public void ConnectionOptionsRoundTrip()
    {
        var options = new NpgsqlConnectionStringBuilder { Database = "sandbox" };
        Assert.Equal("sandbox", new NpgsqlConnectionStringBuilder(options.ConnectionString).Database);
    }

    [Fact]
    public async Task SchemaAndRollback()
    {
        // Governance #90 decision 7653991676. Fail visibly before any Docker or database access.
        Assert.True(Environment.GetEnvironmentVariable("AZESP_POSTGRESQL_INTEGRATION") == "approved",
            "Provider suitability required for PostgreSql integration");
        await using var db = new PostgreSqlBuilder().WithImage("postgres:17.6").WithPassword(Guid.NewGuid().ToString("N")).Build();
        await db.StartAsync(TestContext.Current.CancellationToken);
        await using var connection = new NpgsqlConnection(db.GetConnectionString());
        await connection.OpenAsync(TestContext.Current.CancellationToken);
        await using var schema = new NpgsqlCommand("CREATE TABLE sample (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, public_id UUID NOT NULL UNIQUE);", connection);
        await schema.ExecuteNonQueryAsync(TestContext.Current.CancellationToken);
        await using var tx = await connection.BeginTransactionAsync(TestContext.Current.CancellationToken);
        await using var insert = new NpgsqlCommand("INSERT INTO sample(public_id) VALUES (@id);", connection, tx);
        insert.Parameters.AddWithValue("id", Guid.CreateVersion7());
        Assert.Equal(1, await insert.ExecuteNonQueryAsync(TestContext.Current.CancellationToken));
        await tx.RollbackAsync(TestContext.Current.CancellationToken);
        await using var count = new NpgsqlCommand("SELECT COUNT(*) FROM sample;", connection);
        Assert.Equal(0L, (long)(await count.ExecuteScalarAsync(TestContext.Current.CancellationToken))!);
    }
}
