package com.archivearsenal;

import java.util.Random;
import net.runelite.api.Client;
import net.runelite.api.Model;

/**
 * Small motes of void-light that lift off the blade, swell, then shrink away.
 * They live in world space, so they are left behind when the blade moves on.
 */
final class MoteEffect
{
	private static final int COUNT = 16;
	private static final int VERTICES_PER_MOTE = 6;
	private static final double BASE_SIZE = 2.3;

	private final Client client;
	private final FollowerObject object;
	private final Random random = new Random();

	private MeshTemplate template;
	private double rise = 0.62;

	// World position: scene-local x, absolute height (down is positive), scene-local y.
	private final double[] x = new double[COUNT];
	private final double[] height = new double[COUNT];
	private final double[] y = new double[COUNT];
	private final int[] age = new int[COUNT];
	private final int[] life = new int[COUNT];
	private final double[] size = new double[COUNT];
	private final double[] phase = new double[COUNT];

	private final float[] vx = new float[COUNT * VERTICES_PER_MOTE];
	private final float[] vy = new float[COUNT * VERTICES_PER_MOTE];
	private final float[] vz = new float[COUNT * VERTICES_PER_MOTE];

	MoteEffect(Client client)
	{
		this.client = client;
		this.object = new FollowerObject(client);
	}

	/**
	 * @param colours packed Jagex HSL colours, used in turn
	 * @param risePerTick how far motes climb per client tick; negative values fall
	 */
	boolean prepare(boolean flipFaces, boolean compatibilityMode, int[] colours, double risePerTick)
	{
		rise = risePerTick;

		if (template != null)
		{
			return true;
		}

		// Each mote is a tiny octahedron: +x, -x, up, down, +z, -z.
		int[] colourSet = colours;
		int[][] faces = new int[COUNT * 8][];
		short[] faceColours = new short[faces.length];
		byte[] transparency = new byte[faces.length];
		int face = 0;

		for (int mote = 0; mote < COUNT; mote++)
		{
			int base = mote * VERTICES_PER_MOTE;

			for (int sx = 0; sx < 2; sx++)
			{
				for (int su = 0; su < 2; su++)
				{
					for (int sz = 0; sz < 2; sz++)
					{
						boolean even = (sx + su + sz) % 2 == 0;
						int a = base + sx;
						int b = base + 2 + su;
						int c = base + 4 + sz;
						faces[face] = even ? new int[]{a, b, c} : new int[]{a, c, b};
						faceColours[face] = (short) colourSet[mote % colourSet.length];
						face++;
					}
				}
			}
		}

		template = MeshTemplate.create(client, COUNT * VERTICES_PER_MOTE, faces, faceColours, transparency, flipFaces, compatibilityMode);
		return template != null;
	}

	void spawn(double worldX, double worldHeight, double worldY, int lifeTicks)
	{
		for (int i = 0; i < COUNT; i++)
		{
			if (life[i] == 0)
			{
				x[i] = worldX;
				height[i] = worldHeight;
				y[i] = worldY;
				age[i] = 0;
				life[i] = lifeTicks;
				size[i] = BASE_SIZE * (0.7 + 0.55 * random.nextDouble());
				phase[i] = random.nextDouble() * Math.PI * 2;
				return;
			}
		}
	}

	/**
	 * Advances every mote by one client tick and redraws them.
	 *
	 * @param originX      the player's scene-local x
	 * @param originHeight the ground height under the player
	 * @param originY      the player's scene-local y
	 */
	void tick(double originX, double originHeight, double originY)
	{
		boolean any = false;

		for (int i = 0; i < COUNT; i++)
		{
			double cx = 0;
			double cy = 0;
			double cz = 0;
			double radius = 0;

			if (life[i] > 0)
			{
				age[i]++;

				if (age[i] >= life[i] || Math.abs(x[i] - originX) > 1024 || Math.abs(y[i] - originY) > 1024)
				{
					life[i] = 0;
				}
				else
				{
					any = true;
					double progress = age[i] / (double) life[i];
					height[i] -= rise;
					x[i] += Math.sin(phase[i] + age[i] * 0.11) * 0.22;
					y[i] += Math.cos(phase[i] * 1.7 + age[i] * 0.09) * 0.22;

					radius = size[i] * Math.pow(Math.sin(Math.PI * progress), 0.7);
					cx = x[i] - originX;
					cy = height[i] - originHeight;
					cz = y[i] - originY;
				}
			}

			int v = i * VERTICES_PER_MOTE;
			set(v, cx + radius, cy, cz);
			set(v + 1, cx - radius, cy, cz);
			set(v + 2, cx, cy - radius, cz);
			set(v + 3, cx, cy + radius, cz);
			set(v + 4, cx, cy, cz + radius);
			set(v + 5, cx, cy, cz - radius);
		}

		if (!any || template == null)
		{
			object.despawn();
			return;
		}

		Model model = template.build(vx, vy, vz);

		if (model == null)
		{
			return;
		}

		if (object.exists())
		{
			object.setModel(model);
		}
		else
		{
			object.spawn(model);
		}

		object.follow(null, false);
	}

	private void set(int index, double px, double py, double pz)
	{
		vx[index] = (float) px;
		vy[index] = (float) py;
		vz[index] = (float) pz;
	}

	void clear()
	{
		java.util.Arrays.fill(life, 0);
		object.despawn();
	}

	void reset()
	{
		clear();
		template = null;
	}
}
