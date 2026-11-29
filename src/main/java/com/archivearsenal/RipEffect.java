package com.archivearsenal;

import java.util.Random;
import net.runelite.api.Client;
import net.runelite.api.Model;

/**
 * A ribbon left hanging in the air along the blade's path during a swing: Ocellus's void rip,
 * and the other skins' elemental bands, jelly, wisps and lightning. Its shape and motion come
 * from a {@link SwingStyle.Ribbon}. Slices are widest where the blade moved fastest and close
 * up as they age.
 */
final class RipEffect
{
	private static final int ROWS = 14;
	private static final double FULL_STRENGTH_DISTANCE = 20.0;
	private static final double FIN_HEIGHT = 9.0;
	private static final byte AURA_TRANSPARENCY = (byte) 128;

	private final Client client;
	private final FollowerObject object;
	private final Random random = new Random();

	private SwingStyle.Ribbon ribbon;
	private MeshTemplate template;
	private int verticesPerRow;

	// Samples, oldest first. Each is the blade's inner and outer point in world space:
	// scene-local x, absolute height (down is positive), scene-local y.
	private final double[][] inner = new double[ROWS][3];
	private final double[][] outer = new double[ROWS][3];
	private final int[] age = new int[ROWS];
	private final double[] strength = new double[ROWS];
	private int rows;

	private float[] vx;
	private float[] vy;
	private float[] vz;

	RipEffect(Client client)
	{
		this.client = client;
		this.object = new FollowerObject(client);
	}

	/**
	 * @param style   the ribbon's shape and motion
	 * @param colours packed Jagex HSL colours: aura, rim, core, then optionally more rim colours
	 *                that alternate along the ribbon
	 */
	boolean prepare(boolean flipFaces, boolean compatibilityMode, SwingStyle.Ribbon style, int[] colours)
	{
		if (template != null && ribbon == style)
		{
			return true;
		}

		ribbon = style;
		template = null;

		short aura = (short) colours[0];
		short[] rims = new short[Math.max(1, colours.length - 2)];
		rims[0] = (short) colours[1];

		for (int i = 3; i < colours.length; i++)
		{
			rims[i - 2] = (short) colours[i];
		}

		short core = (short) colours[2];
		boolean fin = style.finRole >= 0;
		int across = style.across.length;
		verticesPerRow = across + (fin ? 2 : 0);
		int stripCount = style.strips.length + (fin ? 1 : 0);

		int[][] faces = new int[(ROWS - 1) * stripCount * 4][];
		short[] faceColours = new short[faces.length];
		byte[] transparency = new byte[faces.length];
		int face = 0;

		for (int row = 0; row < ROWS - 1; row++)
		{
			int near = row * verticesPerRow;
			int far = near + verticesPerRow;
			short rim = rims[(row / 2) % rims.length];

			for (int strip = 0; strip < stripCount; strip++)
			{
				boolean isFin = strip == style.strips.length;
				int from = isFin ? across : style.strips[strip][0];
				int to = isFin ? across + 1 : style.strips[strip][1];
				int role = isFin ? style.finRole : style.roles[strip];
				short colour = role == 0 ? aura : role == 1 ? rim : core;

				// all two-sided
				int a = near + from;
				int b = near + to;
				int c = far + to;
				int d = far + from;
				int[][] triangles = {{a, b, c}, {a, c, d}, {c, b, a}, {d, c, a}};

				for (int[] triangle : triangles)
				{
					faces[face] = triangle;
					faceColours[face] = colour;
					transparency[face] = role == 0 ? AURA_TRANSPARENCY : 0;
					face++;
				}
			}
		}

		vx = new float[ROWS * verticesPerRow];
		vy = new float[ROWS * verticesPerRow];
		vz = new float[ROWS * verticesPerRow];
		template = MeshTemplate.create(client, ROWS * verticesPerRow, faces, faceColours, transparency, flipFaces, compatibilityMode);
		return template != null;
	}

	/**
	 * Records where the blade is now.
	 */
	void sample(double[] innerPoint, double[] outerPoint)
	{
		if (rows == ROWS)
		{
			dropOldest();
		}

		System.arraycopy(innerPoint, 0, inner[rows], 0, 3);
		System.arraycopy(outerPoint, 0, outer[rows], 0, 3);
		age[rows] = 0;

		if (rows == 0)
		{
			strength[rows] = 0;
		}
		else
		{
			double dx = outerPoint[0] - outer[rows - 1][0];
			double dy = outerPoint[1] - outer[rows - 1][1];
			double dz = outerPoint[2] - outer[rows - 1][2];
			strength[rows] = Math.min(1.0, Math.sqrt(dx * dx + dy * dy + dz * dz) / FULL_STRENGTH_DISTANCE);
		}

		rows++;
	}

	private void dropOldest()
	{
		for (int i = 1; i < rows; i++)
		{
			System.arraycopy(inner[i], 0, inner[i - 1], 0, 3);
			System.arraycopy(outer[i], 0, outer[i - 1], 0, 3);
			age[i - 1] = age[i];
			strength[i - 1] = strength[i];
		}

		rows--;
	}

	/**
	 * Ages the ribbon by one client tick and redraws it.
	 */
	void tick(double originX, double originHeight, double originY)
	{
		for (int i = 0; i < rows; i++)
		{
			age[i]++;
		}

		int life = ribbon == null ? 0 : ribbon.life;

		while (rows > 0 && (age[0] > life
			|| Math.abs(outer[0][0] - originX) > 1024 || Math.abs(outer[0][2] - originY) > 1024))
		{
			dropOldest();
		}

		if (rows < 2 || template == null)
		{
			object.despawn();
			return;
		}

		int across = ribbon.across.length;

		for (int row = 0; row < ROWS; row++)
		{
			// Unused rows collapse onto the newest sample.
			int source = Math.min(row, rows - 1);
			int rowAge = age[source];
			double fade = row < rows ? Math.pow(Math.max(0.0, 1.0 - rowAge / (double) life), ribbon.fadePower) : 0.0;
			double width = ribbon.atTip ? (row < rows && strength[source] > 0.05 ? fade : 0.0) : strength[source] * fade;

			// the blade's direction from inner to outer point
			double bx = outer[source][0] - inner[source][0];
			double by = outer[source][1] - inner[source][1];
			double bz = outer[source][2] - inner[source][2];

			double cx;
			double cy;
			double cz;
			double hx;
			double hy;
			double hz;

			if (ribbon.atTip)
			{
				double length = Math.max(1e-6, Math.sqrt(bx * bx + by * by + bz * bz));
				cx = outer[source][0];
				cy = outer[source][1];
				cz = outer[source][2];
				hx = bx / length * width;
				hy = by / length * width;
				hz = bz / length * width;
			}
			else
			{
				cx = (inner[source][0] + outer[source][0]) / 2;
				cy = (inner[source][1] + outer[source][1]) / 2;
				cz = (inner[source][2] + outer[source][2]) / 2;
				hx = bx / 2 * width;
				hy = by / 2 * width;
				hz = bz / 2 * width;
			}

			// motion: drift up, sag down, sway across, shake
			cy += -ribbon.drift * rowAge + ribbon.sag * rowAge * rowAge;

			if (ribbon.waveAmplitude > 0 && width > 0)
			{
				double sway = ribbon.waveAmplitude * Math.sin(rowAge * ribbon.waveSpeed + row * 0.9) * Math.min(1.0, rowAge / 8.0);
				double length = Math.max(1e-6, Math.sqrt(bx * bx + by * by + bz * bz));
				cx += bx / length * sway;
				cy += by / length * sway;
				cz += bz / length * sway;
			}

			if (ribbon.jitter > 0 && row < rows && row > 0 && row < rows - 1)
			{
				cx += (random.nextDouble() * 2 - 1) * ribbon.jitter;
				cy += (random.nextDouble() * 2 - 1) * ribbon.jitter;
				cz += (random.nextDouble() * 2 - 1) * ribbon.jitter;
			}

			cx -= originX;
			cy -= originHeight;
			cz -= originY;

			int v = row * verticesPerRow;

			for (int k = 0; k < across; k++)
			{
				vx[v + k] = (float) (cx + hx * ribbon.across[k]);
				vy[v + k] = (float) (cy + hy * ribbon.across[k]);
				vz[v + k] = (float) (cz + hz * ribbon.across[k]);
			}

			if (ribbon.finRole >= 0)
			{
				double finHeight = (ribbon.atTip ? 3.0 : FIN_HEIGHT) * width;
				vx[v + across] = vx[v + across + 1] = (float) cx;
				vz[v + across] = vz[v + across + 1] = (float) cz;
				vy[v + across] = (float) (cy - finHeight);
				vy[v + across + 1] = (float) (cy + finHeight);
			}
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

	void clear()
	{
		rows = 0;
		object.despawn();
	}

	void reset()
	{
		clear();
		template = null;
		ribbon = null;
	}
}
