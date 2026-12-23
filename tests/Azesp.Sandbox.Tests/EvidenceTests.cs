using System.Threading.Tasks;
using Xunit;

public class EvidenceTests
{
    [Theory]
    [InlineData("a&b", 3)]
    [InlineData("<case>", 6)]
    [Trait("Description", "Special characters retain their original length.")]
    [Trait("Category", "Regression")]
    [Trait("Scenario", "Positive")]
    public void Text_WithMarkup_PreservesLength(string value, int length) =>
        Assert.Equal(length, value.Length);

    [Fact(DisplayName = "Duplicate display")]
    [Trait("Description", "An asynchronous operation returns the original value after a delay.")]
    [Trait("Category", "Contract")]
    [Trait("Scenario", "Positive")]
    public async Task DelayedValue_AfterAwait_IsAvailable()
    {
        await Task.Delay(75, TestContext.Current.CancellationToken);
        Assert.Equal(7, await Task.FromResult(7));
    }

    [Fact(Skip = "Controlled skip for report validation")]
    [Trait("Description", "A deliberate skip remains visible in native evidence.")]
    [Trait("Category", "Regression")]
    [Trait("Scenario", "Negative")]
    public void DeliberateSkip_IsVisible() { }
}

public class OtherEvidenceTests
{
    [Fact(DisplayName = "Duplicate display")]
    [Trait("Description", "Empty text contains no characters.")]
    [Trait("Category", "Unit")]
    [Trait("Scenario", "Positive")]
    public void EmptyText_HasNoCharacters() => Assert.Empty(string.Empty);
}
