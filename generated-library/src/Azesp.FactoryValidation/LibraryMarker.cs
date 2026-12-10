namespace Azesp.FactoryValidation;

/// <summary>Identifies the library assembly.</summary>
public static class LibraryMarker
{
    /// <summary>Returns the library assembly name.</summary>
    public static string GetAssemblyName() => typeof(LibraryMarker).Assembly.GetName().Name ?? string.Empty;
}
