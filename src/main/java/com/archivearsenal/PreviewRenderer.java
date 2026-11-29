package com.archivearsenal;

import java.awt.image.BufferedImage;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import net.runelite.api.Model;
import net.runelite.api.Perspective;

/**
 * A small software renderer for the Equipment Stats preview. RuneLite can't add a model to an
 * interface's character, so the plugin draws the character (from the game's own model of the
 * player) and the skinned weapon itself, front-on, with the game's lit vertex colours.
 */
final class PreviewRenderer
{
	private static final int[] PALETTE = buildPalette(0.8);
	private static final double PITCH = Math.toRadians(8);

	private static final class Part
	{
		final Model model;
		final int yaw;

		Part(Model model, int yaw)
		{
			this.model = model;
			this.yaw = yaw;
		}
	}

	private final List<Part> parts = new ArrayList<>();
	private BufferedImage image;
	private int[] pixels;
	private float[] depth;

	void clear()
	{
		parts.clear();
	}

	/**
	 * @param yaw rotation relative to the character, in game units (2048 per turn)
	 */
	void add(Model model, int yaw)
	{
		if (model != null)
		{
			parts.add(new Part(model, yaw & 2047));
		}
	}

	/**
	 * Renders everything added so far, framed on the first model (the character).
	 *
	 * @return a transparent image of the given size, or null if there is nothing to draw
	 */
	BufferedImage render(int width, int height)
	{
		if (parts.isEmpty() || width <= 0 || height <= 0)
		{
			return null;
		}

		if (image == null || image.getWidth() != width || image.getHeight() != height)
		{
			image = new BufferedImage(width, height, BufferedImage.TYPE_INT_ARGB);
			pixels = new int[width * height];
			depth = new float[width * height];
		}

		Arrays.fill(pixels, 0);
		Arrays.fill(depth, Float.MAX_VALUE);

		// frame on the character: its height fills most of the box
		Model body = parts.get(0).model;
		float[] by = body.getVerticesY();
		int count = body.getVerticesCount();

		if (count == 0)
		{
			return null;
		}

		float minY = Float.MAX_VALUE;
		float maxY = -Float.MAX_VALUE;

		for (int i = 0; i < count; i++)
		{
			minY = Math.min(minY, by[i]);
			maxY = Math.max(maxY, by[i]);
		}

		double scale = height * 0.8 / Math.max(1.0, maxY - minY);
		double centreX = width / 2.0;
		double centreY = height / 2.0 - (minY + maxY) / 2.0 * scale;

		List<float[]> translucent = new ArrayList<>();

		for (Part part : parts)
		{
			draw(part, scale, centreX, centreY, width, height, translucent);
		}

		// see-through faces last, furthest first, without writing depth
		translucent.sort((a, b) -> Float.compare(b[9], a[9]));

		for (float[] t : translucent)
		{
			raster(t, width, height, false);
		}

		image.setRGB(0, 0, width, height, pixels, 0, width);
		return image;
	}

	private void draw(Part part, double scale, double centreX, double centreY, int width, int height, List<float[]> translucent)
	{
		Model model = part.model;
		int count = model.getVerticesCount();
		float[] x = model.getVerticesX();
		float[] y = model.getVerticesY();
		float[] z = model.getVerticesZ();
		float[] sx = new float[count];
		float[] sy = new float[count];
		float[] sz = new float[count];

		double sin = Perspective.SINE[part.yaw] / 65536.0;
		double cos = Perspective.COSINE[part.yaw] / 65536.0;
		double ps = Math.sin(PITCH);
		double pc = Math.cos(PITCH);

		for (int i = 0; i < count; i++)
		{
			// the game's own rotation about the vertical axis
			double vx = z[i] * sin + x[i] * cos;
			double vz = z[i] * cos - x[i] * sin;
			// looking slightly down on the character
			double vy = y[i] * pc - vz * ps;
			vz = y[i] * ps + vz * pc;
			sx[i] = (float) (centreX + vx * scale);
			sy[i] = (float) (centreY + vy * scale);
			sz[i] = (float) vz;
		}

		int faces = model.getFaceCount();
		int[] f1 = model.getFaceIndices1();
		int[] f2 = model.getFaceIndices2();
		int[] f3 = model.getFaceIndices3();
		int[] c1 = model.getFaceColors1();
		int[] c2 = model.getFaceColors2();
		int[] c3 = model.getFaceColors3();
		byte[] alpha = model.getFaceTransparencies();

		for (int f = 0; f < faces; f++)
		{
			if (c3[f] == -2)
			{
				continue;
			}

			int a = f1[f];
			int b = f2[f];
			int c = f3[f];
			int ca = PALETTE[c1[f] & 0xffff];
			int cb = c3[f] == -1 ? ca : PALETTE[c2[f] & 0xffff];
			int cc = c3[f] == -1 ? ca : PALETTE[c3[f] & 0xffff];
			int t = alpha == null ? 0 : alpha[f] & 0xff;

			if (t >= 254)
			{
				continue;
			}

			float[] tri = {sx[a], sy[a], sz[a], sx[b], sy[b], sz[b], sx[c], sy[c], sz[c],
				(sz[a] + sz[b] + sz[c]) / 3f, ca, cb, cc, 1f - t / 255f};

			if (t > 0)
			{
				translucent.add(tri);
			}
			else
			{
				raster(tri, width, height, true);
			}
		}
	}

	private void raster(float[] t, int width, int height, boolean opaque)
	{
		float x0 = t[0];
		float y0 = t[1];
		float x1 = t[3];
		float y1 = t[4];
		float x2 = t[6];
		float y2 = t[7];
		float area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);

		if (Math.abs(area) < 1e-4f)
		{
			return;
		}

		int minX = Math.max(0, (int) Math.floor(Math.min(x0, Math.min(x1, x2))));
		int maxX = Math.min(width - 1, (int) Math.ceil(Math.max(x0, Math.max(x1, x2))));
		int minY = Math.max(0, (int) Math.floor(Math.min(y0, Math.min(y1, y2))));
		int maxY = Math.min(height - 1, (int) Math.ceil(Math.max(y0, Math.max(y1, y2))));
		int ca = (int) t[10];
		int cb = (int) t[11];
		int cc = (int) t[12];
		float opacity = t[13];

		for (int py = minY; py <= maxY; py++)
		{
			float fy = py + 0.5f;

			for (int px = minX; px <= maxX; px++)
			{
				float fx = px + 0.5f;
				float w0 = ((x1 - fx) * (y2 - fy) - (x2 - fx) * (y1 - fy)) / area;
				float w1 = ((x2 - fx) * (y0 - fy) - (x0 - fx) * (y2 - fy)) / area;
				float w2 = 1f - w0 - w1;

				if (w0 < 0 || w1 < 0 || w2 < 0)
				{
					continue;
				}

				float d = w0 * t[2] + w1 * t[5] + w2 * t[8];
				int i = py * width + px;

				if (d >= depth[i])
				{
					continue;
				}

				int r = (int) (w0 * (ca >> 16 & 255) + w1 * (cb >> 16 & 255) + w2 * (cc >> 16 & 255));
				int g = (int) (w0 * (ca >> 8 & 255) + w1 * (cb >> 8 & 255) + w2 * (cc >> 8 & 255));
				int b = (int) (w0 * (ca & 255) + w1 * (cb & 255) + w2 * (cc & 255));

				if (opaque)
				{
					depth[i] = d;
					pixels[i] = 0xff000000 | r << 16 | g << 8 | b;
				}
				else
				{
					int under = pixels[i];
					float ua = (under >>> 24) / 255f;
					float outA = opacity + ua * (1 - opacity);

					if (outA <= 0)
					{
						continue;
					}

					int nr = (int) ((r * opacity + (under >> 16 & 255) * ua * (1 - opacity)) / outA);
					int ng = (int) ((g * opacity + (under >> 8 & 255) * ua * (1 - opacity)) / outA);
					int nb = (int) ((b * opacity + (under & 255) * ua * (1 - opacity)) / outA);
					pixels[i] = (int) (outA * 255) << 24 | Math.min(255, nr) << 16 | Math.min(255, ng) << 8 | Math.min(255, nb);
				}
			}
		}
	}

	/**
	 * The game's colour table: packed HSL (6 bits hue, 3 saturation, 7 lightness) to RGB.
	 */
	private static int[] buildPalette(double brightness)
	{
		int[] palette = new int[65536];

		for (int hsl = 0; hsl < 65536; hsl++)
		{
			double hue = (hsl >> 10 & 63) / 64.0 + 0.0078125;
			double saturation = (hsl >> 7 & 7) / 8.0 + 0.0625;
			double lightness = (hsl & 127) / 128.0;
			double r = lightness;
			double g = lightness;
			double b = lightness;

			if (saturation != 0)
			{
				double q = lightness < 0.5 ? lightness * (1 + saturation) : lightness + saturation - lightness * saturation;
				double p = 2 * lightness - q;
				r = hueToRgb(p, q, hue + 1 / 3.0);
				g = hueToRgb(p, q, hue);
				b = hueToRgb(p, q, hue - 1 / 3.0);
			}

			int ri = (int) (Math.pow(r, brightness) * 256);
			int gi = (int) (Math.pow(g, brightness) * 256);
			int bi = (int) (Math.pow(b, brightness) * 256);
			palette[hsl] = Math.min(255, ri) << 16 | Math.min(255, gi) << 8 | Math.min(255, bi);
		}

		return palette;
	}

	private static double hueToRgb(double p, double q, double t)
	{
		if (t < 0)
		{
			t += 1;
		}

		if (t > 1)
		{
			t -= 1;
		}

		if (t < 1 / 6.0)
		{
			return p + (q - p) * 6 * t;
		}

		if (t < 0.5)
		{
			return q;
		}

		if (t < 2 / 3.0)
		{
			return p + (q - p) * (2 / 3.0 - t) * 6;
		}

		return p;
	}
}
