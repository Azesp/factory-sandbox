using System;
using System.Threading.Tasks;
using Microsoft.Data.SqlClient;
using Testcontainers.MsSql;
using Xunit;

public sealed class DatabaseTests
{
    [Fact]
    public async Task SchemaAndRollback()
    {
        await using var db = new MsSqlBuilder()
            .WithImage("mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04")
            .WithPassword("Ephemeral!" + Guid.NewGuid().ToString("N") + "aA1")
            .Build();
        await db.StartAsync();
        await using var connection = new SqlConnection(db.GetConnectionString());
        await connection.OpenAsync();
        await using var schema = new SqlCommand("CREATE TABLE dbo.Sample (Id BIGINT IDENTITY PRIMARY KEY, PublicId UNIQUEIDENTIFIER NOT NULL UNIQUE);", connection);
        await schema.ExecuteNonQueryAsync();
        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync();
        await using var insert = new SqlCommand("INSERT dbo.Sample(PublicId) VALUES (@id);", connection, tx);
        insert.Parameters.Add("@id", System.Data.SqlDbType.UniqueIdentifier).Value = Guid.CreateVersion7();
        Assert.Equal(1, await insert.ExecuteNonQueryAsync());
        await tx.RollbackAsync();
        await using var count = new SqlCommand("SELECT COUNT(*) FROM dbo.Sample;", connection);
        Assert.Equal(0, (int)(await count.ExecuteScalarAsync())!);
    }
}
