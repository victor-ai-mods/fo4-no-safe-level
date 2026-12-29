# No Safe Level

A Fallout 4 mod that keeps the Commonwealth dangerous at any level. In vanilla, by the late game you
become a walking tank: enemies barely scratch you. With this mod armor damage resistance is reduced by
25%, and enemy damage gets correction multipliers, so a fight at level 50 feels like Corvega at level 4.
MCM settings: **Threat level** 1-10 (5 is the intended balance, tuned for Survival) and **Remove +5 enemy
health per level above level** 0-100 (default 50, 0 = off): high-level enemies stop being bullet sponges.
There are no switches for single enemies: since 1.4.0 all of them are dangerous, and Threat level sets the overall
difficulty.

Download: [Nexus Mods](https://www.nexusmods.com/fallout4/mods/109500).

**Spoiler warning.** The Nexus page keeps the mechanics secret on purpose. This repository explains them
in full: the design notes are in Russian (`ANALYSIS.md`, `PLAN.md`), the details below are in English.

Русское описание, устройство и сборка - [README.ru.md](README.ru.md).

## How it works (spoilers)

- A hidden perk on the player multiplies incoming weapon damage by `1 + AV` per **damage band** (a group of
  attacks with similar damage and type): base-game weapons by `GetIsID`, creature attacks by the
  attacker's `UnarmedDamage` (plus the weapon for creatures whose attack has its own damage), other
  weapons (DLC, mods) by keyword categories. Explosives are left alone.
- A Papyrus script (`papyrus/NSL/Main.psc`) recalculates every band's multiplier when your level, DR/ER,
  Threat level or the Survival multiplier changes. For a band with typical damage `P` the target hit is
  `max(K(level) * P, floor)`, where `K` keeps level-appropriate enemies as deadly as the Corvega raiders
  and the floor makes the weakest enemy kill an unarmored player in about 4 hits on Survival. Armor then
  stops 25% less of the damage. The script solves the inverse problem so the vanilla formula produces
  exactly that hit.
- Creature attacks get no `K` (their damage already grows with the variant level), only the floor and the
  armor change. `Q/P` is capped at 20, so a wrong typical damage can't turn into a one-shot (the bloatfly's
  weapon says 1, a level 75 bloatfly shot hits for ~27: measured in game, used as the band damage).
- **Power armor.** The vanilla `PowerArmorPerk` multiplies incoming damage before armor by the player's
  `PADamageMult`; every intact piece of vanilla power armor lowers it by 0.05 (`EnchPA_ReducePADamageMult`),
  a full suit gives 0.7. The script compensates it in full: power armor protects like ordinary armor with
  the same DR. Broken pieces get no extra penalty from the mod (they did in 1.2.0-1.3.0): the engine itself counts a
  hit on a broken piece as a hit without any armor, 2.5-3 times stronger than usual.
- **Share of health** (`BandExtraHP`; only feral ghouls in 1.3.0, everyone who hits up close since 1.4.0): a hit
  also takes a share of the player's max health that armor doesn't reduce. It grows with the attack's damage:
  0.08-0.44 for base-game creatures (ghouls 0.25-0.60), 0.10-0.27 for DLC creatures, 0.10-0.27 for melee weapons;
  enemies that already kill in 2-4 seconds without it (Mirelurk Queen, assaultrons, a Behemoth with a hydrant) get
  none. The formula damage and the share are combined as a root of the sum of squares: at high levels the share
  decides, at low levels, where the enemy hits hard anyway, it adds next to nothing. The weakest shooters (eyebots,
  protectrons, synth lasers, slow single shots) get a small share too.
- **Power attacks** are multiplied by the engine before armor (humans x1.5, deathclaws x2, `RACE ATKD`), which on top
  of the share would be a one-shot. A separate perk entry with the `IsPowerAttacking` condition multiplies them by 0.7.
- **Melee weapons of NPCs** are multiplied by `1 + 0.1 * Strength` and by the variant's `crDamage*` perk: about x1.7
  for strong raiders, x0.7 for the weakest ones. So every melee band comes in two versions: attackers with Strength 3+
  and super mutants, and everybody else (`STRENGTH_MULT` in `tools/bands.py`).
- **Bloatfly and bloodbug poison** (1.3.0): every hit adds a poisoning of 50% of max
  health over 5 s (x Threat level, x the share that gets through poison resistance by the engine formula).
  The engine applies it smoothly: eight copies of the vanilla `crPoisonEffect` (1 HP/s x 5 s, so poisonings
  stack), strength set by an EP 41 "Mod Incoming Spell Magnitude" entry on the hidden perk. The vanilla
  poison stays.
- **Weapon radiation** (1.4.1): the radiation of the gamma gun (100-150 rads) and the radium rifle (50) is an
  enchantment (`DamageRadiationGammaGun`), not weapon damage, so the damage bands do not see it. In game it is
  `magnitude x coef(magnitude, RadResistExposure) x PARadResistMult`, and an intact suit of power armor left 0.4% of
  health per shot. An EP 41 entry on the effect's `GammaGunKeyword` brings a gamma gun shot to about 10% of max
  health in rads in any armor. Water, storms, food and radioactive places are not affected; the Hazmat Suit still
  blocks almost all of it.
- **Flamers** (1.4.1): a flame hit took 2% of health in power armor; now about 6%.
- **Mirelurk hatchlings** (1.3.0) are radroaches with the vanilla perk `crMirelurkSpawnDamage50` (attack
  damage x5), so on top of the mod's roach multiplier a bite took half your health. The plugin overrides that
  perk: the x5 applies only when the target is not the player (companions and settlers are bitten as in
  vanilla).
- **Enemy health.** The engine gives an NPC health = race health + the NPC record's health +
  `fNPCHealthLevelBonus` (5) x (level - 1) (found in `Fallout4.exe` 1.10.163, function `0x1405BADF0`; confirmed
  in game: a level 68 survivalist raider has 40 + 350 + 5 x 67 = 725). Enemy variants are fixed-level
  records and only the top variant scales with the player, so above that level health grows only by this
  bonus. Every 3 s the script finds hostile actors around the player (`FindAllReferencesWithKeyword`, one
  search per `ActorType*` keyword - a FormList of keywords finds nothing) and lowers the max health of
  those above the cap by the bonus of the levels above it (`ModValue`), storing the amount on the actor in
  `NSL_HealthCapApplied`, so changing the cap or disabling the mod gives it back. Disabled and not yet
  loaded actors (ambushes) are skipped until they appear: their health is not calculated yet.
- The engine behaviour this relies on was measured in game with a test plugin (`TEST.md`): Survival is x2
  before armor (the vanilla `HC_DamageMultPerk`) and x2 after; the perk entry point multiplies bullets
  before armor and energy damage after it (the energy damage bug); creature damage is weapon damage plus
  `UnarmedDamage`.

## Requirements

- None beyond the base game. The plugin's only master is `Fallout4.esm`; no DLC required. The only vanilla
  record it overrides is the perk `crMirelurkSpawnDamage50` (Mirelurk hatchlings).
- Optional: Mod Configuration Menu (needs F4SE) for the Threat level slider; without it the level is 5
  (`set NSL_ThreatLevel to N` in the console) and the health cap is 50 (`set NSL_HealthLevelCap to N`).
- Optional: Garden of Eden Papyrus Script Extender, only for the debug log (`set NSL_Debug to 1`).

Tested on game version 1.10.163 (pre-Next-Gen).

## Building

See [README.ru.md](README.ru.md#сборка). Everything is generated from the game files: `tools/scan_weapons.py`
and `tools/bands.py` (damage bands), `tools/gen_esp.py` (the ESP), `tools/gen_mcm.py` (MCM config and
translations), PapyrusCompiler (the script), `tools/deploy.py` (into the game), `tools/gen_cover.py` and
`tools/gen_banner.py` (Nexus images). `tools/sim.py` checks the script's math.

## License

The Unlicense - public domain. Made with Claude Code.
