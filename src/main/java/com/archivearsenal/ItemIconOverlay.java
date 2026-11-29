package com.archivearsenal;

import java.awt.Dimension;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.Shape;
import java.util.ArrayList;
import java.util.List;
import net.runelite.client.ui.overlay.Overlay;
import net.runelite.client.ui.overlay.OverlayLayer;
import net.runelite.client.ui.overlay.OverlayPosition;

/**
 * Draws the skins' icons into item slots whose original sprite the plugin has hidden.
 * The slot list is filled on the client thread just before each frame is drawn.
 */
class ItemIconOverlay extends Overlay
{
	/** An item slot to draw into, and the area it may draw in (scrolled lists clip it). */
	static final class Slot
	{
		final Rectangle bounds;
		final Rectangle clip;
		final ItemIcon icon;

		Slot(Rectangle bounds, Rectangle clip, ItemIcon icon)
		{
			this.bounds = bounds;
			this.clip = clip;
			this.icon = icon;
		}
	}

	private final List<Slot> slots = new ArrayList<>();

	ItemIconOverlay()
	{
		setPosition(OverlayPosition.DYNAMIC);
		setLayer(OverlayLayer.ABOVE_WIDGETS);
	}

	List<Slot> getSlots()
	{
		return slots;
	}

	@Override
	public Dimension render(Graphics2D graphics)
	{
		if (slots.isEmpty())
		{
			return null;
		}

		Shape originalClip = graphics.getClip();

		for (Slot slot : slots)
		{
			if (slot.icon == null)
			{
				continue;
			}

			graphics.setClip(slot.clip);
			graphics.drawImage(slot.icon.getImage(), slot.bounds.x, slot.bounds.y, null);
		}

		graphics.setClip(originalClip);
		return null;
	}
}
