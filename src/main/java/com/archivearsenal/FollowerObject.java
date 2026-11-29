/*
 * The slope correction in this file is adapted from the Art of War plugin
 * (https://github.com/senpir/art-of-war), Copyright (c) 2026, senpir,
 * used under the BSD 2-Clause License. See LICENSE.
 */
package com.archivearsenal;

import net.runelite.api.Client;
import net.runelite.api.Model;
import net.runelite.api.Perspective;
import net.runelite.api.Player;
import net.runelite.api.RuneLiteObject;
import net.runelite.api.coords.LocalPoint;

/**
 * A client-side object that is kept on the local player's position.
 */
final class FollowerObject
{
	private static final int FULL_ROTATION = 2048;
	private static final int RENDER_RADIUS = 255;
	private static final int SLOPE_SAMPLE_DISTANCE = 64;
	private static final int HILL_CORRECTION_DEADZONE = 24;
	private static final int TERRAIN_DISCONTINUITY_THRESHOLD = 128;
	private static final double HILL_CORRECTION_SCALE = 0.22;

	private final Client client;
	private RuneLiteObject object;

	FollowerObject(Client client)
	{
		this.client = client;
	}

	boolean exists()
	{
		return object != null;
	}

	/**
	 * @return the object if it is in the scene and showing, otherwise null
	 */
	RuneLiteObject getVisibleObject()
	{
		return object != null && object.isActive() ? object : null;
	}

	void spawn(Model model)
	{
		if (model == null || client.getLocalPlayer() == null)
		{
			return;
		}

		despawn();

		object = client.createRuneLiteObject();
		object.setModel(model);
		object.setRadius(RENDER_RADIUS);
		object.setActive(true);
	}

	void setModel(Model model)
	{
		if (object != null && model != null)
		{
			object.setModel(model);
		}
	}

	void setVisible(boolean visible)
	{
		if (object != null && object.isActive() != visible)
		{
			object.setActive(visible);
		}
	}

	/**
	 * Moves the object onto the player.
	 *
	 * @param yawDegrees    extra rotation on top of the player's facing, or null to leave the
	 *                      object unrotated (for meshes already built in world orientation)
	 * @param correctSlopes lower the object slightly on slopes, as the game does for players
	 */
	void follow(Double yawDegrees, boolean correctSlopes)
	{
		if (object == null)
		{
			return;
		}

		Player player = client.getLocalPlayer();

		if (player == null)
		{
			return;
		}

		LocalPoint location = player.getLocalLocation();

		if (location == null)
		{
			return;
		}

		int plane = client.getPlane();
		object.setLocation(location, plane);

		if (correctSlopes)
		{
			object.setZ(object.getZ() - hillCorrection(location, plane));
		}

		int orientation = 0;

		if (yawDegrees != null)
		{
			int yawUnits = (int) Math.round(yawDegrees * FULL_ROTATION / 360.0);
			orientation = ((player.getCurrentOrientation() + yawUnits) % FULL_ROTATION + FULL_ROTATION) % FULL_ROTATION;
		}

		object.setOrientation(orientation);
		object.setRadius(RENDER_RADIUS);
	}

	private int hillCorrection(LocalPoint location, int plane)
	{
		int center = Perspective.getTileHeight(client, location, plane);
		int east = Perspective.getTileHeight(client, location.dx(SLOPE_SAMPLE_DISTANCE), plane);
		int west = Perspective.getTileHeight(client, location.dx(-SLOPE_SAMPLE_DISTANCE), plane);
		int north = Perspective.getTileHeight(client, location.dy(SLOPE_SAMPLE_DISTANCE), plane);
		int south = Perspective.getTileHeight(client, location.dy(-SLOPE_SAMPLE_DISTANCE), plane);

		int curvatureX = Math.abs((east + west) - (center * 2));
		int curvatureY = Math.abs((north + south) - (center * 2));

		if (curvatureX > TERRAIN_DISCONTINUITY_THRESHOLD || curvatureY > TERRAIN_DISCONTINUITY_THRESHOLD)
		{
			return 0;
		}

		double steepness = Math.hypot(east - west, north - south);

		return steepness > HILL_CORRECTION_DEADZONE ? (int) Math.round(steepness * HILL_CORRECTION_SCALE) : 0;
	}

	void despawn()
	{
		if (object != null)
		{
			object.setActive(false);
			object = null;
		}
	}
}
