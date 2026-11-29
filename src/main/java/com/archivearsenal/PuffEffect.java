package com.archivearsenal;

import java.util.Random;
import net.runelite.api.Client;
import net.runelite.api.Model;

/**
 * Cannon smoke for a swing: chunky low-poly puffs thrown off the blade that swell, rise and
 * thin away, with a short flash of fire as each swing starts. Puffs live in world space, so
 * the blade leaves them behind.
 */
final class PuffEffect
{
	private static final int SMOKE_COUNT = 18;
	private static final int FLASH_COUNT = 3;
	private static final int COUNT = SMOKE_COUNT + FLASH_COUNT;
	private static final int VERTICES_PER_PUFF = 10;
	private static final int FACES_PER_PUFF = 32;
	private static final double MIN_MOVE = 6.0;
	private static final int NEW_SWING_GAP = 12;

	// a puff: top, upper ring of 4, lower ring of 4 (turned 45 degrees), bottom
	private static final double[][] SHAPE = new double[VERTICES_PER_PUFF][];

	static
	{
		SHAPE[0] = new double[]{0, -1.0, 0};

		for (int k = 0; k < 4; k++)
		{
			double a = Math.PI / 2 * k;
			SHAPE[1 + k] = new double[]{0.85 * Math.cos(a), -0.42, 0.85 * Math.sin(a)};
			double b = a + Math.PI / 4;
			SHAPE[5 + k] = new double[]{1.0 * Math.cos(b), 0.3, 1.0 * Math.sin(b)};
		}

		SHAPE[9] = new double[]{0, 0.8, 0};
	}

	private final Client client;
	private final FollowerObject object;
	private final Random random = new Random();

	private MeshTemplate template;

	private final double[] x = new double[COUNT];
	private final double[] height = new double[COUNT];
	private final double[] y = new double[COUNT];
	private final double[] vx = new double[COUNT];
	private final double[] vy = new double[COUNT];
	private final int[] age = new int[COUNT];
	private final int[] life = new int[COUNT];
	private final double[] size = new double[COUNT];
	private final double[] turn = new double[COUNT];

	private final float[] px = new float[COUNT * VERTICES_PER_PUFF];
	private final float[] py = new float[COUNT * VERTICES_PER_PUFF];
	private final float[] pz = new float[COUNT * VERTICES_PER_PUFF];

	private final double[] last = new double[3];
	private boolean hasLast;
	private int sinceSample;

	PuffEffect(Client client)
	{
		this.client = client;
		this.object = new FollowerObject(client);
	}

	/**
	 * @param colours packed Jagex HSL colours: light smoke, flash, dark smoke
	 */
	boolean prepare(boolean flipFaces, boolean compatibilityMode, int[] colours)
	{
		if (template != null)
		{
			return true;
		}

		int[][] faces = new int[COUNT * FACES_PER_PUFF][];
		short[] faceColours = new short[faces.length];
		byte[] transparency = new byte[faces.length];
		int face = 0;

		for (int puff = 0; puff < COUNT; puff++)
		{
			int v = puff * VERTICES_PER_PUFF;
			boolean flash = puff >= SMOKE_COUNT;
			int[][] triangles = new int[16][];
			int t = 0;

			for (int k = 0; k < 4; k++)
			{
				int k1 = (k + 1) % 4;
				triangles[t++] = new int[]{v, v + 1 + k1, v + 1 + k};
				triangles[t++] = new int[]{v + 1 + k, v + 1 + k1, v + 5 + k};
				triangles[t++] = new int[]{v + 1 + k1, v + 5 + k1, v + 5 + k};
				triangles[t++] = new int[]{v + 9, v + 5 + k, v + 5 + k1};
			}

			for (int i = 0; i < triangles.length; i++)
			{
				int[] tri = triangles[i];
				// the top half catches the light, the underside is sootier
				boolean top = i % 4 < 2;
				short colour = (short) (flash ? colours[1] : top ? colours[0] : colours[2]);
				byte alpha = (byte) (flash ? 40 : top ? 140 : 120);

				// two-sided, so it never matters which way round the game takes them
				faces[face] = tri;
				faceColours[face] = colour;
				transparency[face] = alpha;
				face++;
				faces[face] = new int[]{tri[0], tri[2], tri[1]};
				faceColours[face] = colour;
				transparency[face] = alpha;
				face++;
			}
		}

		template = MeshTemplate.create(client, COUNT * VERTICES_PER_PUFF, faces, faceColours, transparency, flipFaces, compatibilityMode);
		return template != null;
	}

	/**
	 * Records where the blade is now, throwing off smoke if it is moving.
	 */
	void sample(double[] innerPoint, double[] outerPoint)
	{
		boolean newSwing = !hasLast || sinceSample > NEW_SWING_GAP;
		double moved = hasLast ? Math.sqrt(sq(outerPoint[0] - last[0]) + sq(outerPoint[1] - last[1]) + sq(outerPoint[2] - last[2])) : 0;
		System.arraycopy(outerPoint, 0, last, 0, 3);
		hasLast = true;
		sinceSample = 0;

		if (newSwing)
		{
			spawn(SMOKE_COUNT, COUNT, outerPoint, 0.0, 8, 16.0);
			return;
		}

		if (moved < MIN_MOVE)
		{
			return;
		}

		// somewhere along the outer half of the blade
		double f = 0.5 + 0.5 * random.nextDouble();
		double[] at = {
			innerPoint[0] + (outerPoint[0] - innerPoint[0]) * f,
			innerPoint[1] + (outerPoint[1] - innerPoint[1]) * f,
			innerPoint[2] + (outerPoint[2] - innerPoint[2]) * f};
		spawn(0, SMOKE_COUNT, at, 0.25, 45 + random.nextInt(25), 22 + 10 * random.nextDouble());
	}

	private void spawn(int from, int to, double[] at, double spread, int lifeTicks, double puffSize)
	{
		int slot = -1;
		int oldest = -1;

		for (int i = from; i < to; i++)
		{
			if (life[i] == 0)
			{
				slot = i;
				break;
			}

			if (oldest < 0 || age[i] - life[i] > age[oldest] - life[oldest])
			{
				oldest = i;
			}
		}

		if (slot < 0)
		{
			slot = oldest;
		}

		x[slot] = at[0];
		height[slot] = at[1];
		y[slot] = at[2];
		double a = random.nextDouble() * Math.PI * 2;
		vx[slot] = Math.cos(a) * spread;
		vy[slot] = Math.sin(a) * spread;
		age[slot] = 0;
		life[slot] = lifeTicks;
		size[slot] = puffSize;
		turn[slot] = random.nextDouble() * Math.PI;
	}

	/**
	 * Advances every puff by one client tick and redraws them.
	 */
	void tick(double originX, double originHeight, double originY)
	{
		sinceSample++;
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
					double p = age[i] / (double) life[i];

					if (i >= SMOKE_COUNT)
					{
						// the flash: big at once, then gone
						radius = size[i] * (1 - p);
					}
					else
					{
						height[i] -= 0.55 * (1 - p);
						x[i] += vx[i] * (1 - p);
						y[i] += vy[i] * (1 - p);
						radius = size[i] * (0.35 + 0.65 * Math.sqrt(p)) * Math.min(1.0, (1 - p) * 4);
					}

					cx = x[i] - originX;
					cy = height[i] - originHeight;
					cz = y[i] - originY;
				}
			}

			double c = Math.cos(turn[i]);
			double s = Math.sin(turn[i]);
			int v = i * VERTICES_PER_PUFF;

			for (int k = 0; k < VERTICES_PER_PUFF; k++)
			{
				double[] q = SHAPE[k];
				px[v + k] = (float) (cx + (q[0] * c - q[2] * s) * radius);
				py[v + k] = (float) (cy + q[1] * radius);
				pz[v + k] = (float) (cz + (q[0] * s + q[2] * c) * radius);
			}
		}

		if (!any || template == null)
		{
			object.despawn();
			return;
		}

		Model model = template.build(px, py, pz);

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

	private static double sq(double v)
	{
		return v * v;
	}

	void clear()
	{
		java.util.Arrays.fill(life, 0);
		hasLast = false;
		object.despawn();
	}

	void reset()
	{
		clear();
		template = null;
	}
}
