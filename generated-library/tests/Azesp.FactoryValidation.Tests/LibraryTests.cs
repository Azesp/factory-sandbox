using Xunit;

namespace Azesp.FactoryValidation.Tests;

public class LibraryTests
{
    [Fact]
    public void LibraryLoads() => Assert.Equal("Azesp.FactoryValidation", LibraryMarker.GetAssemblyName());
}
