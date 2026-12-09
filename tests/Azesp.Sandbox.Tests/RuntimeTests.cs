using System;
using Xunit;

public class RuntimeTests
{
    [Fact]
    public void RuntimeIsDotNet10() => Assert.Equal(10, Environment.Version.Major);

    [Fact]
    public void PublicIdentifierUsesVersion7() => Assert.Equal(7, Guid.CreateVersion7().Version);
}
