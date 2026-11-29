package com.archivearsenal;

import java.awt.Dimension;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.image.BufferedImage;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayLayer;
import net.runelite.client.ui.overlay.OverlayPosition;

/**
 * Draws the plugin's own character, holding the skinned scythe, on the Equipment Stats screen
 * in place of the game's (which the plugin hides). Filled on the client thread before each frame.
 */
class PreviewOverlay extends Overlay
{
	private BufferedImage image;
	private Rectangle bounds;

	PreviewOverlay()
	{
		setPosition(OverlayPosition.DYNAMIC);
		setLayer(OverlayLayer.ABOVE_WIDGETS);
	}

	void show(BufferedImage image, Rectangle bounds)
	{
		this.image = image;
		this.bounds = bounds;
	}

	@Override
	public Dimension render(Graphics2D graphics)
	{
		BufferedImage shown = image;
		Rectangle at = bounds;

		if (shown != null && at != null)
		{
			graphics.drawImage(shown, at.x, at.y, null);
		}

		return null;
	}
}
