# legacy

Старый код, который сейчас не используется, но может пригодиться.

## RagnarokFargoBridge

Копия от 2026-12-11 из `tModLoader/ModSources/RagnarokFargoBridge` (оригинал не трогали). Мод от 2026-09-15/17, 345 строк, версия 0.1.

- В сборке **не включён** и не собран (нет `.tmod`).
- Логика зуба Soul Reaper для Снайпера переехала в RagnarokFargoDLC (`Core/SoulWeave.cs`, `Core/ProgressionRecipeSystem.cs`).
- `RagnarokFargoBridgeSystem.cs` в «режиме Ragnarok» глушит Eternity-поведения Calamity, часть поведений Infernum и ванильный ИИ Calamity, чтобы боссами управлял Fargo. Пригодится как отправная точка для этапа 5 (боссы: Fargo + Infernum).
