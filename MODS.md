# MODS

87 включённых модов на 2026-12-11 (`tModLoader/Mods/enabled.json`).

- **Версии и роли** взяты из снимка `TerrariaModpackContext/MODS_INDEX.md` от 2026-11-28 (задача 0.5: обновить).
- **Fargo:** `Fargo` — сам Fargo; `жёстко` — без Fargo не загрузится; `слабо` — ищет Fargo по имени и работает без него. Пусто — не проверено.
- **Замечания** взяты из `TerrariaModpackContext/Logs/client.log` от 2026-11-27 (номера строк в скобках). Общая загрузка 84 с, JIT 31 с (2570, 1930).
- ⚠ — подозреваемый для этапа 3 (загрузка, FPS или ошибки). Это повод для замера, не приговор.

С 2026-11-28 добавлен RagnarokClasses; убраны MeleeWeaponEffects и MeleeEffectsWithCalamity.

## Ядро: Calamity и надстройки

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityMod | 2.0.2.3 | Основной контент | | ⚠ ~7,0 с загрузки (326); 29 предупреждений о неверном вызове `SetDamageReductionSpecific` от другого мода (2003) |
| InfernumMode | 2.0.1.32 | Переработка ИИ боссов | | ⚠ ~4,4 с загрузки, 1,7 с ожидания ассетов (346, 1203) |
| InfernalEclipseAPI | 0.10.7 | API сборки Infernal Eclipse | | ⚠ ~6,9 с загрузки (369); 12 несработавших хуков (1511); вызывает SOTS с неверным параметром → исключение (2273) |
| InfernalEclipseWeaponsDLC | 1.6.0.2 | Оружие Infernal Eclipse | | |
| RagnarokMod | 1.6.0.5 | Контент и боссы Ragnarok | | 10 предупреждений tML о полях-ссылках (1636) |
| Luminance | 1.0.12 | Библиотека освещения и эффектов | | ⚠ 0,9 с ожидания ассетов (772) |
| Clamity | 1.0.4.2 | Дополнение к Calamity | | |
| CatalystMod | 1.1.1.1 | Контент Catalyst | | |
| CalamityHunt | 1.1.9 | Охота на Goozma | | ⚠ 1,1 с ожидания ассетов (1082) |
| NoxusBoss | 1.0.8 | Wrath of the Gods | | ⚠ ~3,9 с загрузки (336) |
| CalamityAmmo | 1.2.1.9 | Патроны | | |
| CalamityBardHealer | 0.13.6 | Бард и Целитель × Calamity | | |
| CalamityCrossmodVulnerabilities | 1.1.2 | Исправления кроссмода | | |
| CalamitySimpleWhipAddon | 1.15.14 | Кнуты | | |
| RevengeancePlus | 0.4.6 | Правки Revengeance | | |
| WHummusMultiModBalancing | 1.6.5 | Общий баланс модов | | Конфликт хуков с InfernalEclipseAPI (1917) |
| RogueExpansion | 1.1.0 | Расширение разбойника | | ⚠ 74 предупреждения «Could not resolve Calamity rarity» (2053) |
| RogueRecalc | 0.9.1 | Ребаланс разбойника | | |
| ThrowerUnification | 0.3.15.2 | Объединение метателя | | |
| CalValEX | 11.4.0 | Косметика Calamity | | |

## Fargo

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| Fargowiltas | 2.8.8 | Базовый Fargo: призыв, QoL | Fargo | |
| FargowiltasSouls | 1.4.2.5 (?) | Души, Силы, Eternity | Fargo | Версия под сомнением: на вики последняя 1.7.3.9 |
| FargowiltasCrossmod | 1.2.0.25 | Calamity – Fargo's Souls DLC | жёстко | 13 предупреждений tML о полях-ссылках (2587) |
| FargoThorium | 0.48 | Fargo × Thorium | жёстко | |

## Thorium, SOTS и прочий кроссмод

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| ThoriumMod | 1.7.0.3 | Контент Thorium | | ⚠ ~5,9 с загрузки (328) |
| ThoriumRework | 1.5.10 | Ребаланс Thorium | | |
| SOTS | 0.23.3.0 | Secrets of the Shadows | | Ошибка `SOTS.Call` (2289) |
| SOTSBardHealer | 0.3.0 | Бард и Целитель × SOTS | | |
| InfernumSOTSSanctuaryAdjuster | 1.1 | Infernum × Святилище SOTS | | |
| SerousCommonLib | 1.0.5 | Библиотека | | |
| Consolaria | 2.0.0.6 | Контент | | |

## Контент

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| Daybreak | 2.1.0 | Контент и визуал | | 5 несработавших хуков (417) |
| BlueMoon | 2.0.1 | Контент и визуал | | |
| OrchidMineshaft | 1.1.1 | Структуры | | |
| XDContentMod | 1.1.3 | Контент | | |
| YouBoss | 1.0.12 | Босс | | |
| Miscellanaria | 1.0.5 | Мелочи | | |
| VervCaves | 1.1.4 | Пещеры | | |
| LargeHerbs | 0.37 | Травы | | |
| Munchies | 1.4.2 | Учёт расходников | | |
| MunchiesAuricSoulsAddon | 2.2 | Дополнение Munchies | | |
| FishingMinigame | 1.2.6 | Мини-игра рыбалки | | |

## Визуал

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| VFXPlus | 1.0 | Эффекты | | ⚠ визуальные эффекты, замерить |
| VFXPlusBoss | 0.2 | Эффекты боссов | | ⚠ визуальные эффекты, замерить |
| VFXPlusBossRU | 0.0.1 | Русский перевод VFXPlusBoss | | |
| CalamityVFXPlus | 0.0.4 | Calamity × VFXPlus | | ⚠ визуальные эффекты, замерить |
| RealisticSky | 1.0.22 | Небо | | ⚠ шейдер неба, замерить |
| Lights | 1.2.2 | Освещение | | ⚠ освещение, замерить |
| AtmosphericLava | 1.0 | Лава | | |
| BetterBlending | 1.0.1 | Стыки блоков | | |
| FancyHooks | 0.11111 | Крюки | | |
| FancyWhips | 1.1 | Кнуты | | |
| LootBeams | 1.7.3.1 | Лучи над добычей | | |
| PrettyRarities | 1.4.4 | Редкости предметов | | ⚠ 6 ошибок повторной регистрации шейдера (1872); 0,6 с ассетов (1878) |
| SylaResourcePackLib | 1.0 | Библиотека ресурс-паков | | |
| ColoredDamageTypes | 1.8.2 | Цвет урона по типам | | |
| LookMod | 1.0.6.1 | Внешний вид | | |
| BTitles | 1.7.1 | Титульный экран | | |

## Музыка

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityModMusic | 2.0.2.2 | Музыка Calamity | | |
| InfernumModeMusic | 2.0.1.6 | Музыка Infernum | | |
| UnCalamityModMusic | 1.0.9 | Замена музыки Calamity | | |
| ClamityMusic | 1.0.3.31 | Музыка Clamity | | |
| DDMusicMod | 0.2 | Музыка | | |
| MusicDisplay | 1.1.0.0 | Название трека | | |

## Производительность

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| HighFPSSupport | 0.6.6.2 | Высокий FPS | | |
| Nitrate | 0.3.4 | Производительность и свет | | ⚠ вместе с NotQuiteNitrate: проверить, не дубль ли |
| NotQuiteNitrate | 1.0.6 | Наследник Nitrate | | ⚠ см. Nitrate |

## QoL, интерфейс, инструменты, библиотеки

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| BossChecklist | 1.5.1 | Список боссов | | Неизвестное сообщение `AddToBossCollection` (2294) |
| MagicStorage | 0.6.0.3 | Хранилище и крафт | | |
| MagicRecipeIntegrator | 0.1 | Рецепты в Magic Storage | | |
| CrossmodStorage | 1.2 | Хранилище кроссмода | | |
| RecipeBrowser | 0.9.9 | Поиск рецептов | | |
| ShopExpander | 1.2.6 | Расширенные магазины | | |
| SummonsUI | 1.3.1.1 | Призывные слоты | | |
| DialogueTweak | 1.5.2.1 | Диалоги NPC | | |
| FasterUI | 1.0.1 | Отзывчивость интерфейса | | |
| EvilPylon | 2.24 | Пилон | | |
| TeamSpectate | 2.3.2 | Наблюдение в мультиплеере | | |
| EfficientNohits | 2.2.1 | Учёт no-hit | | |
| HEROsMod | 0.4.12 | Админ-инструменты | | В итоговой сборке нужен? |
| DragonLens | 1.3.2 | Отладка и читы | | ⚠ 107 с фоновой загрузки ассетов предметов (2621); в итоговой сборке нужен? |
| PackBuilder | 1.2.2 | Сборка модпака | | |
| StructureHelper | 2.2.0 | Структуры | | |
| SubworldLibrary | 2.2.1.3 | Подмиры | | |

## Свои моды

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityLostContent | 0.2.0 | Затонувшее море | | |
| RagnarokFargoDLC | 0.1.0 | Зачарования и Силы | жёстко | Основная работа этапа 2 |
| RagnarokClasses | ? | Реворк классов | слабо | Fargo только в 7 файлах, по имени |
