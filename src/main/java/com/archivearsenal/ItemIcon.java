package com.archivearsenal;

import java.awt.image.BufferedImage;

/**
 * The custom inventory icon, in the game's own sprite format: 36x32, where a pixel value
 * of 0 is transparent. The outline and drop shadow are added the way the game adds them.
 */
final class ItemIcon
{
	static final int WIDTH = 36;
	static final int HEIGHT = 32;
	static final int SHADOW_COLOUR = 0x302020;

	private static final int OUTLINE_NORMAL = 0x000001;
	private static final int OUTLINE_SELECTED = 0xFFFFFF;

	private final int[] body = new int[WIDTH * HEIGHT];
	private final BufferedImage image;

	/**
	 * @param source a 36x32 image of the item with a transparent background and no outline
	 */
	ItemIcon(BufferedImage source)
	{
		if (source.getWidth() != WIDTH || source.getHeight() != HEIGHT)
		{
			throw new IllegalArgumentException("Item icon must be " + WIDTH + "x" + HEIGHT);
		}

		for (int y = 0; y < HEIGHT; y++)
		{
			for (int x = 0; x < WIDTH; x++)
			{
				int argb = source.getRGB(x, y);

				if ((argb >>> 24) >= 128)
				{
					int rgb = argb & 0xFFFFFF;
					body[y * WIDTH + x] = rgb == 0 ? 1 : rgb;
				}
			}
		}

		int[] pixels = pixels(1);
		image = new BufferedImage(WIDTH, HEIGHT, BufferedImage.TYPE_INT_ARGB);

		for (int i = 0; i < pixels.length; i++)
		{
			if (pixels[i] != 0)
			{
				image.setRGB(i % WIDTH, i / WIDTH, 0xFF000000 | pixels[i]);
			}
		}
	}

	/**
	 * The icon with a normal outline and shadow, for drawing over an item slot.
	 */
	BufferedImage getImage()
	{
		return image;
	}

	/**
	 * @param border 0 for no outline, 1 for the normal dark outline, 2 for the white
	 *               outline of a selected item
	 * @return sprite pixels, 0 meaning transparent
	 */
	int[] pixels(int border)
	{
		int[] out = body.clone();

		if (border > 0)
		{
			int colour = border == 2 ? OUTLINE_SELECTED : OUTLINE_NORMAL;

			for (int y = 0; y < HEIGHT; y++)
			{
				for (int x = 0; x < WIDTH; x++)
				{
					if (body[y * WIDTH + x] == 0
						&& (solid(x - 1, y) || solid(x + 1, y) || solid(x, y - 1) || solid(x, y + 1)))
					{
						out[y * WIDTH + x] = colour;
					}
				}
			}
		}

		int[] shadowed = out.clone();

		for (int y = 1; y < HEIGHT; y++)
		{
			for (int x = 1; x < WIDTH; x++)
			{
				if (out[y * WIDTH + x] == 0 && out[(y - 1) * WIDTH + x - 1] != 0)
				{
					shadowed[y * WIDTH + x] = SHADOW_COLOUR;
				}
			}
		}

		return shadowed;
	}

	private boolean solid(int x, int y)
	{
		return x >= 0 && y >= 0 && x < WIDTH && y < HEIGHT && body[y * WIDTH + x] != 0;
	}
}
