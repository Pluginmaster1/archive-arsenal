package com.archivearsenal;

import net.runelite.api.Client;
import net.runelite.api.Model;

/**
 * The Dagon'hai's swing: elemental spells thrown off the blade. A fire, water, earth and air
 * bolt leave the tip in turn and fly on along the swing, each a chunky orb with a tail of
 * smaller ones behind it, in the manner of the game's strike and bolt spells.
 */
final class SpellEffect
{
	private static final int ELEMENTS = 4;
	private static final int COUNT = ELEMENTS * 2;
	private static final int ORBS = 3;
	private static final int VERTICES_PER_ORB = 6;
	private static final int VERTICES_PER_SPELL = ORBS * VERTICES_PER_ORB;
	private static final int LIFE = 40;
	private static final int CAST_INTERVAL = 3;
	private static final double MIN_MOVE = 8.0;
	private static final double CORE_SIZE = 17.0;
	private static final double[] ORB_SCALE = {1.0, 0.66, 0.4};
	private static final double[] ORB_LAG = {0.0, 13.0, 23.0};
	// which of the skin's swing colours each element uses: fire, water, earth, air
	private static final int[] ELEMENT_COLOUR = {1, 3, 4, 5};

	private final Client client;
	private final FollowerObject object;

	private MeshTemplate template;

	private final double[] x = new double[COUNT];
	private final double[] height = new double[COUNT];
	private final double[] y = new double[COUNT];
	private final double[] vx = new double[COUNT];
	private final double[] vh = new double[COUNT];
	private final double[] vy = new double[COUNT];
	private final int[] age = new int[COUNT];
	private final int[] life = new int[COUNT];

	private final float[] px = new float[COUNT * VERTICES_PER_SPELL];
	private final float[] py = new float[COUNT * VERTICES_PER_SPELL];
	private final float[] pz = new float[COUNT * VERTICES_PER_SPELL];

	private final double[] last = new double[3];
	private boolean hasLast;
	private int samples;
	private int element;

	SpellEffect(Client client)
	{
		this.client = client;
		this.object = new FollowerObject(client);
	}

	/**
	 * @param colours packed Jagex HSL colours; fire, water, earth and air are entries 1, 3, 4 and 5
	 */
	boolean prepare(boolean flipFaces, boolean compatibilityMode, int[] colours)
	{
		if (template != null)
		{
			return true;
		}

		int[][] faces = new int[COUNT * ORBS * 8][];
		short[] faceColours = new short[faces.length];
		byte[] transparency = new byte[faces.length];
		int face = 0;

		for (int spell = 0; spell < COUNT; spell++)
		{
			int index = ELEMENT_COLOUR[spell % ELEMENTS];
			short colour = (short) colours[Math.min(index, colours.length - 1)];

			for (int orb = 0; orb < ORBS; orb++)
			{
				int base = spell * VERTICES_PER_SPELL + orb * VERTICES_PER_ORB;

				// an octahedron: +x, -x, up, down, +z, -z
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
							faceColours[face] = colour;
							// the tail thins out behind the bolt
							transparency[face] = (byte) (orb == 0 ? 0 : orb == 1 ? 70 : 130);
							face++;
						}
					}
				}
			}
		}

		template = MeshTemplate.create(client, COUNT * VERTICES_PER_SPELL, faces, faceColours, transparency, flipFaces, compatibilityMode);
		return template != null;
	}

	/**
	 * Records where the blade is now, casting the next element off its tip if it is moving.
	 */
	void sample(double[] innerPoint, double[] outerPoint)
	{
		double dx = hasLast ? outerPoint[0] - last[0] : 0;
		double dh = hasLast ? outerPoint[1] - last[1] : 0;
		double dy = hasLast ? outerPoint[2] - last[2] : 0;
		System.arraycopy(outerPoint, 0, last, 0, 3);
		boolean had = hasLast;
		hasLast = true;

		double moved = Math.sqrt(dx * dx + dh * dh + dy * dy);

		if (!had || moved < MIN_MOVE || moved > 400 || ++samples % CAST_INTERVAL != 0)
		{
			return;
		}

		// the two slots for this element: take a free one, else the older
		int slot = element;
		int other = element + ELEMENTS;

		if (life[slot] > 0 && (life[other] == 0 || age[other] > age[slot]))
		{
			slot = other;
		}

		element = (element + 1) % ELEMENTS;

		// carried on by the swing: the tip's speed per client tick, eased down
		double speed = 0.3;
		x[slot] = outerPoint[0];
		height[slot] = outerPoint[1];
		y[slot] = outerPoint[2];
		vx[slot] = dx * speed;
		vh[slot] = dh * speed;
		vy[slot] = dy * speed;
		age[slot] = 0;
		life[slot] = LIFE;
	}

	/**
	 * Advances every spell by one client tick and redraws them.
	 */
	void tick(double originX, double originHeight, double originY)
	{
		boolean any = false;

		for (int i = 0; i < COUNT; i++)
		{
			boolean alive = false;
			double size = 0;

			if (life[i] > 0)
			{
				age[i]++;

				if (age[i] >= life[i] || Math.abs(x[i] - originX) > 1024 || Math.abs(y[i] - originY) > 1024)
				{
					life[i] = 0;
				}
				else
				{
					alive = true;
					any = true;
					x[i] += vx[i];
					height[i] += vh[i];
					y[i] += vy[i];
					vx[i] *= 0.95;
					vh[i] *= 0.95;
					vy[i] *= 0.95;
					double p = age[i] / (double) life[i];
					// swells as it is cast, bursts a little, then gone
					size = CORE_SIZE * Math.min(1.0, age[i] / 3.0) * Math.min(1.0, (1 - p) * 3.5) * (1 + 0.12 * Math.sin(age[i] * 0.9));
				}
			}

			double speed = Math.sqrt(vx[i] * vx[i] + vh[i] * vh[i] + vy[i] * vy[i]);
			double ux = speed > 1e-6 ? vx[i] / speed : 0;
			double uh = speed > 1e-6 ? vh[i] / speed : 0;
			double uy = speed > 1e-6 ? vy[i] / speed : 0;

			for (int orb = 0; orb < ORBS; orb++)
			{
				double r = alive ? size * ORB_SCALE[orb] : 0;
				double lag = alive ? ORB_LAG[orb] * Math.min(1.0, speed / 2.0 + 0.35) : 0;
				double cx = alive ? x[i] - ux * lag - originX : 0;
				double cy = alive ? height[i] - uh * lag - originHeight : 0;
				double cz = alive ? y[i] - uy * lag - originY : 0;
				int v = i * VERTICES_PER_SPELL + orb * VERTICES_PER_ORB;
				set(v, cx + r, cy, cz);
				set(v + 1, cx - r, cy, cz);
				set(v + 2, cx, cy - r, cz);
				set(v + 3, cx, cy + r, cz);
				set(v + 4, cx, cy, cz + r);
				set(v + 5, cx, cy, cz - r);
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

	private void set(int index, double sx, double sy, double sz)
	{
		px[index] = (float) sx;
		py[index] = (float) sy;
		pz[index] = (float) sz;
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
