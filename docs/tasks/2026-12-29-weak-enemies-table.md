# Прогон всех врагов: 1.3.0 и 1.4.0

Уровень 117, 1425 здоровья, «Выживание», «Уровень угрозы» 5. Силовая броня: DR 1400, ER 1065, обе руки сломаны; без неё: DR 60, ER 35.
«Удар» — медиана в % здоровья, «Убьёт» — за сколько секунд один враг убил бы стоящего игрока (замер за 10 с, разброс от запуска к запуску заметный: у врага 3–10 ударов).
Волки, рад-муравьи, рад-крысы, рой, краб-отшельник, туманный ползун в силовой броне измерены до последней подстройки: их доля потом
снижена примерно на 15–20%, столбцы «без СБ» — уже окончательная версия.
Пусто — не мерили. «Не попал» — радолени убегают, турели и аниматроны в этом тесте не стреляли.

| Враг | Вариант | Удар: 1.3.0 | Удар: 1.4.0 | Удар: без СБ | Убьёт: 1.3.0 | Убьёт: 1.4.0 | Убьёт: без СБ |
|---|---|---|---|---|---|---|---|
| Детёныш болотника | `own_0016962D` |  | 13% | 15% |  | 11 с | 8 с |
| Нюка-рейдер, ближний бой | `own_0602E7F0` | 22% | 68% | 97% | 10 с | 3 с | 2 с |
| Последователь (Disciples) | `own_0602E7ED` | 24% | 50% | 41% | 14 с | 5 с | 25 с |
| Рейдер, ближний бой (сильный) | `own_00149CA1` | 12% | 30% | 25% | 14 с | 6 с | 6 с |
| Рейдер, ближний бой (слабый) | `own_00047162` | 5% | 14% | 12% | 26 с | 12 с | 14 с |
| Стрелок, ближний бой | `own_0023D8CD` | 8% | 16% | 28% | 8 с | 15 с | 9 с |
| Супермутант, ближний бой (сильный) | `own_0014239A` | 15% | 35% | 39% | 8 с | 5 с | 5 с |
| Супермутант, ближний бой (слабый) | `own_000EDCD6` | 99% | 78% | 90% | 2 с | 3 с | 2 с |
| Супермутант-камикадзе | `own_0010C64D` |  | 5% | 26% |  | 211 с | 4 с |
| Траппер | `own_03002DBD` | 38% | 45% | 70% | 7 с | 5 с | 7 с |
| Рейдер: BaseballBat | `w_BaseballBat` |  | 26% |  |  | 7 с |  |
| Рейдер: Baton | `w_Baton` |  | 25% |  |  | 6 с |  |
| Рейдер: Board | `w_Board` |  | 27% |  |  | 8 с |  |
| Рейдер: ChineseOfficerSword | `w_ChineseOfficerSword` |  | 24% |  |  | 4 с |  |
| Рейдер: DLC03_MeatHook | `w_DLC03_MeatHook` |  | 6% |  |  | 17 с |  |
| Рейдер: DLC03_PoleHook | `w_DLC03_PoleHook` |  | 52% |  |  | 3 с |  |
| Рейдер: DLC04_DisciplesBlade | `w_DLC04_DisciplesBlade` |  | 66% |  |  | 2 с |  |
| Рейдер: Knife | `w_Knife` |  | 19% |  |  | 4 с |  |
| Рейдер: LeadPipe | `w_LeadPipe` |  | 27% |  |  | 10 с |  |
| Рейдер: Machete | `w_Machete` | 12% | 27% | 27% | 13 с | 5 с | 5 с |
| Рейдер: PipeWrench | `w_PipeWrench` |  | 26% |  |  | 8 с |  |
| Рейдер: PoolCue | `w_PoolCue` |  | 25% |  |  | 8 с |  |
| Рейдер: PowerFist | `w_PowerFist` | 5% | 29% |  | 21 с | 4 с |  |
| Рейдер: Ripper | `w_Ripper` | 11% | 12% |  | 6 с | 14 с |  |
| Рейдер: Shishkebab | `w_Shishkebab` |  | 34% |  |  | 6 с |  |
| Рейдер: Sledgehammer | `w_Sledgehammer` | 13% | 30% | 35% | 13 с | 4 с | 5 с |
| Рейдер: SuperSledge | `w_SuperSledge` |  | 36% |  |  | 6 с |  |
| Рейдер: Switchblade | `w_Switchblade` |  | 21% |  |  | 4 с |  |
| Рейдер: TireIron | `w_TireIron` |  | 22% |  |  | 4 с |  |
| Бегемот | `EncSMBehemoth01Template` |  | 45% |  |  | 3 с |  |
| Бегемот | `EncSMBehemoth03` | 150% | 78% | 182% | 2 с | 2 с | 1 с |
| Бегемот | `EncSMBehemoth04` |  | 78% |  |  | 2 с |  |
| Болотник | `DLC04EncNukalurk01Template` |  | 51% |  |  | 2 с |  |
| Болотник | `EncMirelurk00` |  | 25% |  |  | 5 с |  |
| Болотник | `EncMirelurk03` | 9% | 44% | 42% | 11 с | 3 с | 3 с |
| Болотник-охотник | `DLC04EncNukalurkHunter01` |  | 21% |  |  | 3 с |  |
| Болотник-охотник | `EncMirelurkHunter01` |  | 12% |  |  | 3 с |  |
| Болотник-охотник | `EncMirelurkHunter03` | 11% | 24% | 13% | 3 с | 3 с | 3 с |
| Брамилафф | `DLC04EncBrahmiluff01Template` | 3% | 39% | 35% | 64 с | 9 с | 6 с |
| Волк | `DLC03_EncWolf01Template` |  | 29% |  |  | 4 с |  |
| Волк | `DLC03_EncWolf03` | 6% | 30% | 31% | 58 с | 4 с | 8 с |
| Волк | `DLC03_EncWolf05` |  | 44% |  |  | 3 с |  |
| Гончая мутантов | `EncMutantHound01` |  | 29% |  |  | 4 с |  |
| Гончая мутантов | `EncMutantHound02` | 6% | 35% | 33% | 15 с | 4 с | 4 с |
| Дикая собака | `EncRaiderDog01Vicious` |  | 31% |  |  | 3 с |  |
| Дикая собака | `EncViciousDog04` | 6% | 30% | 31% | 29 с | 7 с | 8 с |
| Дикая собака | `EncViciousDog06` |  | 44% |  |  | 3 с |  |
| Дикий гуль | `encFeralGhoul01Template` |  | 23% |  |  | 5 с |  |
| Дикий гуль | `encFeralGhoul05` | 47% | 44% | 44% | 5 с | 2 с | 4 с |
| Дикий гуль | `encFeralGhoul08` |  | 69% |  |  | 2 с |  |
| Жалокрыл | `EncStingwing01Template` |  | 22% |  |  | 15 с |  |
| Жалокрыл | `EncStingwing03` | 5% | 34% | 31% | 112 с | 15 с | 33 с |
| Жалокрыл | `EncStingwing05` |  | 39% |  |  | 13 с |  |
| Коготь смерти | `EncDeathclaw01Template` |  | 33% |  |  | 5 с |  |
| Коготь смерти | `EncDeathclaw05` | 16% | 59% | 57% | 10 с | 3 с | 3 с |
| Коготь смерти | `EncDeathclaw08` |  | 62% |  |  | 3 с |  |
| Королева болотников | `EncMirelurkQueen` | 23% | 22% | 48% | 3 с | 3 с | 2 с |
| Король болотников | `DLC04EncNukalurkKing01` | 9% | 39% | 39% | 13 с | 5 с | 3 с |
| Король болотников | `EncMirelurkKing01` |  | 43% |  |  | 4 с |  |
| Король болотников | `EncMirelurkKing02` |  | 26% |  |  | 4 с |  |
| Краб-отшельник | `DLC03_EncHermitCrab01Template` |  | 32% |  |  | 4 с |  |
| Краб-отшельник | `DLC03_EncHermitCrab03` | 19% | 40% | 41% | 6 с | 4 с | 4 с |
| Краб-отшельник | `DLC03_EncHermitCrab05` |  | 36% |  |  | 3 с |  |
| Кровосос | `EncBloodbug01Template` | 10% | 30% |  | 18 с | 7 с |  |
| Кровосос | `EncBloodbug05` | 9% | 23% | 21% | 16 с | 6 с | 8 с |
| Кровосос | `EncBloodbug06` | 10% | 27% |  | 14 с | 6 с |  |
| Кровочервь | `DLC04_EncBloodworm01Template` |  | 16% |  |  | 16 с |  |
| Кровочервь | `DLC04_EncBloodworm06_LargeVenomous` | 5% | 22% | 23% | 18 с | 9 с | 6 с |
| Кровочервь | `DLC04_EncBloodworm07_LargeGlowing` |  | 24% |  |  | 8 с |  |
| Кротокрыс | `EncMolerat02` |  | 13% |  |  | 7 с |  |
| Кротокрыс | `EncMolerat03` | 5% | 24% | 24% | 25 с | 9 с | 9 с |
| Кротокрыс | `EncMolerat04` |  | 29% |  |  | 9 с |  |
| Пещерный сверчок | `DLC04_EncCaveCricket01Template` |  | 43% |  |  | 4 с |  |
| Пещерный сверчок | `DLC04_EncCaveCricket03` | 21% | 39% | 37% | 24 с | 6 с | 6 с |
| Пещерный сверчок | `DLC04_EncCaveCricketGlowing01` |  | 34% |  |  | 7 с |  |
| Рад-крыса | `DLC04_EncRadRat01Template_SmallNormal` |  | 33% |  |  | 6 с |  |
| Рад-крыса | `DLC04_EncRadRat05_LargeMild` | 17% | 26% | 38% | 7 с | 13 с | 4 с |
| Рад-крыса | `DLC04_EncRadRat07_LargeMajorGlowing` |  | 31% |  |  | 5 с |  |
| Рад-муравей | `DLC04_EncRadAnt01Template` |  | 21% |  |  | 5 с |  |
| Рад-муравей | `DLC04_EncRadAnt07Large` | 5% | 24% | 20% | 22 с | 4 с | 5 с |
| Рад-муравей | `DLC04_EncRadAnt09LargeGlowing` |  | 26% |  |  | 4 с |  |
| Радолень | `DLC03_EncRadstag03b` | не попал | не попал | не попал |  |  |  |
| Радолень | `DLC03_EncRadstag06` |  | 29% |  |  | 4 с |  |
| Радолень | `EncRadstag00Template` |  | не попал |  |  |  |  |
| Радскорпион | `EncRadscorpion01Template` |  | 25% |  |  | 6 с |  |
| Радскорпион | `EncRadscorpion04` | 7% | 43% | 39% | 27 с | 3 с | 3 с |
| Радскорпион | `EncRadscorpion07` |  | 57% |  |  | 2 с |  |
| Радтаракан | `EncRadRoach` |  | 13% |  |  | 15 с |  |
| Радтаракан | `EncRadRoachGlowing` | 5% | 15% | 17% | 24 с | 9 с | 10 с |
| Рой муравьёв | `DLC04_EncSwarm01Template` |  | 26% |  |  | 13 с |  |
| Рой муравьёв | `DLC04_EncSwarm02` | 21% | 27% | 43% | 25 с | 3 с | 3 с |
| Рой муравьёв | `DLC04_EncSwarmGlowing01` |  | 42% |  |  | 6 с |  |
| Светящийся | `encFeralGhoulGlowing01` |  | 44% |  |  | 4 с |  |
| Светящийся | `encFeralGhoulGlowing02` | 60% | 56% | 55% | 3 с | 3 с | 2 с |
| Светящийся | `encFeralGhoulGlowing03` |  | 69% |  |  | 2 с |  |
| Собака рейдеров | `EncRaiderDog01` |  | 23% |  |  | 7 с |  |
| Собака рейдеров | `EncRaiderDog03` | 9% | 30% | 30% | 29 с | 5 с | 6 с |
| Собака рейдеров | `EncRaiderDog04` |  | 29% |  |  | 5 с |  |
| Туманный ползун | `DLC03_EncFogCrawler02` | 11% | 23% | 30% | 12 с | 6 с | 9 с |
| Туманный ползун | `DLC03_EncFogCrawler03` |  | 29% |  |  | 5 с |  |
| Туманный ползун | `DLC03_EncFogCrawler05` |  | 31% |  |  | 8 с |  |
| Удильщик | `DLC03_EncAngler01Template` | 14% | 45% |  | 12 с | 2 с |  |
| Удильщик | `DLC03_EncAngler03` | 19% | 36% | 43% | 5 с | 4 с | 3 с |
| Удильщик | `DLC03_EncAngler04` |  | 41% |  |  | 4 с |  |
| Хлебала | `DLC03_EncGulper03` |  | 36% |  |  | 3 с |  |
| Хлебала | `DLC03_EncGulper04` | 19% | 36% | 43% | 8 с | 4 с | 2 с |
| Хлебала мелкая | `DLC03_EncGulper01Template` |  | 40% |  |  | 3 с |  |
| Хлебала мелкая | `DLC03_EncGulper02` | 12% | 38% | 37% | 8 с | 2 с | 3 с |
| Штурмотрон | `DLC01EncBotRaiderAssaultron01a` |  | 19% |  |  | 2 с |  |
| Штурмотрон | `DLC04EncSpaceAssaultron05` | 62% | 28% | 42% | 2 с | 2 с | 2 с |
| Штурмотрон | `EncAssaultron02` |  | 38% |  |  | 2 с |  |
| Яо-гай | `DLC03_EncYaoGuai02a` | 21% | 43% | 54% | 8 с | 3 с | 3 с |
| Яо-гай | `EncYaoGuai00` |  | 35% |  |  | 6 с |  |
| Яо-гай | `EncYaoGuai06` |  | 64% |  |  | 3 с |  |
| Дети Атома | `own_00213F53` | 3% | 7% | 0% | 76 с | 8 с | 34 с |
| Оператор (Operators) | `own_0602E80C` | 24% | 39% | 43% | 4 с | 9 с | 12 с |
| Охотник Института | `own_0020AEE8` | 6% | 10% | 12% | 7 с | 6 с | 3 с |
| Рейдер (сильный) | `own_00149C9F` | 10% | 11% | 30% | 26 с | 19 с | 3 с |
| Рейдер (слабый) | `own_000758AF` | 11% | 10% | 25% | 32 с | 17 с | 7 с |
| Синт (сильный) | `own_001A03F9` | 3% | 5% | 19% | 20 с | 15 с | 4 с |
| Синт (слабый) | `own_00063EA0` | 5% | 11% | 5% | 17 с | 5 с | 6 с |
| Солдат Братства | `own_0021DDB7` | не попал | не попал | не попал |  |  |  |
| Стая (Pack) | `own_0602E80D` | 25% | 33% | 71% | 3 с | 3 с | 3 с |
| Стрелок | `own_0007050A` | 42% | 71% | 102% | 3 с | 7 с | 10 с |
| Супермутант, автомат | `own_00142398` | 7% | 7% | 16% | 5 с | 5 с | 4 с |
| Супермутант, винтовка | `own_00142397` | 29% | 31% | 27% | 9 с | 2 с | 6 с |
| Супермутант, миниган | `own_0014239B` | 5% | 3% | 11% | 3 с | 5 с | 1 с |
| Триггермен | `own_000D3FD1` | 3% | 5% | 6% | 14 с | 11 с | 18 с |
| Рейдер: 10mm | `w_10mm` | 3% |  |  | 14 с |  |  |
| Рейдер: 44 | `w_44` | 32% |  |  | 6 с |  |  |
| Рейдер: AssaultRifle | `w_AssaultRifle` | 9% |  |  | 6 с |  |  |
| Рейдер: CombatRifle | `w_CombatRifle` | 10% |  |  | 9 с |  |  |
| Рейдер: CombatShotgun | `w_CombatShotgun` | 11% |  |  | 7 с |  |  |
| Рейдер: DLC03_LeverGun | `w_DLC03_LeverGun` | 11% |  |  | 24 с |  |  |
| Рейдер: DLC03_RadiumRifle | `w_DLC03_RadiumRifle` | 7% |  |  | 10 с |  |  |
| Рейдер: DLC04_HandMadeGun | `w_DLC04_HandMadeGun` | 9% |  |  | 8 с |  |  |
| Рейдер: DoubleBarrelShotgun | `w_DoubleBarrelShotgun` | 16% |  |  | 17 с |  |  |
| Рейдер: GammaGun | `w_GammaGun` | 3% | 1% |  | 51 с | 64 с |  |
| Рейдер: GatlingLaser | `w_GatlingLaser` | 8% |  |  | 2 с |  |  |
| Рейдер: HuntingRifle | `w_HuntingRifle` | 11% | 20% | 27% | 30 с | 10 с | 10 с |
| Рейдер: InstituteLaserGun | `w_InstituteLaserGun` | 15% | 11% |  | 3 с | 7 с |  |
| Рейдер: LaserGun | `w_LaserGun` | 12% |  |  | 7 с |  |  |
| Рейдер: Minigun | `w_Minigun` | 4% |  |  | 4 с |  |  |
| Рейдер: PipeBoltAction | `w_PipeBoltAction` | 10% | 23% |  | 18 с | 15 с |  |
| Рейдер: PipeGun | `w_PipeGun` | 4% |  |  | 10 с |  |  |
| Рейдер: PipeRevolver | `w_PipeRevolver` | 7% | 21% | 19% | 50 с | 7 с | 26 с |
| Рейдер: PlasmaGun | `w_PlasmaGun` | 14% |  |  | 6 с |  |  |
| Рейдер: RailwayRifle | `w_RailwayRifle` | 36% |  |  | 6 с |  |  |
| Рейдер: SubmachineGun | `w_SubmachineGun` | 3% | 9% | 7% | 10 с | 8 с | 7 с |
| Аниматронный пришелец | `DLC04_EncAnimatronicAlien01Template` |  | не попал |  |  |  |  |
| Аниматронный пришелец | `DLC04_EncAnimatronicAlien03` | не попал | не попал | не попал |  |  |  |
| Аниматронный пришелец | `DLC04_EncAnimatronicAlien05` |  | не попал |  |  |  |  |
| Дутень | `EncBloatfly01Template` | 4% | 2% |  | 35 с | 12 с |  |
| Дутень | `EncBloatfly03` | 14% | 13% | 26% | 15 с | 8 с | 4 с |
| Дутень | `EncBloatfly04` | 11% | 31% |  | 6 с | 5 с |  |
| Мистер Помощник | `EncCurieRobot` |  | 8% |  |  | 16 с |  |
| Мистер Помощник | `EncMrHandy` |  | 31% |  |  | 5 с |  |
| Мистер Помощник | `encMrGutsy02` | 7% | 7% | 15% | 4 с | 3 с | 3 с |
| Мистер Храбрец (автоматроны) | `DLC01EncBotRaiderMrHandy01a` |  | 14% |  |  | 18 с |  |
| Мистер Храбрец (автоматроны) | `DLC01EncBotRaiderMrHandy02` | 2% | 3% | 40% | 179 с | 80 с | 6 с |
| Мистер Храбрец (автоматроны) | `DLC01EncBotRaiderMrHandy04` |  | 24% |  |  | 4 с |  |
| Охранный бот | `DLC01EncBotRaiderSentry01a` |  | 7% |  |  | 1 с |  |
| Охранный бот | `EncSentryBot02` | 4% | 13% | 10% | 11 с | 4 с | 4 с |
| Охранный бот | `EncSentryBot04` |  | 21% |  |  | 5 с |  |
| Протектрон | `DLC01CompWorkbenchBot` |  | 13% |  |  | 7 с |  |
| Протектрон | `DLC01EncBotRaiderProtectron02` | 7% | 7% | 18% | 16 с | 9 с | 5 с |
| Протектрон | `EncProtectron01Template` |  | 12% |  |  | 11 с |  |
| Робоглаз | `DLC01EncMechEyeBot01Template` |  | 8% |  |  | 10 с |  |
| Робоглаз | `DLC01EncMechEyeBot02` | 2% | 8% | 10% | 49 с | 12 с | 9 с |
| Робомозг | `DLC01EncMechRoboBrain01a` |  | 9% |  |  | 24 с |  |
| Робомозг | `DLC01EncMechRoboBrain02` | 10% | 16% | 13% | 24 с | 10 с | 13 с |
| Робомозг | `DLC01EncMechRoboBrain04` |  | 32% |  |  | 6 с |  |
| Турель | `DLC04EncTurretBubble06` |  | не попал |  |  |  |  |
| Турель | `EncTurretBubble01MachineGun` |  | не попал |  |  |  |  |
| Турель | `EncTurretBubble04Laser3shot` | не попал | не попал | не попал |  |  |  |
| Турель на треноге | `EncTurretStandingCart01Template` |  | не попал |  |  |  |  |
| Турель на треноге | `EncTurretTripod03Incendiary` | не попал | не попал | не попал |  |  |  |
| Турель на треноге | `EncTurretTripod04Explosive` |  | не попал |  |  |  |  |
