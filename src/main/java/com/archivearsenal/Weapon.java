package com.archivearsenal;

import java.util.Set;

/**
 * The weapons Archive Arsenal can reskin, with the items that count as each and how each moves.
 */
enum Weapon
{
	// Scythe of vitur and its holy, sanguine and uncharged variants.
	SCYTHE(Set.of(22486, 22325, 25736, 25739), WeaponMotion.SCYTHE);

	private final Set<Integer> itemIds;
	private final WeaponMotion motion;

	Weapon(Set<Integer> itemIds, WeaponMotion motion)
	{
		this.itemIds = itemIds;
		this.motion = motion;
	}

	Set<Integer> getItemIds()
	{
		return itemIds;
	}

	WeaponMotion getMotion()
	{
		return motion;
	}

	/**
	 * @return the weapon this item is, or null if Archive Arsenal doesn't skin it
	 */
	static Weapon forItem(int itemId)
	{
		for (Weapon weapon : values())
		{
			if (weapon.itemIds.contains(itemId))
			{
				return weapon;
			}
		}

		return null;
	}
}
