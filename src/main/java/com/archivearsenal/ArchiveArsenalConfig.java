package com.archivearsenal;

import net.runelite.client.config.Config;
import net.runelite.client.config.ConfigGroup;
import net.runelite.client.config.ConfigItem;
import net.runelite.client.config.ConfigSection;

@ConfigGroup(ArchiveArsenalConfig.GROUP)
public interface ArchiveArsenalConfig extends Config
{
	String GROUP = "archivearsenal";

	// ------------------------------------------------------------------ scythe

	@ConfigSection(
		name = "Scythe of vitur",
		description = "Skins themed on the bosses of The Fractured Archive",
		position = 0
	)
	String scytheSection = "scythe";

	@ConfigItem(
		keyName = "skin",
		name = "Skin",
		description = "Which boss of The Fractured Archive the scythe is themed on, or None to leave it as it is",
		position = 1,
		section = scytheSection
	)
	default Skin skin()
	{
		return Skin.OCELLUS;
	}

	@ConfigItem(
		keyName = "customIcon",
		name = "Item icon",
		description = "Shows the skin's icon for the scythe in the inventory, bank and worn equipment",
		position = 2,
		section = scytheSection
	)
	default boolean customIcon()
	{
		return true;
	}

	// ------------------------------------------------------------------ scythe effects

	@ConfigSection(
		name = "Scythe effects",
		description = "The skinned scythe's idle effects, motes and swing effect",
		position = 10
	)
	String scytheEffectsSection = "scytheEffects";

	@ConfigItem(
		keyName = "animateScythe",
		name = "Animate idle effects",
		description = "Plays the skin's idle effect: the void aura, flames, drips, smoke, lightning and so on",
		position = 11,
		section = scytheEffectsSection
	)
	default boolean animateScythe()
	{
		return true;
	}

	@ConfigItem(
		keyName = "motes",
		name = "Blade motes",
		description = "Small particles drift off the blade: void-light, embers, drips, souls, smoke or sparks",
		position = 12,
		section = scytheEffectsSection
	)
	default boolean motes()
	{
		return true;
	}

	@ConfigItem(
		keyName = "voidRip",
		name = "Swing effect",
		description = "What the blade leaves in the air when it swings: a void rip, elemental spells, jelly, wisps, cannon smoke or lightning",
		position = 13,
		section = scytheEffectsSection
	)
	default boolean voidRip()
	{
		return true;
	}

	@ConfigItem(
		keyName = "recolourTrail",
		name = "Recolour swing trail",
		description = "Tints the scythe's own swing trail to match the skin",
		position = 14,
		section = scytheEffectsSection
	)
	default boolean recolourTrail()
	{
		return true;
	}

	// ------------------------------------------------------------------ troubleshooting

	@ConfigSection(
		name = "Troubleshooting",
		description = "Settings for fixing display problems",
		position = 90,
		closedByDefault = true
	)
	String troubleshooting = "troubleshooting";

	@ConfigItem(
		keyName = "flipFaces",
		name = "Flip faces",
		description = "Turn this on if the weapon looks inside-out or see-through",
		position = 91,
		section = troubleshooting
	)
	default boolean flipFaces()
	{
		return false;
	}

	@ConfigItem(
		keyName = "compatibilityMode",
		name = "Compatibility mode",
		description = "Turn this on if the weapon does not appear at all. Slower, and effects stop animating",
		position = 92,
		section = troubleshooting
	)
	default boolean compatibilityMode()
	{
		return false;
	}
}
