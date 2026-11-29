/*
 * The approach used here (hiding the worn weapon, drawing a replacement on a client-side
 * object, and driving it from per-frame motion tracks), along with the pose tracking,
 * frame smoothing and swing trail recolouring, is adapted from the Art of War plugin
 * (https://github.com/senpir/art-of-war), Copyright (c) 2026, senpir,
 * used under the BSD 2-Clause License. See LICENSE.
 */
package com.archivearsenal;

import com.google.gson.Gson;
import com.google.inject.Provides;
import java.awt.Color;
import java.awt.Rectangle;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import javax.inject.Inject;
import net.runelite.api.Animation;
import net.runelite.api.Client;
import net.runelite.api.EquipmentInventorySlot;
import net.runelite.api.GameState;
import net.runelite.api.GraphicsObject;
import net.runelite.api.Item;
import net.runelite.api.ItemContainer;
import net.runelite.api.Model;
import net.runelite.api.Perspective;
import net.runelite.api.Player;
import net.runelite.api.PlayerComposition;
import net.runelite.api.Projectile;
import net.runelite.api.coords.LocalPoint;
import net.runelite.api.events.BeforeRender;
import net.runelite.api.events.ClientTick;
import net.runelite.api.events.GameStateChanged;
import net.runelite.api.events.ItemContainerChanged;
import net.runelite.api.gameval.InterfaceID;
import net.runelite.api.gameval.InventoryID;
import net.runelite.api.widgets.Widget;
import net.runelite.api.widgets.WidgetType;
import net.runelite.api.kit.KitType;
import net.runelite.client.callback.ClientThread;
import net.runelite.client.config.ConfigManager;
import net.runelite.client.eventbus.Subscribe;
import net.runelite.client.events.ConfigChanged;
import net.runelite.client.plugins.Plugin;
import net.runelite.client.plugins.PluginDescriptor;
import net.runelite.client.plugins.PluginManager;
import net.runelite.client.plugins.animsmoothing.AnimationSmoothingPlugin;
import net.runelite.client.ui.overlay.OverlayManager;
import net.runelite.api.RuneLiteObject;
import net.runelite.client.util.ImageUtil;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@PluginDescriptor(
	name = "Archive Arsenal",
	description = "Reskins the Scythe of vitur after the bosses of The Fractured Archive",
	tags = {"scythe", "weapon", "cosmetic", "skin", "reskin", "fractured archive", "ocellus"}
)
public class ArchiveArsenalPlugin extends Plugin
{
	private static final Logger log = LoggerFactory.getLogger(ArchiveArsenalPlugin.class);

	private static final int ITEM_SLOT_WIDTH = 36;
	private static final int ITEM_SLOT_HEIGHT = 32;
	private static final int HIDDEN_OPACITY = 255;
	private static final int SMOOTH_STEPS = 8;
	private static final double NANOS_PER_CLIENT_CYCLE = 20_000_000.0;
	private static final int CLIENT_TICKS_PER_EFFECT_FRAME = 3;
	private static final int RIP_SAMPLE_INTERVAL = 2;

	// The scythe's own swing trail graphics.
	private static final Set<Integer> SCYTHE_TRAIL_GFX_IDS = Set.of(
		478, 506, 1172, 1231, 1232, 1233, 1234, 1235,
		1891, 1892, 1893, 1894, 1895, 1896, 1897, 1898
	);

	private Color[] trailStops = {new Color(214, 190, 255), new Color(96, 40, 200)};

	@Inject
	private ArchiveArsenalConfig config;

	@Inject
	private Gson gson;

	@Inject
	private Client client;

	@Inject
	private ClientThread clientThread;

	@Inject
	private PluginManager pluginManager;

	@Inject
	private OverlayManager overlayManager;

	private ItemIcon scytheIcon;
	private ItemIconOverlay iconOverlay;
	// The weapon currently worn, if Archive Arsenal skins it.
	private Weapon activeWeapon;
	// Item slot widgets whose original sprite is currently hidden under the custom icon.
	private final Map<Widget, Boolean> hiddenSlots = new IdentityHashMap<>();
	private final List<Widget> slotScratch = new ArrayList<>();
	// The Equipment Stats screen draws the player from the same appearance the plugin edits.
	private final PreviewRenderer previewRenderer = new PreviewRenderer();
	private PreviewOverlay previewOverlay;
	private Widget hiddenPreviewWidget;

	private final Random random = new Random();

	private ScytheData data;
	private MeshTemplate scytheTemplate;
	private float[][][] framePositions;   // [effect frame][x, y, z][vertex]
	private float[][] posed;              // scratch: [x, y, z][vertex]
	private boolean buildFailureLogged;

	private FollowerObject scytheObject;
	private MoteEffect motes;
	private RipEffect rip;
	private PuffEffect puffs;
	private SpellEffect spells;

	private boolean targetWeaponEquipped;
	private boolean originalWeaponHidden;

	// What the scythe object is currently showing.
	private int[] lastAppliedTransform;
	private int builtFrame = -1;
	private int[] builtTransform;

	// Which motion track the player is in, for smoothing between its frames.
	private Plugin animationSmoothingPlugin;
	private int[][] trackedAnimation;
	private int trackedAnimationId = -1;
	private int trackedFrame = -1;
	private int trackedStartCycle;
	private boolean trackedLoop;
	private int lastObservedCycle = -1;
	private long lastCycleObservedAt;
	private final Map<Integer, int[]> animationLengths = new HashMap<>();

	private int effectTick;
	private final double[] worldScratch = new double[3];

	@Override
	protected void startUp()
	{
		scytheObject = new FollowerObject(client);
		motes = new MoteEffect(client);
		rip = new RipEffect(client);
		puffs = new PuffEffect(client);
		spells = new SpellEffect(client);
		loadIcons();
		iconOverlay = new ItemIconOverlay();
		overlayManager.add(iconOverlay);
		previewOverlay = new PreviewOverlay();
		overlayManager.add(previewOverlay);
		clientThread.invokeLater(this::syncEquipmentState);
	}

	private void loadIcons()
	{
		String resource = config.skin().getIconResource();
		scytheIcon = resource == null ? null : loadIcon(resource);
	}

	private ItemIcon iconFor(int itemId)
	{
		Weapon weapon = Weapon.forItem(itemId);
		return weapon == Weapon.SCYTHE ? scytheIcon : null;
	}

	/**
	 * Loads the model data and effect colours for the worn weapon's chosen skin. Building the
	 * meshes waits until they are needed.
	 */
	private void loadActiveData()
	{
		if (activeWeapon == null)
		{
			data = null;
			return;
		}

		String resource = config.skin().getModelResource();
		data = resource == null ? null : loadData(resource);

		if (data != null)
		{
			int[] stops = data.trailStops != null && data.trailStops.length >= 2
				? data.trailStops : new int[]{data.trailStart, data.trailEnd};
			trailStops = new Color[stops.length];

			for (int i = 0; i < stops.length; i++)
			{
				trailStops[i] = new Color(stops[i]);
			}
		}
	}

	private ItemIcon loadIcon(String resource)
	{
		try
		{
			BufferedImage image = ImageUtil.loadImageResource(ArchiveArsenalPlugin.class, resource);
			return new ItemIcon(image);
		}
		catch (RuntimeException ex)
		{
			log.error("Archive Arsenal: failed to load the icon {}", resource, ex);
			return null;
		}
	}

	@Override
	protected void shutDown()
	{
		overlayManager.remove(iconOverlay);
		iconOverlay = null;
		overlayManager.remove(previewOverlay);

		clientThread.invokeLater(() ->
		{
			restoreItemSlots();
			scytheIcon = null;
			activeWeapon = null;
			previewOverlay = null;

			if (hiddenPreviewWidget != null)
			{
				hiddenPreviewWidget.setHidden(false);
				hiddenPreviewWidget = null;
			}
			restoreOriginalWeapon();
			scytheObject.despawn();
			motes.reset();
			rip.reset();
			puffs.reset();
			spells.reset();
			targetWeaponEquipped = false;
			originalWeaponHidden = false;
			scytheTemplate = null;
			framePositions = null;
			posed = null;
			data = null;
			lastAppliedTransform = null;
			builtTransform = null;
			builtFrame = -1;
			buildFailureLogged = false;
			clearTrackedAnimation();
			animationLengths.clear();
		});
	}

	@Provides
	ArchiveArsenalConfig provideConfig(ConfigManager configManager)
	{
		return configManager.getConfig(ArchiveArsenalConfig.class);
	}

	// ------------------------------------------------------------------ model

	private ScytheData loadData(String resource)
	{
		try (InputStream in = ArchiveArsenalPlugin.class.getResourceAsStream(resource))
		{
			if (in == null)
			{
				log.error("Archive Arsenal: model not found: {}", resource);
				return null;
			}

			try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8))
			{
				ScytheData loaded = gson.fromJson(reader, ScytheData.class);

				if (loaded == null || !loaded.isValid())
				{
					log.error("Archive Arsenal: model is invalid: {}", resource);
					return null;
				}

				return loaded;
			}
		}
		catch (IOException | RuntimeException ex)
		{
			log.error("Archive Arsenal: failed to load model {}", resource, ex);
			return null;
		}
	}

	/**
	 * Builds the scythe's mesh template on first use. Needs the game cache, so it can only
	 * succeed once logged in.
	 */
	private boolean prepareModel()
	{
		if (scytheTemplate != null)
		{
			return true;
		}

		if (data == null || client.getGameState() != GameState.LOGGED_IN)
		{
			return false;
		}

		int vertexCount = data.vertices.length;
		int faceCount = data.faces.length;
		short[] colours = new short[faceCount];
		byte[] transparency = new byte[faceCount];
		byte[] priorities = data.priorities == null ? null : new byte[faceCount];

		for (int i = 0; i < faceCount; i++)
		{
			int[] entry = data.palette[data.faceColours[i]];
			colours[i] = (short) entry[0];
			transparency[i] = (byte) entry[1];

			if (priorities != null)
			{
				priorities[i] = (byte) Math.max(0, Math.min(9, data.priorities[i]));
			}
		}

		MeshTemplate template = MeshTemplate.create(client, vertexCount, data.faces, colours, transparency,
			config.flipFaces(), config.compatibilityMode(), priorities);

		if (template == null)
		{
			if (!buildFailureLogged)
			{
				log.error("Unable to construct the scythe model ({} vertices, {} faces)", vertexCount, faceCount);
				buildFailureLogged = true;
			}

			return false;
		}

		float[][][] positions = new float[data.frameCount][3][vertexCount];

		for (int frame = 0; frame < data.frameCount; frame++)
		{
			for (int v = 0; v < vertexCount; v++)
			{
				for (int axis = 0; axis < 3; axis++)
				{
					positions[frame][axis][v] = data.vertices[v][axis];
				}
			}

			for (int m = 0; m < data.movingVertices.length; m++)
			{
				int v = data.movingVertices[m];

				for (int axis = 0; axis < 3; axis++)
				{
					positions[frame][axis][v] = data.frames[frame][m][axis];
				}
			}
		}

		scytheTemplate = template;
		framePositions = positions;
		posed = new float[3][vertexCount];
		builtTransform = null;
		builtFrame = -1;

		// The effects are optional: if one cannot be built it simply stays off.
		boolean motesReady = motes.prepare(config.flipFaces(), config.compatibilityMode(), data.moteColours, data.moteRise);
		boolean swingReady = prepareSwing();
		log.info("Archive Arsenal: {} ready ({} vertices, {} faces, motes {}, swing effect {})", data.name,
			vertexCount, faceCount, motesReady ? "ready" : "unavailable", swingReady ? "ready" : "unavailable");
		return true;
	}

	/**
	 * Builds the chosen skin's swing effect: a ribbon, or cannon smoke.
	 */
	private boolean prepareSwing()
	{
		SwingStyle swing = config.skin().getSwing();

		if (swing == null)
		{
			return false;
		}

		if (swing == SwingStyle.SMOKE)
		{
			return puffs.prepare(config.flipFaces(), config.compatibilityMode(), data.ripColours);
		}

		if (swing == SwingStyle.SPELLS)
		{
			return spells.prepare(config.flipFaces(), config.compatibilityMode(), data.ripColours);
		}

		return rip.prepare(config.flipFaces(), config.compatibilityMode(), swing.getRibbon(), data.ripColours);
	}

	private int currentEffectFrame()
	{
		// Compatibility mode rebuilds the whole mesh per pose, so it keeps the idle effect still.
		if (data == null || !config.animateScythe() || config.compatibilityMode())
		{
			return 0;
		}

		return (client.getGameCycle() / CLIENT_TICKS_PER_EFFECT_FRAME) % data.frameCount;
	}

	/**
	 * Poses the scythe for a motion-track row and the current effect frame.
	 */
	private Model buildModel(int[] transform, int frame)
	{
		if (scytheTemplate == null)
		{
			return null;
		}

		double pitch = Math.toRadians(transform[ScytheMotion.PITCH]);
		double roll = Math.toRadians(transform[ScytheMotion.ROLL]);
		double pitchCos = Math.cos(pitch);
		double pitchSin = Math.sin(pitch);
		double rollCos = Math.cos(roll);
		double rollSin = Math.sin(roll);

		float[] sourceX = framePositions[frame][0];
		float[] sourceY = framePositions[frame][1];
		float[] sourceZ = framePositions[frame][2];
		int vertexCount = scytheTemplate.getVertexCount();

		for (int i = 0; i < vertexCount; i++)
		{
			double x = sourceX[i];
			double y = sourceY[i] * pitchCos - sourceZ[i] * pitchSin;
			double z = sourceY[i] * pitchSin + sourceZ[i] * pitchCos;

			posed[0][i] = (float) (x * rollCos - y * rollSin);
			posed[1][i] = (float) (x * rollSin + y * rollCos);
			posed[2][i] = (float) z;
		}

		Model model = scytheTemplate.build(posed[0], posed[1], posed[2]);

		if (model != null)
		{
			double yaw = Math.toRadians(transform[ScytheMotion.YAW]);
			int side = transform[ScytheMotion.SIDE];
			int forward = transform[ScytheMotion.FORWARD];

			model.translate(
				(int) Math.round(side * Math.cos(yaw) - forward * Math.sin(yaw)),
				transform[ScytheMotion.HEIGHT],
				(int) Math.round(forward * Math.cos(yaw) + side * Math.sin(yaw)));
		}

		return model;
	}

	private void applyTransform(int[] transform)
	{
		int frame = currentEffectFrame();

		if (frame != builtFrame || !Arrays.equals(transform, builtTransform))
		{
			Model model = buildModel(transform, frame);

			if (model != null)
			{
				builtFrame = frame;
				builtTransform = transform.clone();

				if (scytheObject.exists())
				{
					scytheObject.setModel(model);
				}
				else
				{
					scytheObject.spawn(model);
				}
			}
		}

		scytheObject.follow((double) transform[ScytheMotion.YAW], true);
	}

	private void applyLastTransform()
	{
		if (lastAppliedTransform == null)
		{
			lastAppliedTransform = activeWeapon != null ? activeWeapon.getMotion().idle[0] : ScytheMotion.IDLE[0];
		}

		applyTransform(lastAppliedTransform);
	}

	// ------------------------------------------------------------------ events

	@Subscribe
	public void onConfigChanged(ConfigChanged event)
	{
		if (!ArchiveArsenalConfig.GROUP.equals(event.getGroup()))
		{
			return;
		}

		clientThread.invokeLater(() ->
		{
			if ("skin".equals(event.getKey()) || "flipFaces".equals(event.getKey()) || "compatibilityMode".equals(event.getKey()))
			{
				// These are baked into the meshes, so rebuild everything.
				restoreOriginalWeapon();
				loadIcons();
				loadActiveData();

				scytheTemplate = null;
				buildFailureLogged = false;
				scytheObject.despawn();
				motes.reset();
				rip.reset();
				puffs.reset();
				spells.reset();
				syncEquipmentState();
			}
			else if ("customIcon".equals(event.getKey()) && !config.customIcon())
			{
				restoreItemSlots();
			}
			else if ("motes".equals(event.getKey()) && !config.motes())
			{
				motes.clear();
			}
			else if ("voidRip".equals(event.getKey()) && !config.voidRip())
			{
				rip.clear();
				puffs.clear();
				spells.clear();
			}
		});
	}

	@Subscribe
	public void onItemContainerChanged(ItemContainerChanged event)
	{
		if (event.getContainerId() == InventoryID.WORN)
		{
			checkEquipment(event.getItemContainer());
		}
	}

	/**
	 * Finds every item slot showing a scythe, hides the game's own sprite there and lists the
	 * slot for the icon overlay. Runs on the client thread right before each frame is drawn.
	 */
	private void updateItemSlots()
	{
		List<ItemIconOverlay.Slot> slots = iconOverlay == null ? null : iconOverlay.getSlots();

		if (slots == null)
		{
			return;
		}

		slots.clear();

		if (scytheIcon == null || !config.customIcon() || client.getGameState() != GameState.LOGGED_IN)
		{
			restoreItemSlots();
			return;
		}

		slotScratch.clear();
		Widget[] roots = client.getWidgetRoots();

		if (roots != null)
		{
			for (Widget root : roots)
			{
				collectItemSlots(root, 0);
			}
		}

		Widget dragged = client.isDraggingWidget() ? client.getDraggedWidget() : null;
		Map<Widget, Boolean> stillHidden = new IdentityHashMap<>();

		for (Widget widget : slotScratch)
		{
			if (widget == dragged)
			{
				continue;
			}

			Rectangle bounds = widget.getBounds();
			Widget parent = widget.getParent();
			Rectangle clip = parent != null ? parent.getBounds() : bounds;

			if (bounds == null || clip == null || !bounds.intersects(clip))
			{
				continue;
			}

			if (widget.getOpacity() != HIDDEN_OPACITY)
			{
				widget.setOpacity(HIDDEN_OPACITY);
			}

			stillHidden.put(widget, Boolean.TRUE);
			slots.add(new ItemIconOverlay.Slot(bounds, clip, iconFor(widget.getItemId())));
		}

		for (Widget widget : hiddenSlots.keySet())
		{
			if (!stillHidden.containsKey(widget))
			{
				widget.setOpacity(0);
			}
		}

		hiddenSlots.clear();
		hiddenSlots.putAll(stillHidden);
	}

	private void collectItemSlots(Widget widget, int depth)
	{
		if (widget == null || depth > 24)
		{
			return;
		}

		int itemId = widget.getItemId();

		if (itemId > 0 && iconFor(itemId) != null
			&& widget.getWidth() == ITEM_SLOT_WIDTH && widget.getHeight() == ITEM_SLOT_HEIGHT
			&& !widget.isHidden())
		{
			slotScratch.add(widget);
		}

		collectChildren(widget.getStaticChildren(), depth);
		collectChildren(widget.getDynamicChildren(), depth);
		collectChildren(widget.getNestedChildren(), depth);
	}

	private void collectChildren(Widget[] children, int depth)
	{
		if (children == null)
		{
			return;
		}

		for (Widget child : children)
		{
			collectItemSlots(child, depth + 1);
		}
	}

	private void restoreItemSlots()
	{
		for (Widget widget : hiddenSlots.keySet())
		{
			widget.setOpacity(0);
		}

		hiddenSlots.clear();

		if (iconOverlay != null)
		{
			iconOverlay.getSlots().clear();
		}
	}

	// ------------------------------------------------------------------ equipment stats preview

	/**
	 * The Equipment Stats screen draws the character from the game's equipment list, which has the
	 * real scythe taken out. So while it is open the plugin hides that character and draws its own:
	 * the player's model with the skinned scythe in hand.
	 */
	private void updateEquipmentPreview()
	{
		if (previewOverlay == null)
		{
			return;
		}

		Widget root = client.getWidget(InterfaceID.Equipment.UNIVERSE);
		Widget modelWidget = root == null || root.isHidden() ? null : findModelWidget(root);
		RuneLiteObject weapon = scytheObject == null ? null : scytheObject.getVisibleObject();
		Player player = client.getLocalPlayer();
		BufferedImage image = null;

		if (modelWidget != null && targetWeaponEquipped && weapon != null && player != null)
		{
			Rectangle bounds = modelWidget.getBounds();
			previewRenderer.clear();
			previewRenderer.add(player.getModel(), 0);
			previewRenderer.add(weapon.getModel(), weapon.getOrientation() - player.getCurrentOrientation());
			image = previewRenderer.render(bounds.width, bounds.height);

			if (image != null)
			{
				modelWidget.setHidden(true);
				hiddenPreviewWidget = modelWidget;
				previewOverlay.show(image, bounds);
				return;
			}
		}

		previewOverlay.show(null, null);

		if (hiddenPreviewWidget != null)
		{
			hiddenPreviewWidget.setHidden(false);
			hiddenPreviewWidget = null;
		}
	}

	/**
	 * @return the largest model on the Equipment Stats screen: its character
	 */
	private static Widget findModelWidget(Widget parent)
	{
		Widget best = null;
		Widget[][] groups = {parent.getStaticChildren(), parent.getDynamicChildren(), parent.getNestedChildren()};

		for (Widget[] group : groups)
		{
			if (group == null)
			{
				continue;
			}

			for (Widget child : group)
			{
				if (child == null)
				{
					continue;
				}

				Widget candidate = child.getType() == WidgetType.MODEL ? child : findModelWidget(child);

				if (candidate != null && (best == null || area(candidate) > area(best)))
				{
					best = candidate;
				}
			}
		}

		return best;
	}

	private static int area(Widget widget)
	{
		return widget.getWidth() * widget.getHeight();
	}

	@Subscribe
	public void onGameStateChanged(GameStateChanged event)
	{
		GameState state = event.getGameState();

		if (state == GameState.LOADING)
		{
			restoreOriginalWeapon();
			scytheObject.despawn();
			motes.clear();
			rip.clear();
			puffs.clear();
			spells.clear();
			clearTrackedAnimation();
			return;
		}

		if (state == GameState.LOGIN_SCREEN || state == GameState.HOPPING)
		{
			restoreOriginalWeapon();
			targetWeaponEquipped = false;
			scytheObject.despawn();
			motes.clear();
			rip.clear();
			puffs.clear();
			spells.clear();
			clearTrackedAnimation();

			if (state == GameState.LOGIN_SCREEN)
			{
				originalWeaponHidden = false;
			}

			return;
		}

		if (state == GameState.LOGGED_IN)
		{
			clientThread.invokeLater(() ->
			{
				restoreOriginalWeapon();
				syncEquipmentState();
			});
		}
	}

	@Subscribe
	public void onBeforeRender(BeforeRender event)
	{
		updateItemSlots();
		updateEquipmentPreview();

		if (!targetWeaponEquipped || !scytheObject.exists() || lastAppliedTransform == null)
		{
			return;
		}

		observeClientCycle();

		if (isAnimationSmoothingEnabled() && trackedAnimation != null)
		{
			double[] smoothed = interpolateCurrentFrame(true);

			if (smoothed != null)
			{
				int[] rounded = new int[6];

				for (int i = 0; i < 6; i++)
				{
					rounded[i] = (int) Math.round(smoothed[i]);
				}

				applyTransform(rounded);
				return;
			}
		}

		scytheObject.follow((double) lastAppliedTransform[ScytheMotion.YAW], true);
	}

	@Subscribe
	public void onClientTick(ClientTick event)
	{
		observeClientCycle();

		if (client.getGameState() != GameState.LOGGED_IN)
		{
			return;
		}

		if (originalWeaponHidden)
		{
			ItemContainer worn = client.getItemContainer(InventoryID.WORN);
			Item weapon = worn == null ? null : worn.getItem(EquipmentInventorySlot.WEAPON.getSlotIdx());

			if (weapon == null || Weapon.forItem(weapon.getId()) != activeWeapon
				|| scytheTemplate == null || !scytheObject.exists())
			{
				restoreOriginalWeapon();
			}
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

		int ground = Perspective.getTileHeight(client, location, client.getPlane());
		effectTick++;

		if (targetWeaponEquipped && !scytheObject.exists() && effectTick % 50 == 0)
		{
			// The model could not be built earlier (for example the cache was not ready); try again.
			syncEquipmentState();
		}

		if (targetWeaponEquipped && scytheObject.exists())
		{
			if (activeWeapon == Weapon.SCYTHE && config.recolourTrail())
			{
				recolourScytheTrails();
			}

			hideOriginalWeapon();

			if (updatePose(player))
			{
				emitEffects(player, location, ground);
			}
		}

		// Effects already in the air keep animating even if the scythe has just been put away.
		motes.tick(location.getX(), ground, location.getY());
		rip.tick(location.getX(), ground, location.getY());
		puffs.tick(location.getX(), ground, location.getY());
		spells.tick(location.getX(), ground, location.getY());
	}

	/**
	 * Matches the scythe to the player's current animation frame.
	 *
	 * @return false if the scythe is hidden because the player is doing something the
	 * motion tracks do not cover
	 */
	private boolean updatePose(Player player)
	{
		WeaponMotion motion = activeWeapon.getMotion();
		int actionAnimation = player.getAnimation();
		int actionFrame = player.getAnimationFrame();

		if (actionAnimation != -1
			&& actionAnimation != motion.attackAnimation
			&& actionAnimation != motion.defendAnimation)
		{
			clearTrackedAnimation();
			scytheObject.setVisible(false);
			return false;
		}

		scytheObject.setVisible(true);

		if (actionAnimation == motion.defendAnimation)
		{
			if (!hasIncomingProjectile(player) && actionFrame >= 0)
			{
				applyFrame(motion.defend, actionFrame, motion.defendAnimation, false);
			}
			else
			{
				applyCurrentPose(player);
			}

			return true;
		}

		if (actionAnimation == motion.attackAnimation && actionFrame >= 0)
		{
			applyFrame(motion.attackFrames(getFrameLengths(motion.attackAnimation)), actionFrame, motion.attackAnimation, false);
			return true;
		}

		applyCurrentPose(player);
		return true;
	}

	private void applyCurrentPose(Player player)
	{
		WeaponMotion motion = activeWeapon.getMotion();
		int poseAnimation = player.getPoseAnimation();
		int poseFrame = player.getPoseAnimationFrame();

		if (poseFrame < 0)
		{
			applyLastTransform();
			return;
		}

		if (poseAnimation == motion.runAnimation || poseAnimation == player.getRunAnimation())
		{
			applyFrame(motion.run, poseFrame, poseAnimation, true);
			return;
		}

		if (poseAnimation == motion.walkAnimation
			|| poseAnimation == player.getWalkAnimation()
			|| poseAnimation == player.getWalkRotateLeft()
			|| poseAnimation == player.getWalkRotateRight()
			|| poseAnimation == player.getWalkRotate180())
		{
			applyFrame(motion.walk, poseFrame, poseAnimation, true);
			return;
		}

		if (poseAnimation == motion.idleAnimation
			|| poseAnimation == player.getIdlePoseAnimation()
			|| poseAnimation == player.getIdleRotateLeft()
			|| poseAnimation == player.getIdleRotateRight())
		{
			applyFrame(motion.idle, poseFrame, poseAnimation, true);
			return;
		}

		applyLastTransform();
	}

	private void applyFrame(int[][] animation, int frame, int animationId, boolean loop)
	{
		int index = Math.max(0, Math.min(frame, animation.length - 1));

		if (trackedAnimation != animation || trackedFrame != index || trackedAnimationId != animationId)
		{
			trackedAnimation = animation;
			trackedFrame = index;
			trackedAnimationId = animationId;
			trackedStartCycle = client.getGameCycle();
			trackedLoop = loop;
		}

		lastAppliedTransform = animation[index];
		applyTransform(lastAppliedTransform);
	}

	private boolean hasIncomingProjectile(Player player)
	{
		for (Projectile projectile : client.getProjectiles())
		{
			if (projectile.getRemainingCycles() <= 0)
			{
				continue;
			}

			if (projectile.getTargetActor() == player)
			{
				return true;
			}

			if (projectile.getTargetActor() == null
				&& projectile.getTargetPoint() != null
				&& projectile.getTargetPoint().equals(player.getWorldLocation()))
			{
				return true;
			}
		}

		return false;
	}

	// ------------------------------------------------------------------ effects

	/**
	 * Sheds motes from the blade and, during a swing, feeds the skin's swing effect.
	 */
	private void emitEffects(Player player, LocalPoint location, int ground)
	{
		if (data == null || lastAppliedTransform == null)
		{
			return;
		}

		boolean attacking = player.getAnimation() == activeWeapon.getMotion().attackAnimation;
		boolean wantMotes = config.motes() && effectTick % (attacking ? 2 : 6) == 0;
		boolean wantRip = activeWeapon == Weapon.SCYTHE && config.voidRip() && attacking
			&& effectTick % RIP_SAMPLE_INTERVAL == 0;

		if (!wantMotes && !wantRip)
		{
			return;
		}

		// Effects always follow the smoothed motion, so the rip is a curve and not a few
		// straight jumps between animation frames.
		double[] transform = interpolateCurrentFrame(false);

		if (transform == null)
		{
			transform = new double[6];

			for (int i = 0; i < 6; i++)
			{
				transform[i] = lastAppliedTransform[i];
			}
		}

		int orientation = player.getCurrentOrientation();

		if (wantMotes)
		{
			int[] spawn = data.moteSpawns[random.nextInt(data.moteSpawns.length)];
			double[] world = toWorld(transform, orientation, spawn, location, ground);
			motes.spawn(world[0], world[1], world[2], attacking ? 35 : 60 + random.nextInt(30));
		}

		if (wantRip)
		{
			double[] inner = toWorld(transform, orientation, data.ripInner, location, ground).clone();
			double[] outer = toWorld(transform, orientation, data.ripOuter, location, ground);
			if (config.skin().getSwing() == SwingStyle.SMOKE)
			{
				puffs.sample(inner, outer);
			}
			else if (config.skin().getSwing() == SwingStyle.SPELLS)
			{
				spells.sample(inner, outer);
			}
			else
			{
				rip.sample(inner, outer);
			}
		}
	}

	/**
	 * @return {scene-local x, absolute height, scene-local y} in a shared scratch array
	 */
	private double[] toWorld(double[] transform, int orientation, int[] point, LocalPoint location, int ground)
	{
		ScytheMotion.modelToWorld(transform, orientation, point[0], point[1], point[2], worldScratch);
		worldScratch[0] += location.getX();
		worldScratch[1] += ground;
		worldScratch[2] += location.getY();
		return worldScratch;
	}

	private void recolourScytheTrails()
	{
		for (GraphicsObject graphicsObject : client.getTopLevelWorldView().getGraphicsObjects())
		{
			if (SCYTHE_TRAIL_GFX_IDS.contains(graphicsObject.getId()))
			{
				recolourTrailGradient(graphicsObject.getModel());
			}
		}
	}

	/**
	 * Paints a trail model with a gradient that runs around its arc.
	 */
	private void recolourTrailGradient(Model model)
	{
		if (model == null)
		{
			return;
		}

		int faceCount = model.getFaceCount();

		if (faceCount <= 0)
		{
			return;
		}

		float[] verticesX = model.getVerticesX();
		float[] verticesZ = model.getVerticesZ();
		int[] indices1 = model.getFaceIndices1();
		int[] indices2 = model.getFaceIndices2();
		int[] indices3 = model.getFaceIndices3();
		int[] colours1 = model.getFaceColors1();
		int[] colours2 = model.getFaceColors2();
		int[] colours3 = model.getFaceColors3();

		double[] angles = new double[faceCount];
		double sumSin = 0.0;
		double sumCos = 0.0;

		for (int i = 0; i < faceCount; i++)
		{
			int a = indices1[i];
			int b = indices2[i];
			int c = indices3[i];
			double x = (verticesX[a] + verticesX[b] + verticesX[c]) / 3.0;
			double z = (verticesZ[a] + verticesZ[b] + verticesZ[c]) / 3.0;
			double angle = Math.atan2(z, x);

			angles[i] = angle;
			sumSin += Math.sin(angle);
			sumCos += Math.cos(angle);
		}

		double meanAngle = Math.atan2(sumSin, sumCos);
		double min = Double.POSITIVE_INFINITY;
		double max = Double.NEGATIVE_INFINITY;

		for (int i = 0; i < faceCount; i++)
		{
			angles[i] = normalizeAngle(angles[i] - meanAngle);
			min = Math.min(min, angles[i]);
			max = Math.max(max, angles[i]);
		}

		double range = max - min;

		for (int i = 0; i < faceCount; i++)
		{
			double amount = range < 0.0001
				? (faceCount == 1 ? 0.0 : (double) i / (faceCount - 1))
				: (angles[i] - min) / range;

			int packed = colourToHsl(gradient(trailStops, amount));
			colours1[i] = packed;
			colours2[i] = packed;
			colours3[i] = packed;
		}
	}

	private static double normalizeAngle(double angle)
	{
		while (angle <= -Math.PI)
		{
			angle += Math.PI * 2.0;
		}

		while (angle > Math.PI)
		{
			angle -= Math.PI * 2.0;
		}

		return angle;
	}

	private static Color gradient(Color[] stops, double amount)
	{
		if (stops.length == 1)
		{
			return stops[0];
		}

		double position = Math.max(0.0, Math.min(1.0, amount)) * (stops.length - 1);
		int index = Math.min(stops.length - 2, (int) position);
		return blend(stops[index], stops[index + 1], position - index);
	}

	private static Color blend(Color start, Color end, double amount)
	{
		double t = Math.max(0.0, Math.min(1.0, amount));

		return new Color(
			(int) Math.round(start.getRed() + (end.getRed() - start.getRed()) * t),
			(int) Math.round(start.getGreen() + (end.getGreen() - start.getGreen()) * t),
			(int) Math.round(start.getBlue() + (end.getBlue() - start.getBlue()) * t));
	}

	private static int colourToHsl(Color color)
	{
		float[] hsb = Color.RGBtoHSB(color.getRed(), color.getGreen(), color.getBlue(), null);
		hsb[2] -= Math.min(hsb[1], hsb[2] / 2.0f);

		int hue = (int) (hsb[0] * 63);
		int saturation = (int) (hsb[1] * 7);
		int brightness = (int) (hsb[2] * 127);

		return (hue << 10) + (saturation << 7) + brightness;
	}

	// ------------------------------------------------------------------ smoothing

	private void clearTrackedAnimation()
	{
		trackedAnimation = null;
		trackedAnimationId = -1;
		trackedFrame = -1;
	}

	private void observeClientCycle()
	{
		int cycle = client.getGameCycle();

		if (cycle != lastObservedCycle)
		{
			lastObservedCycle = cycle;
			lastCycleObservedAt = System.nanoTime();
		}
	}

	private boolean isAnimationSmoothingEnabled()
	{
		if (animationSmoothingPlugin == null)
		{
			for (Plugin plugin : pluginManager.getPlugins())
			{
				if (plugin instanceof AnimationSmoothingPlugin)
				{
					animationSmoothingPlugin = plugin;
					break;
				}
			}
		}

		return animationSmoothingPlugin != null && pluginManager.isPluginActive(animationSmoothingPlugin);
	}

	private int[] getFrameLengths(int animationId)
	{
		if (!animationLengths.containsKey(animationId))
		{
			Animation animation = client.loadAnimation(animationId);
			animationLengths.put(animationId, animation == null ? null : animation.getFrameLengths());
		}

		return animationLengths.get(animationId);
	}

	/**
	 * Where the scythe is between the current motion-track frame and the next.
	 *
	 * @param stepped snap to a few steps per frame, which limits how often the scythe model
	 *                has to be rebuilt
	 */
	private double[] interpolateCurrentFrame(boolean stepped)
	{
		if (trackedAnimation == null || trackedFrame < 0)
		{
			return null;
		}

		int[][] animation = trackedAnimation;
		int nextFrame = trackedFrame + 1;

		if (nextFrame >= animation.length)
		{
			nextFrame = trackedLoop ? 0 : trackedFrame;
		}

		int duration = 1;
		int[] lengths = getFrameLengths(trackedAnimationId);

		if (lengths != null && trackedFrame < lengths.length)
		{
			duration = Math.max(1, lengths[trackedFrame]);
		}

		double inCycle = Math.max(0.0, Math.min(1.0,
			(System.nanoTime() - lastCycleObservedAt) / NANOS_PER_CLIENT_CYCLE));
		double elapsed = Math.max(0.0, client.getGameCycle() - trackedStartCycle + inCycle);
		double t = Math.min(1.0, elapsed / duration);

		if (stepped)
		{
			t = Math.round(t * SMOOTH_STEPS) / (double) SMOOTH_STEPS;
		}

		return ScytheMotion.lerp(animation[trackedFrame], animation[nextFrame], t);
	}

	// ------------------------------------------------------------------ equipment

	private void syncEquipmentState()
	{
		checkEquipment(client.getItemContainer(InventoryID.WORN));
	}

	private void checkEquipment(ItemContainer equipment)
	{
		if (equipment == null)
		{
			return;
		}

		Item weapon = equipment.getItem(EquipmentInventorySlot.WEAPON.getSlotIdx());
		Weapon worn = weapon == null ? null : Weapon.forItem(weapon.getId());

		if (worn == null)
		{
			restoreOriginalWeapon();
			targetWeaponEquipped = false;
			scytheObject.despawn();
			clearTrackedAnimation();
			return;
		}

		if (worn != activeWeapon)
		{
			// Switched between weapons: the other weapon's model, pose and effects no longer apply.
			restoreOriginalWeapon();
			activeWeapon = worn;
			scytheTemplate = null;
			buildFailureLogged = false;
			builtTransform = null;
			lastAppliedTransform = null;
			scytheObject.despawn();
			motes.reset();
			rip.reset();
			puffs.reset();
			spells.reset();
			clearTrackedAnimation();
			loadActiveData();
		}

		targetWeaponEquipped = true;

		if (!prepareModel())
		{
			// No replacement to show, so leave the real scythe visible.
			restoreOriginalWeapon();
			scytheObject.despawn();
			return;
		}

		if (!scytheObject.exists())
		{
			builtTransform = null;
			applyLastTransform();
			scytheObject.setVisible(true);
		}

		if (!scytheObject.exists())
		{
			// The replacement could not be drawn, so never leave the player empty-handed.
			if (!buildFailureLogged)
			{
				log.error("Archive Arsenal: the {} model could not be built; showing the normal weapon", activeWeapon);
				buildFailureLogged = true;
			}

			restoreOriginalWeapon();
			return;
		}

		hideOriginalWeapon();
	}

	private void hideOriginalWeapon()
	{
		if (scytheTemplate == null || client.getGameState() != GameState.LOGGED_IN)
		{
			return;
		}

		ItemContainer worn = client.getItemContainer(InventoryID.WORN);
		Item wornWeapon = worn == null ? null : worn.getItem(EquipmentInventorySlot.WEAPON.getSlotIdx());

		if (wornWeapon == null || Weapon.forItem(wornWeapon.getId()) == null)
		{
			return;
		}

		Player player = client.getLocalPlayer();
		PlayerComposition composition = player == null ? null : player.getPlayerComposition();

		if (composition == null)
		{
			return;
		}

		int[] equipmentIds = composition.getEquipmentIds();
		int weaponIndex = KitType.WEAPON.getIndex();

		if (equipmentIds == null || weaponIndex < 0 || weaponIndex >= equipmentIds.length)
		{
			return;
		}

		if (equipmentIds[weaponIndex] == PlayerComposition.ITEM_OFFSET + wornWeapon.getId())
		{
			equipmentIds[weaponIndex] = 0;
			composition.setHash();
			originalWeaponHidden = true;
		}
	}

	private void restoreOriginalWeapon()
	{
		if (!originalWeaponHidden)
		{
			return;
		}

		ItemContainer equipment = client.getItemContainer(InventoryID.WORN);
		Player player = client.getLocalPlayer();
		PlayerComposition composition = player == null ? null : player.getPlayerComposition();

		if (equipment == null || composition == null)
		{
			return;
		}

		int[] equipmentIds = composition.getEquipmentIds();
		int weaponIndex = KitType.WEAPON.getIndex();

		if (equipmentIds == null || weaponIndex < 0 || weaponIndex >= equipmentIds.length)
		{
			return;
		}

		Item weapon = equipment.getItem(EquipmentInventorySlot.WEAPON.getSlotIdx());

		if (equipmentIds[weaponIndex] == 0 && weapon == null)
		{
			if (client.getGameState() == GameState.LOGGED_IN && !targetWeaponEquipped)
			{
				originalWeaponHidden = false;
			}

			return;
		}

		if (equipmentIds[weaponIndex] == 0)
		{
			equipmentIds[weaponIndex] = PlayerComposition.ITEM_OFFSET + weapon.getId();
			composition.setHash();
		}

		originalWeaponHidden = false;
	}
}
