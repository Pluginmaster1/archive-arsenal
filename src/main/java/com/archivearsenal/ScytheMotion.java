/*
 * The motion tracks in this file are taken from the Art of War plugin
 * (https://github.com/senpir/art-of-war), Copyright (c) 2026, senpir,
 * used under the BSD 2-Clause License. See LICENSE.
 */
package com.archivearsenal;

/**
 * Where the scythe sits for each frame of the player's animations.
 * Every row is {side, forward, height, yaw, pitch, roll}: an offset from the player in
 * model units, then rotations in degrees.
 */
final class ScytheMotion
{
	static final int SIDE = 0;
	static final int FORWARD = 1;
	static final int HEIGHT = 2;
	static final int YAW = 3;
	static final int PITCH = 4;
	static final int ROLL = 5;

	static final int IDLE_ANIMATION = 8057;
	static final int WALK_ANIMATION = 819;
	static final int RUN_ANIMATION = 824;
	static final int ATTACK_ANIMATION = 8056;
	static final int DEFEND_ANIMATION = 435;

	private ScytheMotion()
	{
	}

	static final int[][] IDLE =
		{
			{-11, -97, -108, 0, -79, 0},
			{-11, -97, -107, 0, -79, 0},
			{-11, -97, -108, 0, -79, -1},
			{-10, -97, -107, 0, -79, -3},
			{-11, -97, -108, 0, -79, -1},
			{-11, -97, -107, 0, -79, 0},
			{-11, -97, -109, 0, -79, 0},
			{-11, -97, -108, 0, -79, 0},
			{-11, -97, -108, 0, -79, 0},
			{-11, -97, -108, 0, -79, 0},
			{-11, -97, -109, 0, -79, 0}
		};

	static final int[][] WALK =
		{
			{3, 45, -29, 12, 20, 0},
			{-3, 13, -22, 4, 5, 0},
			{-2, -11, -25, -3, -7, -1},
			{1, -40, -27, -9, -21, 1},
			{2, -60, -33, -15, -31, 4},
			{-1, -41, -28, -9, -21, 2},
			{-4, -12, -23, -3, -7, 1},
			{-1, 11, -21, 5, 4, 0}
		};

	static final int[][] RUN =
		{
			{4, 35, -47, 12, 23, 0},
			{-1, -50, -32, 4, -19, -3},
			{-2, -111, -68, -2, -55, 0},
			{0, -126, -85, -4, -66, 5},
			{2, -147, -118, -5, -79, 10},
			{1, -118, -71, -7, -56, 5},
			{-2, -76, -45, -2, -33, 0},
			{-4, -14, -27, 4, -1, 0}
		};

	static final int[][] ATTACK =
		{
			{-11, -99, -108, 0, -79, 0},
			{-13, -104, -80, 1, -66, 5},
			{5, -103, -59, -6, -50, 1},
			{-8, -113, -66, 6, -41, 2},
			{-26, -124, -72, 26, -38, 1},
			{-20, -117, -63, 31, -28, -1},
			{-8, -125, -85, 48, -22, -32},
			{-16, -139, -135, 36, -43, -63},
			{-59, -127, -154, 31, -66, -68},
			{-101, -99, -141, 67, -50, -58},
			{-122, -67, -161, 58, -71, -68},
			{-139, -24, -158, 77, -69, -66},
			{0, -148, -130, 41, -35, -57},
			{83, -103, -93, 34, -3, -50},
			{122, -39, -141, 77, 84, -49},
			{115, -64, -134, 82, 83, -52},
			{96, -100, -121, 83, 65, -63},
			{53, -101, -85, 55, 21, -58},
			{18, -112, -75, 31, -23, -46},
			{-5, -122, -95, 13, -64, -37},
			{-19, -113, -85, 19, -64, -22},
			{-48, -108, -86, 24, -77, 9}
		};

	static final int[][] DEFEND =
		{
			{0, -42, -36, 0, -25, -2},
			{-4, -79, -58, -3, -49, 3},
			{2, -103, -96, -6, -71, 4},
			{23, -98, -172, -38, -109, -42},
			{-11, -119, -170, 3, -74, -81},
			{10, -130, -171, 0, -64, -79},
			{10, -130, -171, 0, -64, -79},
			{-14, -121, -169, 0, -80, -79},
			{18, -105, -155, -22, -90, -39},
			{8, -107, -101, -9, -74, 3},
			{-7, -80, -58, -3, -52, 5}
		};

	/**
	 * Interpolates between two rows. Angles take the short way round.
	 */
	static double[] lerp(int[] start, int[] end, double t)
	{
		double[] out = new double[6];

		for (int i = 0; i < 6; i++)
		{
			double difference = end[i] - start[i];

			if (i >= YAW)
			{
				difference = ((difference + 540) % 360 + 360) % 360 - 180;
			}

			out[i] = start[i] + difference * t;
		}

		return out;
	}

	/**
	 * Moves a model-space point to where the game draws it, relative to the player's feet.
	 * This mirrors how the scythe model itself is built and placed: pitch, roll, offset,
	 * then the object's rotation about the vertical axis.
	 *
	 * @param orientation the player's orientation in Jagex angle units (2048 per turn)
	 * @param out         receives {x, y (down), z}
	 */
	static void modelToWorld(double[] transform, int orientation, double px, double py, double pz, double[] out)
	{
		double pitch = Math.toRadians(transform[PITCH]);
		double roll = Math.toRadians(transform[ROLL]);
		double yaw = Math.toRadians(transform[YAW]);

		double y = py * Math.cos(pitch) - pz * Math.sin(pitch);
		double z = py * Math.sin(pitch) + pz * Math.cos(pitch);

		double x = px * Math.cos(roll) - y * Math.sin(roll);
		y = px * Math.sin(roll) + y * Math.cos(roll);

		x += transform[SIDE] * Math.cos(yaw) - transform[FORWARD] * Math.sin(yaw);
		y += transform[HEIGHT];
		z += transform[FORWARD] * Math.cos(yaw) + transform[SIDE] * Math.sin(yaw);

		double angle = (orientation + transform[YAW] * 2048.0 / 360.0) * (Math.PI * 2.0 / 2048.0);
		double sin = Math.sin(angle);
		double cos = Math.cos(angle);

		out[0] = z * sin + x * cos;
		out[1] = y;
		out[2] = z * cos - x * sin;
	}
}
