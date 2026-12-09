using System;
using System.Threading.Tasks;
using Npgsql;
using Testcontainers.PostgreSql;
using Xunit;
public sealed class DatabaseTests
{
    [Fact]
    public async Task SchemaAndRollback()
    {
        await using var db = new PostgreSqlBuilder().WithImage("postgres:17.6").WithPassword(Guid.NewGuid().ToString("N")).Build();
        await db.StartAsync();
        await using var connection = new NpgsqlConnection(db.GetConnectionString());
        await connection.OpenAsync();
        await using var schema = new NpgsqlCommand("CREATE TABLE sample (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, public_id UUID NOT NULL UNIQUE);", connection);
        await schema.ExecuteNonQueryAsync();
        await using var tx = await connection.BeginTransactionAsync();
        await using var insert = new NpgsqlCommand("INSERT INTO sample(public_id) VALUES (@id);", connection, tx);
        insert.Parameters.AddWithValue("id", Guid.CreateVersion7());
        Assert.Equal(1, await insert.ExecuteNonQueryAsync());
        await tx.RollbackAsync();
        await using var count = new NpgsqlCommand("SELECT COUNT(*) FROM sample;", connection);
        Assert.Equal(0L, (long)(await count.ExecuteScalarAsync())!);
    }
}
