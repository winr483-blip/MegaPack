#nullable enable

using System;
using System.Reflection;
using Terraria;
using Terraria.ModLoader;

namespace RagnarokFargoBridge;

/// <summary>
/// Phase 1 / node N3.
///
/// Substitutes the last vanilla ingredient of Fargo's "Sniper's Soul":
///     - Recon Scope (Terraria item id 4005)
///     + Reaper Tooth Necklace (Calamity) x1
///
/// Why this is a substitution and not an addition: the node is only meaningful while the
/// Infernal Eclipse "merge crafting trees" compatibility change is active, because that is the
/// branch which turns Reaper Tooth Necklace into the terminal of a Calamity/Thorium/SOTS rope
/// (Cosmic Anvil station, see InfernalEclipseAPI SharkToothRecipeChanges). Outside of that branch
/// the necklace is an unrelated Calamity accessory and adding it would be a pure cost increase,
/// so the edit is skipped entirely.
/// </summary>
public sealed class SnipersSoulReaperToothSystem : ModSystem
{
    private const int ReconScopeItemId = 4005;

    private const string FargoModName = "FargowiltasSouls";
    private const string CalamityModName = "CalamityMod";

    // Internal mod names. "SOTS" is the real internal name (not "Secrets of the Shadows"):
    // InfernalEclipseAPI calls ModLoader.TryGetMod("SOTS", ...) in
    // InfernalEclipseAPI.Common.GlobalItems.CraftingTrees.SharkToothTree.SharkToothRecipeChanges.
    private const string ThoriumModName = "ThoriumMod";
    private const string SotsModName = "SOTS";
    private const string InfernalModName = "InfernalEclipseAPI";

    private const string InfernalConfigTypeName = "InfernalEclipseAPI.Core.Configs.InfernalConfig";

    private static FieldInfo? infernalConfigInstanceField;
    private static PropertyInfo? mergeCraftingTreesProperty;

    /// <summary>
    /// Own kill-switch of this bridge, independent of the Infernal Eclipse config.
    /// Set to false (or delete this file) to roll the node back without touching other mods.
    /// </summary>
    public static bool Enabled = true;

    public override void PostAddRecipes()
    {
        if (!Enabled)
            return;

        // The node is defined for the full four-mod stack only: Fargo supplies the soul,
        // Calamity supplies the necklace, and Thorium + SOTS are what make that necklace a
        // shared terminal in the Infernal Eclipse crafting trees.
        if (!ModLoader.HasMod(FargoModName) ||
            !ModLoader.HasMod(CalamityModName) ||
            !ModLoader.HasMod(ThoriumModName) ||
            !ModLoader.HasMod(SotsModName))
        {
            return;
        }

        // Config gate of the mod that owns the crafting tree merge.
        if (!IsMergeCraftingTreesEnabled())
            return;

        if (!ModLoader.TryGetMod(FargoModName, out Mod fargo) ||
            !ModLoader.TryGetMod(CalamityModName, out Mod calamity))
        {
            return;
        }

        ModItem? snipersSoul = fargo.Find<ModItem>("SnipersSoul");
        ModItem? reaperToothNecklace = calamity.Find<ModItem>("ReaperToothNecklace");
        if (snipersSoul is null || reaperToothNecklace is null)
            return;

        foreach (Recipe? recipe in Main.recipe)
        {
            if (recipe is null)
                continue;

            if (!recipe.HasResult(snipersSoul))
                continue;

            if (!recipe.HasIngredient(ReconScopeItemId))
                continue;

            if (recipe.HasIngredient(reaperToothNecklace))
                continue;

            recipe.RemoveIngredient(ReconScopeItemId);
            recipe.AddIngredient(reaperToothNecklace, 1);
        }
    }

    private static bool IsMergeCraftingTreesEnabled()
    {
        if (!ModLoader.TryGetMod(InfernalModName, out Mod infernalEclipse))
            return false;

        Type? configType = infernalEclipse.Code.GetType(InfernalConfigTypeName);
        if (configType is null)
            return false;

        infernalConfigInstanceField ??= configType.GetField(
            "Instance",
            BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);

        object? config = infernalConfigInstanceField?.GetValue(null);
        if (config is null)
            return false;

        mergeCraftingTreesProperty ??= configType.GetProperty(
            "MergeCraftingTrees",
            BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);

        return mergeCraftingTreesProperty?.GetValue(config) is true;
    }

    public override void Unload()
    {
        infernalConfigInstanceField = null;
        mergeCraftingTreesProperty = null;
    }
}
