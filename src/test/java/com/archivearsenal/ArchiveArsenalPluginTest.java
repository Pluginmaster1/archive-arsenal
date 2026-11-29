package com.archivearsenal;

import net.runelite.client.RuneLite;
import net.runelite.client.externalplugins.ExternalPluginManager;

public class ArchiveArsenalPluginTest
{
	public static void main(String[] args) throws Exception
	{
		ExternalPluginManager.loadBuiltin(ArchiveArsenalPlugin.class);
		RuneLite.main(args);
	}
}
