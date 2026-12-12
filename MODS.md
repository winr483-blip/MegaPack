# MODS

87 включённых модов на 2026-12-11 (`tModLoader/Mods/enabled.json`).

- **Версии** прочитаны из заголовков установленных `.tmod` 2026-12-11 (tModLoader 2026.10.3.1, берётся самая новая папка мода). **Роли** из снимка `TerrariaModpackContext/MODS_INDEX.md` от 2026-11-28: версии в том снимке устарели, ему не верить.
- **Fargo:** `Fargo` — сам Fargo; `жёстко` — без Fargo не загрузится; `слабо` — ищет Fargo по имени и работает без него. Пусто — не проверено.
- **Замечания** взяты из `TerrariaModpackContext/Logs/client.log` от 2026-11-27 (номера строк в скобках). Общая загрузка 84 с, JIT 31 с (2570, 1930).
- ⚠ — подозреваемый для этапа 3 (загрузка, FPS или ошибки). Это повод для замера, не приговор.

С 2026-11-28 добавлен RagnarokClasses; убраны MeleeWeaponEffects и MeleeEffectsWithCalamity.

## Ядро: Calamity и надстройки

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityMod | 2.2.4 | Основной контент | | ⚠ ~7,0 с загрузки (326); 29 предупреждений о неверном вызове `SetDamageReductionSpecific` от другого мода (2003) |
| InfernumMode | 2.0.1.35 | Переработка ИИ боссов | | ⚠ ~4,4 с загрузки, 1,7 с ожидания ассетов (346, 1203) |
| InfernalEclipseAPI | 0.10.8 | API сборки Infernal Eclipse | | ⚠ ~6,9 с загрузки (369); 12 несработавших хуков (1511); вызывает SOTS с неверным параметром → исключение (2273) |
| InfernalEclipseWeaponsDLC | 1.6.0.4 | Оружие Infernal Eclipse | | |
| RagnarokMod | 1.6.0.10 | Контент и боссы Ragnarok | | 10 предупреждений tML о полях-ссылках (1636) |
| Luminance | 1.0.14 | Библиотека освещения и эффектов | | ⚠ 0,9 с ожидания ассетов (772) |
| Clamity | 1.0.4.6 | Дополнение к Calamity | | |
| CatalystMod | 1.1.8 | Контент Catalyst | | |
| CalamityHunt | 1.2.3 | Охота на Goozma | | ⚠ 1,1 с ожидания ассетов (1082) |
| NoxusBoss | 1.2.31 | Wrath of the Gods | | ⚠ ~3,9 с загрузки (336) |
| CalamityAmmo | 1.2.2.1 | Патроны | | |
| CalamityBardHealer | 0.13.10 | Бард и Целитель × Calamity | | |
| CalamityCrossmodVulnerabilities | 1.3 | Исправления кроссмода | | |
| CalamitySimpleWhipAddon | 1.20.3 | Кнуты | | |
| RevengeancePlus | 0.6.1 | Правки Revengeance | | |
| WHummusMultiModBalancing | 1.6.9 | Общий баланс модов | | Конфликт хуков с InfernalEclipseAPI (1917) |
| RogueExpansion | 1.2.0 | Расширение разбойника | | ⚠ 74 предупреждения «Could not resolve Calamity rarity» (2053) |
| RogueRecalc | 0.9.3 | Ребаланс разбойника | | |
| ThrowerUnification | 0.3.15.6 | Объединение метателя | | |
| CalValEX | 11.4.2 | Косметика Calamity | | |

## Fargo

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| Fargowiltas | 3.3.6.7 | Базовый Fargo: призыв, QoL | Fargo | |
| FargowiltasSouls | 1.7.3.9 | Души, Силы, Eternity | Fargo | |
| FargowiltasCrossmod | 1.2.0.28 | Calamity – Fargo's Souls DLC | жёстко | 13 предупреждений tML о полях-ссылках (2587) |
| FargoThorium | 0.49.1 | Fargo × Thorium | жёстко | |

## Thorium, SOTS и прочий кроссмод

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| ThoriumMod | 1.7.2.8 | Контент Thorium | | ⚠ ~5,9 с загрузки (328) |
| ThoriumRework | 1.6.6 | Ребаланс Thorium | | |
| SOTS | 0.25.1.9 | Secrets of the Shadows | | Ошибка `SOTS.Call` (2289) |
| SOTSBardHealer | 0.3.2 | Бард и Целитель × SOTS | | |
| InfernumSOTSSanctuaryAdjuster | 1.2 | Infernum × Святилище SOTS | | |
| SerousCommonLib | 1.0.7 | Библиотека | | |
| Consolaria | 2.2.3 | Контент | | |

## Контент

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| Daybreak | 2.4.0 | Контент и визуал | | 5 несработавших хуков (417) |
| BlueMoon | 2.0.2.2 | Контент и визуал | | |
| OrchidMineshaft | 1.2.5 | Структуры | | |
| XDContentMod | 1.4 | Контент | | |
| YouBoss | 1.0.14 | Босс | | |
| Miscellanaria | 1.0.5 | Мелочи | | |
| VervCaves | 1.1.7 | Пещеры | | |
| LargeHerbs | 0.6 | Травы | | |
| Munchies | 1.4.2 | Учёт расходников | | |
| MunchiesAuricSoulsAddon | 2.4 | Дополнение Munchies | | |
| FishingMinigame | 1.2.7 | Мини-игра рыбалки | | |

## Визуал

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| VFXPlus | 1.1 | Эффекты | | ⚠ визуальные эффекты, замерить |
| VFXPlusBoss | 0.21 | Эффекты боссов | | ⚠ визуальные эффекты, замерить |
| VFXPlusBossRU | 0.0.1 | Русский перевод VFXPlusBoss | | |
| CalamityVFXPlus | 0.0.4.1 | Calamity × VFXPlus | | ⚠ визуальные эффекты, замерить |
| RealisticSky | 1.0.24 | Небо | | ⚠ шейдер неба, замерить |
| Lights | 1.5 | Освещение | | ⚠ освещение, замерить |
| AtmosphericLava | 1.0 | Лава | | |
| BetterBlending | 1.2.6 | Стыки блоков | | |
| FancyHooks | 0.11111 | Крюки | | |
| FancyWhips | 1.1 | Кнуты | | |
| LootBeams | 1.9.4.5 | Лучи над добычей | | |
| PrettyRarities | 1.4.4 | Редкости предметов | | ⚠ 6 ошибок повторной регистрации шейдера (1872); 0,6 с ассетов (1878) |
| SylaResourcePackLib | 1.0 | Библиотека ресурс-паков | | |
| ColoredDamageTypes | 1.8.5 | Цвет урона по типам | | |
| LookMod | 1.3.4.1 | Внешний вид | | |
| BTitles | 2.8.6.1 | Титульный экран | | |

## Музыка

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityModMusic | 2.1 | Музыка Calamity | | |
| InfernumModeMusic | 2.0.1.8 | Музыка Infernum | | |
| UnCalamityModMusic | 2.1.3 | Замена музыки Calamity | | |
| ClamityMusic | 1.0.3.4 | Музыка Clamity | | |
| DDMusicMod | 0.2.1 | Музыка | | |
| MusicDisplay | 1.2.3.7 | Название трека | | |

## Производительность

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| HighFPSSupport | 0.6.6.5 | Высокий FPS | | |
| Nitrate | 0.4.2 | Производительность и свет | | ⚠ вместе с NotQuiteNitrate: проверить, не дубль ли |
| NotQuiteNitrate | 1.0.9.1 | Наследник Nitrate | | ⚠ см. Nitrate |

## QoL, интерфейс, инструменты, библиотеки

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| BossChecklist | 2.2.4 | Список боссов | | Неизвестное сообщение `AddToBossCollection` (2294) |
| MagicStorage | 0.7.0.11 | Хранилище и крафт | | |
| MagicRecipeIntegrator | 0.2 | Рецепты в Magic Storage | | |
| CrossmodStorage | 1.2 | Хранилище кроссмода | | |
| RecipeBrowser | 0.12.0.3 | Поиск рецептов | | |
| ShopExpander | 1.8.1 | Расширенные магазины | | |
| SummonsUI | 1.3.3 | Призывные слоты | | |
| DialogueTweak | 1.6.3 | Диалоги NPC | | |
| FasterUI | 1.0.1 | Отзывчивость интерфейса | | |
| EvilPylon | 2.2 | Пилон | | |
| TeamSpectate | 4.0 | Наблюдение в мультиплеере | | |
| EfficientNohits | 2.4.6 | Учёт no-hit | | |
| HEROsMod | 0.4.18.1 | Админ-инструменты | | В итоговой сборке нужен? |
| DragonLens | 2.2 | Отладка и читы | | ⚠ 107 с фоновой загрузки ассетов предметов (2621); в итоговой сборке нужен? |
| PackBuilder | 2.0.1 | Сборка модпака | | |
| StructureHelper | 3.1.1 | Структуры | | |
| SubworldLibrary | 2.3.0.1 | Подмиры | | |

## Свои моды

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| CalamityLostContent | 0.2.0 | Затонувшее море | | |
| RagnarokFargoDLC | 0.1.0 | Зачарования и Силы | жёстко | Основная работа этапа 2 |
| RagnarokClasses | 0.1.0 | Реворк классов | слабо | Fargo только в 7 файлах, по имени |

## Кандидаты (не включены)

| Мод | Версия | Роль | Fargo | Замечания |
|---|---|---|---|---|
| SpiritReforged | 0.2.3.3 | Контент, биомы, свой океан | нет связи | Требует SpiritMusic; конфликт океана с Calamity по порядку генерации; ROADMAP S.1–S.5 |
| SpiritMod (Spirit Classic) | 1.5.0.49 | Контент, 8 боссов, 3 биома | нет связи | Ставится вместе с SpiritReforged; тяжёлый; ROADMAP C.1–C.3 |
