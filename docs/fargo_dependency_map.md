# Карта зависимостей RagnarokFargoDLC от Fargo

Задача 2.1 ROADMAP (этап 2, переход на Fargo's Souls 2.0 «Returnal»). Снято 2026-12-11 с `C:\Projects\RagnarokFargoDLC`, ветка `master`, коммит `39bae0c`, исходники `src/RagnarokFargoDLC` (207 `.cs`). Код не менялся.
Метод: три прохода Antigravity (`--readonly`: компиляция, строки-имена, рефлексия/хуки), счёт шаблонов через ripgrep, ключевые места (HookManager, FargoBossIntros, EternityTierEffects, UltraBossRushSystem, Phase32EnchantmentUtil, InfernalRagnarokWorld, csproj) проверены вручную. Пути ниже относительно `src/RagnarokFargoDLC`. Числа «сайтов» приблизительные (±5%), числа «символов» и «имён» точные по скану.

## 1. Итоговый счёт

| Тип связи | Сколько | Как ломается при переименовании |
|---|---|---|
| Компиляция: `using` Fargo | 197 строк в 121 файле, 11 разных пространств имён | **сборка падает** (громко) |
| Компиляция: наследование | 4 базовых типа Fargo: `AccessoryEffect` (43 наших класса), `BaseEnchant` (43), `BaseForce` (6), `EnchantHeader` (6) = 98 классов | сборка падает |
| Компиляция: прочие символы Fargo (override, статика, свойства, поля, `typeof`) | ~60 разных символов, ~350 мест | сборка падает |
| Строка-имя: предметы, плитки, NPC Fargo | 13 предметов/плиток + 17 NPC + 4 имени в скане «материалов» = 34 имени, ~100 мест (+24 литерала вида `"Мод/Имя"`) | **молча отваливается** (всё через `TryFind` с проверкой) |
| Строка-имя: имя мода (`"FargowiltasSouls"`, `"Fargowiltas"`, `"FargowiltasCrossmod"`) | 3 имени, 25 мест (+4 в `build.txt`/csproj) | молча отваливается; в `build.txt` мод не загрузится |
| `Mod.Call` | 1 (`SetCoffinArenaCenter`) | исключение в игре, если ключ убрали |
| Рефлексия по именам членов Fargo | 15 имён: `LockVector1`, `DLCBehaviour`, `summonTracker`, `SortedSummons`, `EventSummons`, `itemId`, `progression`, `modSource`, `price`, `downed`, `NPCType` и др. | молча отваливается (проверки на null) |
| Хуки MonoMod (`new Hook`) на методы Fargo/Crossmod | 3 (`PostUpdateWorld`, `get_CanActuallyPlayMaso`, `get_ShouldBeActive`) + 10 на InfernalEclipseAPI/Calamity, которые трогают флаги Fargo (`Core/HookManager.cs:46-100`) | молча отваливается, но видно в `HookHealthTracker` |
| `On_`/`IL_`/`ILCursor` на Fargo | 0 | нет |
| `FastBridgeReflection` | 45 вызовов в 6 файлах, **0 по типам Fargo** (только Thorium, SOTS, Consolaria, Clamity) | к Fargo не привязан |
| Сборка | `build.txt`: `modReferences` (3 мода Fargo) + `sortAfter` (4), `RagnarokFargoDLC.csproj`: 3 `<Reference>` на DLL из `refs/lib` | мод не загрузится / не соберётся |

Вывод в одну строку: **«громких» точек (ломают сборку) ~60 символов, 98 классов; «тихих» (молча отвалятся) ~50 мест, из них 3 хука и ~34 имени предметов и боссов.** Компилятор их не поймает.

## 2. Топ-10 самых рискованных

Порядок: сначала то, что отваливается молча и ломает важное, потом громкое, но массовое.

| # | Что | Где | Тип | Почему опасно |
|---|---|---|---|---|
| 1 | Хук `WorldUpdatingSystem.get_CanActuallyPlayMaso` (авто-Maso) | `Core/HookManager.cs:76` | хук, молча | тип проверяет компилятор, имя геттера нет. Переименуют или превратят в поле: хук не встанет, правило «Masochist только когда разрешено» пропадёт без ошибки |
| 2 | Хуки Crossmod `CalDLCWorldUpdatingSystem.PostUpdateWorld`, `CalDLCEmodeBehaviorManager.ShouldBeActive` + поле `DLCBehaviour` | `Core/HookManager.cs:42,71,87` | хук/рефлексия, молча | в 2.0 FargowiltasCrossmod, скорее всего, перепишут целиком; при смене имени члена Эмод-поведение Calamity в нашем режиме работает не так, как задумано |
| 3 | Зеркало внутренностей Fargo в `Phase32EnchantmentUtil` | `Core/EnchantmentSystem/Phase32EnchantmentUtil.cs:107-124` | компиляция, но **смысл** может смениться | читаем `AccessoryEffectLoader.AccessoryEffects[i]`, `ActiveEffects`, `DeactivatedEffects`, `EffectItems`, `Toggler`, `Toggler_MinionsDisabled`: если Fargo 2.0 сохранит имена, но поменяет семантику (индексы, правила отключения), соберётся и будет молча считать неверно (проки зачарований) |
| 4 | Имена 17 боссов Fargo: 16 в одном списке `FargoBossRegistry.BossNames` + `CursedSpirit` | `Core/FargoBossRegistry.cs:19-24` (вход), `Content/FargoBossIntros.cs:48-63`, `Content/FargoBossStatScaling.cs:63`, `Content/FargoBossRushAdditions.cs:39,40,73` | строка, молча | при переименовании пропадут интро, масштаб статов, маршрутизация ИИ «родные боссы Fargo → Эмод» (`IsNativeFargoBoss`, `Core/AIRouting.cs`) и боссы Boss Rush. Хорошо: имена в одном месте, промахи пишутся в `HookHealthTracker` (`lookup:FargoBoss.*`, не критично) |
| 5 | `CosmosChampion`, `AbomBoss`, `MutantBoss` в таблице Crucible | `Core/UltraBossRushSystem.cs:296,301,306,1190` | строка, молча | без любого из трёх Crucible-прогон прерывается или теряет этап без сообщения пользователю |
| 6 | Компоненты `EternityTierEffects`: `UniverseSoul`, `DimensionSoul`, `TerrariaSoul`, `MasochistSoul` | `Content/Items/EternityTierEffects.cs:12-15,46` | строка, молча | в 2.0 цепочка душ может быть пересобрана; тир-эффекты Вечности исчезнут без ошибки (`EternitySoul` встречается 16 раз) |
| 7 | Души и материалы в рецептах: `SupersonicSoul`, `SnipersSoul`, `BerserkerSoul`, `ColossusSoul`, `FlightMasterySoul`, `EternalEnergy`, `CrucibleCosmosSheet` | `Core/ProgressionRecipeSystem.cs:41,42,59,174,237,239,289` | строка, молча | рецепты Сил и Душ потеряют ингредиент или шаг: игрок упрётся в рецепт, которого нет |
| 8 | `Mod.Call("SetCoffinArenaCenter")` + поле `LockVector1` у `CursedCoffin` | `Content/FargoBossRushAdditions.cs:84,100` | Call (упадёт) + рефлексия (молча) | Call без проверки: убрали ключ, и Boss Rush с Проклятым Гробом бросает исключение; `LockVector1` молча не выставится, и арена сломается |
| 9 | Базовые классы `BaseEnchant`, `BaseForce`, `EnchantHeader`, `AccessoryEffect` (98 классов) | `Content/Items/Accessories/Enchantments/CustomEnchantBase.cs:7`, `Content/Items/Accessories/Forces/CustomForceBase.cs:7`, `Content/Toggles/*Header.cs` | компиляция, громко | основной объём переделки при переходе: ~100 файлов; зато компилятор покажет всё |
| 10 | `build.txt`: `modReferences` и `sortAfter` с `FargowiltasCrossmod` | `build.txt:4,6` | сборка/загрузка | если в 2.0 Crossmod сольют или переименуют, мод не загрузится вообще (громко, но блокирует всё) |

За чертой топа, но ловит глаз: `WorldSavingSystem.EternityMode/MasochistModeReal/CanPlayMaso/EternityVanillaBehaviour` и `CalDLCWorldSavingSystem.EternityRev` в `InfernalRagnarokWorld.cs:135-157` (громко, 4-11 мест каждое; но если режимы Эмода в 2.0 объединят, придётся менять логику режима, а не имена) и `EternityCalPacket` через `PacketManager.SendPacket` (`InfernalRagnarokWorld.cs:189`, громко).

## 3. Что молча отвалится (без ошибки компиляции)

1. Все 34 строки-имени предметов, плиток и NPC Fargo: `TryFind` вернёт `false`, код пропустит ветку (интро, рецепты, тир-эффекты, этапы Crucible).
2. Три хука на Fargo/Crossmod: `AddHook` проверяет цель и пишет в `HookHealthTracker` (`Core/HookManager.cs:112-133`), игроку и компилятору ничего не видно, только в логе и в команде `/irdebug` (`Core/IRDebugCommand.cs`).
3. Рефлексия по именам полей: `LockVector1`, `DLCBehaviour`, `summonTracker` и поля `MutantSummonInfo` (последние только в дамп-инструменте, на игру не влияют).
4. Три имени модов в строках (`Content/FargoBossRushAdditions.cs:78`, `Core/AIRouting.cs:42`, `Content/Items/EternityTierEffects.cs:16`): если внутреннее имя мода сменится, все проверки «установлен ли Fargo» станут ложными, и наш мод тихо перейдёт в режим без Fargo.
5. Смысловое изменение без смены имён (пункт 3 топа): компилятор молчит.

## 4. Подробная таблица (что используем / тип / файл:строка / хрупкость / что делать)

Хрупкость: **К** сломает сборку, **Т** молча отвалится, **И** упадёт в игре.

### 4.1 Компиляция (К)

| Что используем | Файл:строка | Хрупкость | Что делать при переходе |
|---|---|---|---|
| `using FargowiltasSouls.Core.AccessoryEffectSystem` (99 файлов), `.Core.Toggler` (44), `FargowiltasSouls` (26), `.Content.Items.Accessories.Forces` (7), `.Core.Toggler.Content` (6), `.Content.UI.Elements` (6), `.Core.Systems` (3), `.Content.Items.Accessories.Enchantments` (1) | `Content/Draw/TwilightDrawLayer.cs:3-4`, `Content/Items/Accessories/Enchantments/AcornEffect.cs:1-2` и ещё ~120 файлов | К | собрать против DLL 2.0 и получить список ошибок; одна замена пространства имён закрывает большинство |
| `using FargowiltasCrossmod.Core.Calamity`, `.Globals`, `.Systems` | `InfernalRagnarokWorld.cs:5-6`, `Core/HookManager.cs:5-6`, `Core/IRDebugCommand.cs:2` | К | проверить, живёт ли Crossmod в 2.0 в том же виде; 3 файла |
| Наследование `BaseEnchant` (43 зачарования) | `Content/Items/Accessories/Enchantments/CustomEnchantBase.cs:7` | К | один базовый класс `CustomEnchantBase`: адаптировать его, потомки подтянутся |
| Наследование `BaseForce` (6 Сил) | `Content/Items/Accessories/Forces/CustomForceBase.cs:7` | К | то же, `CustomForceBase`; вызовы `SetDefaults/SetStaticDefaults/SetActive` и поле `BaseForce.Enchants` в `DawnForce.cs:16-31` |
| Наследование `AccessoryEffect` (43 эффекта) + override `ToggleHeader`, `ToggleItemType`, `MinionEffect`, `ExtraAttackEffect`, `PostUpdateEquips`, `OnHitNPCEither`, `ModifyHurt`, `OnHurt` | `Content/Items/Accessories/Enchantments/AcornEffect.cs:9-17` и 42 соседних `*Effect.cs` | К | самое массовое место; проверить сигнатуры override в 2.0, править шаблоном |
| `EnchantHeader` + `ToggleCollection.Priority` (6 заголовков), `Header.GetHeader<T>` (43 вызова) | `Content/Toggles/ConsolariaHeader.cs:8-39`, `AcornEffect.cs:11` | К | проверить систему Toggler в 2.0 |
| `Player.AddEffect<T>(Item)` (43), `Player.ForceEffect<T>()` (89 вызовов), `Player.HasEffect<T>()` | `Content/Items/Accessories/Enchantments/AcornEnchant.cs:24`, `AstroEffect.cs:29`, `Core/EnchantmentSystem/Phase32EnchantmentUtil.cs:56` | К | расширения Fargo; проверить имена и возвращаемые типы |
| `FargoSoulsUtil.HighestDamageTypeScaling` (6 файлов), `CooldownBarManager.Activate` (12 мест) | `Core/EnchantmentSystem/DawnGlobalProjectile.cs:53`, `Core/EnchantmentSystem/DawnPlayer.cs:183` | К | проверить наличие; при потере сделать свои копии |
| `AccessoryEffectLoader.AccessoryEffects`, `AccessoryEffectPlayer.{ActiveEffects,DeactivatedEffects,EffectItems}`, `AccessoryEffect.{Index,FullName,HasToggle,EffectItem}`, `FargoSoulsPlayer.{Toggler,GalacticMinionsDeactivated,Toggler_MinionsDisabled,Toggler_ExtraAttacksDisabled}`, `GetToggleValue` | `Core/EnchantmentSystem/Phase32EnchantmentUtil.cs:56-124`, `Content/Projectiles/Phase32ProcProjectile.cs:44-64`, `Core/EnchantmentSystem/EnchantmentPlayer.cs:17` | К (+ смысл, топ-10 №3) | после сборки сверить поведение проков вручную, не только компиляцию |
| `WorldSavingSystem.{ShouldBeEternityMode,EternityMode,EternityVanillaBehaviour,CanPlayMaso,MasochistModeReal}` | `InfernalRagnarokWorld.cs:135-157` | К | если режимы 2.0 изменились, логику режима переписать, а не только имена |
| `CalDLCWorldSavingSystem.{EternityRev,E_EternityRev}`, `CalDLCWorldUpdatingSystem.InfernumStateLastFrame`, `CalDLCEmodeBehavior`, `EternityCalPacket`, `FargowiltasCrossmod.Core.Calamity.Systems.PacketManager.SendPacket<T>` | `InfernalRagnarokWorld.cs:138,189`, `Core/IRDebugCommand.cs:42`, `Core/HookManager.cs:179,202` | К | Crossmod 2.0 сверить в первую очередь |
| `Fargowiltas.*` напрямую | 0 мест (`summonTracker` только рефлексией) | нет | ничего |
| DLL в сборке: `Fargowiltas`, `FargowiltasSouls`, `FargowiltasCrossmod` | `RagnarokFargoDLC.csproj:27-40`, `refs/lib/*.dll` | К | заменить DLL из установленных модов 2.0 (правило `CLAUDE.md` репозитория: вынимать заново после каждого обновления) |
| `modReferences`/`sortAfter` | `build.txt:4,6` | К/И | проверить внутренние имена модов 2.0 |

### 4.2 Строки-имена (Т)

| Что используем | Файл:строка | Хрупкость | Что делать |
|---|---|---|---|
| Имя мода `"FargowiltasSouls"` (12 мест), `"Fargowiltas"` (6), `"FargowiltasCrossmod"` (7) | `Content/FargoBossRushAdditions.cs:78`, `Core/AIRouting.cs:42`, `Content/Items/EternityTierEffects.cs:16`, `Core/FargoBossRegistry.cs:29` | Т | вынести в одну константу; проверить, не сменились ли внутренние имена в 2.0 |
| 16 боссов в `BossNames`: `TrojanSquirrel`, `CursedCoffin`, `BanishedBaron`, `DeviBoss`, `LifeChallenger`, `AbomBoss`, `MutantBoss`, `TimberChampion`, `TerraChampion`, `EarthChampion`, `NatureChampion`, `LifeChampion`, `ShadowChampion`, `SpiritChampion`, `WillChampion`, `CosmosChampion` + `CursedSpirit` | `Core/FargoBossRegistry.cs:19-24`, `Content/FargoBossIntros.cs:48-63`, `Content/FargoBossRushAdditions.cs:73` | Т | сверить имена `ModNPC` в 2.0 (по DLL или `/irdump`); править в одном списке; в 2.0 часть «Чемпионов» может быть другой |
| Строки `"FargowiltasSouls/CosmosChampion"`, `/AbomBoss`, `/MutantBoss` | `Core/UltraBossRushSystem.cs:296,301,306,1190` | Т | второй источник тех же имён, держать в синхроне с реестром (лучше свести к `FargoBossRegistry.Type`) |
| Души/предметы: `UniverseSoul`, `DimensionSoul`, `TerrariaSoul` (10 литералов + 11 в таблице), `MasochistSoul`, `EternitySoul` (16), `BrandoftheBrimstoneWitch` (Crossmod) | `Content/Items/EternityTierEffects.cs:12-16,46` | Т | сверить дерево душ 2.0; это цепочка «Сил и Душ» из `CLAUDE.md` репозитория |
| Рецепты: `SupersonicSoul`, `SnipersSoul`, `BerserkerSoul`, `ColossusSoul`, `FlightMasterySoul`, `EternalEnergy`, плитка `Fargowiltas/CrucibleCosmosSheet` | `Core/ProgressionRecipeSystem.cs:41,42,59,174,237,239,289` | Т | сверить рецепты 2.0 вручную |
| Скан материалов дампа: `AbomEnergy`, `AbominableEnergy`, `DeviatingEnergy`, `DeviEnergy`, подстроки `Soul/Enchant/Force/Essence/Enchantment` | `Core/Dump/DumpDrops.cs:21-22`, `Core/Dump/DumpIndex.cs:285` | Т (только дамп-инструмент) | низкий приоритет |
| `Mod.Call("SetCoffinArenaCenter", Point)` | `Content/FargoBossRushAdditions.cs:84` | И | в 2.0 проверить, есть ли такой ключ в `Call`; обернуть в try/проверку |

### 4.3 Рефлексия и хуки (Т)

| Что используем | Файл:строка | Хрупкость | Что делать |
|---|---|---|---|
| Хук `Souls.WorldUpdatingSystem.get_CanActuallyPlayMaso` | `Core/HookManager.cs:76` | Т (видно в `HookHealthTracker`, критичный) | сверить, существует ли свойство; иначе перенести логику на новый механизм Maso |
| Хуки `DLC.CalDLCWorldUpdatingSystem.PostUpdateWorld`, `DLC.CalDLCEmodeBehaviorManager.ShouldBeActive`, поле `DLCBehaviour` | `Core/HookManager.cs:42,71,87,128` | Т | то же; Crossmod 2.0 сверить первым |
| Хуки, которые трогают флаги Fargo через InfernalEclipseAPI/Calamity (`FargoWorldFlagAdjustments.UnsetEmode`, `InfernalWorld.PreUpdateWorld`, `CalamityGlobalNPC.PreAI/AI/BossHeadSlot`, `EmpressChanges`, `WallofFleshEyeChanges`, `VanillaBossStatScaling`) | `Core/HookManager.cs:46,60,66,92,97,100` | Т (зависят от обновления InfernalEclipseAPI, не только Fargo) | проверять вместе с обновлением IEoR |
| Поле `LockVector1` у `CursedCoffin` | `Content/FargoBossRushAdditions.cs:100` | Т | сверить в 2.0 |
| `Fargowiltas.summonTracker`, `MutantSummonTracker.{SortedSummons,EventSummons}`, `MutantSummonInfo.{itemId,progression,modSource,price,downed}`, свойство `NPCType` у `BaseSummon` | `Core/Dump/DumpProgression.cs:416-522` | Т (только дамп) | низкий приоритет, но дамп 2.0 станет неполным |
| `FastBridgeReflection` и его 5 клиентов | `Core/EnchantmentSystem/FastBridgeReflection.cs:11`, `OcramConsolaria.cs`, `RequiemThorium.cs`, `RuinCrossmod.cs`, `SeedlingSots.cs`, `TwilightPlayer.cs` | к Fargo не привязаны | ничего, это Thorium/SOTS/Consolaria/Clamity |

## 5. Порядок работы при переходе (предложение)

1. Подменить `refs/lib/*.dll` на 2.0, собрать: ~60 символов покажут ошибки компиляции, чинить сначала базы (`CustomEnchantBase`, `CustomForceBase`, `*Header`), потом потомков шаблонными заменами.
2. До запуска игры сверить вручную все «тихие» имена из разделов 4.2 и 4.3 по DLL 2.0 (или `/irdump`): 17 боссов, ~13 предметов и плиток, 3 хука Fargo/Crossmod, `LockVector1`, `SetCoffinArenaCenter`.
3. Свести дубли: имена боссов из `UltraBossRushSystem` и имя мода в одну точку (`FargoBossRegistry`), чтобы следующий переход шёл одной правкой.
4. В игре смотреть `HookHealthTracker` (команда `/irdebug`) сразу после загрузки: он покажет, какие хуки и поиски имён не нашлись.
5. Отдельно проверить поведение проков зачарований (`Phase32EnchantmentUtil`), потому что оно может сломаться без ошибки компиляции.
