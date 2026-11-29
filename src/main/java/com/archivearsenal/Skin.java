package com.archivearsenal;

/**
 * The scythe skins, one per boss of The Fractured Archive, or none to leave the scythe as it is.
 */
public enum Skin
{
	NONE("None", null, null),
	OCELLUS("Ocellus", "ocellus", SwingStyle.RIP),
	DAGONHAI("The Dagon'hai", "dagonhai", SwingStyle.SPELLS),
	DREADNOTH("Dreadnoth the Jellied", "dreadnoth", SwingStyle.JELLY),
	MOIA("Moia", "moia", SwingStyle.WISPS),
	BORK("Bork and the Smorks", "bork", SwingStyle.SMOKE),
	EZEKIEL("Ezekiel", "ezekiel", SwingStyle.LIGHTNING);

	private final String displayName;
	private final String id;
	private final SwingStyle swing;

	Skin(String displayName, String id, SwingStyle swing)
	{
		this.displayName = displayName;
		this.id = id;
		this.swing = swing;
	}

	/**
	 * @return the bundled model, or null when the scythe is left as it is
	 */
	String getModelResource()
	{
		return id == null ? null : "skins/" + id + ".json";
	}

	/**
	 * @return the bundled item icon, or null when the scythe is left as it is
	 */
	String getIconResource()
	{
		return id == null ? null : "skins/" + id + "_icon.png";
	}

	/**
	 * @return what the skin leaves in the air when it swings, or null for none
	 */
	SwingStyle getSwing()
	{
		return swing;
	}

	@Override
	public String toString()
	{
		return displayName;
	}
}
