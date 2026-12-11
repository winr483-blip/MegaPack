#nullable enable

using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System;
using FargowiltasSouls.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace RagnarokFargoBridge;

public sealed class RagnarokFargoBridgeSystem : ModSystem
{
    private static FieldInfo? ragnarokModeField;
    private static FieldInfo? calamityVanillaAiEnabledField;
    private static PropertyInfo? calamityVanillaAiEnabledProperty;
    private static IDictionary? calamityEternityBehaviors;
    private static List<DictionaryEntry>? savedCalamityEternityBehaviors;
    private static Array? infernumBehaviorSet;
    private static List<(int Index, object Value)>? savedInfernumBehaviors;
    private static bool infernumSuppressionApplied;

    private bool wasRagnarokEnabled;
    private bool previousShouldBeEternityMode;

    public override void PreUpdateWorld()
    {
        bool ragnarokEnabled = IsRagnarokEnabled();

        if (ragnarokEnabled)
        {
            if (!wasRagnarokEnabled)
                previousShouldBeEternityMode = WorldSavingSystem.ShouldBeEternityMode;

            SuppressCalamityEternityBehaviors();
            SuppressInfernumBehaviorsHandledByFargo();
            DisableCalamityVanillaAi();

            if (Main.netMode != NetmodeID.MultiplayerClient)
            {
                WorldSavingSystem.ShouldBeEternityMode = true;
                WorldSavingSystem.EternityMode = true;
                WorldSavingSystem.CanPlayMaso = true;
                WorldSavingSystem.MasochistModeReal = true;
            }
        }
        else if (wasRagnarokEnabled)
        {
            RestoreCalamityEternityBehaviors();

            if (Main.netMode != NetmodeID.MultiplayerClient)
                WorldSavingSystem.ShouldBeEternityMode = previousShouldBeEternityMode;
        }

        wasRagnarokEnabled = ragnarokEnabled;
    }

    public override void OnWorldUnload()
    {
        RestoreCalamityEternityBehaviors();
        RestoreInfernumBehaviors();
        calamityVanillaAiEnabledField = null;
        calamityVanillaAiEnabledProperty = null;
        wasRagnarokEnabled = false;
        previousShouldBeEternityMode = false;
    }

    public override void Unload()
    {
        RestoreCalamityEternityBehaviors();
        ragnarokModeField = null;
        calamityEternityBehaviors = null;
        savedCalamityEternityBehaviors = null;
        infernumBehaviorSet = null;
        savedInfernumBehaviors = null;
        infernumSuppressionApplied = false;
    }

    private static bool IsRagnarokEnabled()
    {
        if (!ModLoader.TryGetMod("InfernalEclipseAPI", out Mod infernalEclipse))
            return false;

        ragnarokModeField ??= infernalEclipse.Code
            .GetType("InfernalEclipseAPI.Core.World.InfernalWorld")?
            .GetField("RagnarokModeEnabled", BindingFlags.Public | BindingFlags.Static);

        return ragnarokModeField?.GetValue(null) is true;
    }

    private static void SuppressCalamityEternityBehaviors()
    {
        if (savedCalamityEternityBehaviors is not null ||
            !ModLoader.TryGetMod("FargowiltasCrossmod", out Mod crossmod))
        {
            return;
        }

        FieldInfo? behaviorField = crossmod.Code
            .GetType("FargowiltasCrossmod.Core.Calamity.Globals.CalDLCEmodeBehaviorManager")?
            .GetField("CalDLCBehaviorRelationship", BindingFlags.NonPublic | BindingFlags.Static);

        calamityEternityBehaviors = behaviorField?.GetValue(null) as IDictionary;
        if (calamityEternityBehaviors is null)
            return;

        savedCalamityEternityBehaviors = new List<DictionaryEntry>(calamityEternityBehaviors.Count);
        foreach (DictionaryEntry entry in calamityEternityBehaviors)
            savedCalamityEternityBehaviors.Add(entry);

        calamityEternityBehaviors.Clear();
    }

    private static void RestoreCalamityEternityBehaviors()
    {
        if (calamityEternityBehaviors is null || savedCalamityEternityBehaviors is null)
            return;

        foreach (DictionaryEntry entry in savedCalamityEternityBehaviors)
            calamityEternityBehaviors[entry.Key] = entry.Value;

        savedCalamityEternityBehaviors = null;
        calamityEternityBehaviors = null;
    }

    private static void DisableCalamityVanillaAi()
    {
        if (!ModLoader.TryGetMod("CalamityMod", out Mod calamity))
            return;

        Type? type = null;
        foreach (Type candidate in calamity.Code.GetTypes())
        {
            if (candidate.Name == "CalamityVanillaAIOverrideNPC")
            {
                type = candidate;
                break;
            }
        }
        if (type is null)
            return;

        calamityVanillaAiEnabledField ??= type.GetField("Enabled", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);
        calamityVanillaAiEnabledProperty ??= type.GetProperty("Enabled", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);
        calamityVanillaAiEnabledField?.SetValue(null, false);
        calamityVanillaAiEnabledProperty?.SetValue(null, false);
    }

    private static void SuppressInfernumBehaviorsHandledByFargo()
    {
        if (infernumSuppressionApplied ||
            !ModLoader.TryGetMod("InfernumMode", out Mod infernum) ||
            !ModLoader.TryGetMod("FargowiltasSouls", out Mod fargo))
            return;

        Type? overrideType = infernum.Code.GetType("InfernumMode.Core.OverridingSystem.NPCBehaviorOverride");
        FieldInfo? setField = overrideType?.GetField("BehaviorOverrideSet", BindingFlags.NonPublic | BindingFlags.Static);
        infernumBehaviorSet = setField?.GetValue(null) as Array;
        Type? fargoBase = fargo.Code.GetType("FargowiltasSouls.Core.Globals.EModeNPCBehaviour");
        if (infernumBehaviorSet is null || fargoBase is null)
            return;

        HashSet<int> fargoTypes = new();
        foreach (Type type in fargo.Code.GetTypes())
        {
            if (type.IsAbstract || !fargoBase.IsAssignableFrom(type))
                continue;

            object? behavior = Activator.CreateInstance(type);
            MethodInfo? matcherFactory = type.GetMethod("CreateMatcher", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            object? matcher = matcherFactory?.Invoke(behavior, null);
            MethodInfo? satisfies = matcher?.GetType().GetMethod("Satisfies", new[] { typeof(int) });
            if (satisfies is null)
                continue;

            for (int i = 0; i < infernumBehaviorSet.Length; i++)
            {
                if (satisfies.Invoke(matcher, new object[] { i }) is true)
                    fargoTypes.Add(i);
            }
        }

        savedInfernumBehaviors = new List<(int, object)>();
        foreach (int index in fargoTypes)
        {
            object? value = infernumBehaviorSet.GetValue(index);
            if (value is not null)
            {
                savedInfernumBehaviors.Add((index, value));
                infernumBehaviorSet.SetValue(null, index);
            }
        }

        infernumSuppressionApplied = true;
    }

    private static void RestoreInfernumBehaviors()
    {
        if (infernumBehaviorSet is null || savedInfernumBehaviors is null)
            return;

        foreach ((int index, object value) in savedInfernumBehaviors)
            infernumBehaviorSet.SetValue(value, index);

        savedInfernumBehaviors = null;
        infernumBehaviorSet = null;
    }
}
