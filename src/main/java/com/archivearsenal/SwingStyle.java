package com.archivearsenal;

/**
 * What each skin leaves in the air when it swings. Most are ribbons laid along the blade's
 * path (built by {@link RipEffect}); smoke is a cloud of puffs ({@link PuffEffect}) and the
 * Dagon'hai's spells are bolts ({@link SpellEffect}).
 *
 * <p>Ribbon colours come from the skin's rip colours: role 0 is the translucent aura colour,
 * role 1 the rim (which cycles through any extra rim colours along the ribbon), role 2 the core.
 */
enum SwingStyle
{
	/** Ocellus: a rip in the void, widest where the blade moved fastest, narrowing shut. */
	RIP(new Ribbon(new double[]{-1.3, -1.0, -0.8, 0.8, 1.0, 1.3},
		new int[][]{{0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 5}}, new int[]{0, 1, 2, 1, 0}, 1, 28)),

	/** The Dagon'hai: fire, water, earth and air bolts cast off the blade's tip in turn. */
	SPELLS(null),

	/** Dreadnoth: a translucent sheet of jelly that sags and droops as it goes. */
	JELLY(new Ribbon(new double[]{-1.2, -1.0, 1.0, 1.2},
		new int[][]{{0, 1}, {1, 2}, {2, 3}}, new int[]{1, 0, 1}, -1, 34)
		.sag(0.05)),

	/** Moia: three ghostly wisps that curl and drift upwards. */
	WISPS(new Ribbon(new double[]{-1.0, -0.8, -0.1, 0.1, 0.8, 1.0},
		new int[][]{{0, 1}, {2, 3}, {4, 5}}, new int[]{0, 1, 0}, -1, 40)
		.drift(1.0).wave(5.0, 0.22)),

	/** Bork: cannon smoke puffing off the blade. */
	SMOKE(null),

	/** Ezekiel: a jagged bolt of lightning crackling along the path of the blade's tip. */
	LIGHTNING(new Ribbon(new double[]{-12.0, -4.0, -1.5, 1.5, 4.0, 12.0},
		new int[][]{{0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 5}}, new int[]{0, 1, 2, 1, 0}, 2, 18)
		.atTip().jitter(7.0).fadePower(1.0));

	private final Ribbon ribbon;

	SwingStyle(Ribbon ribbon)
	{
		this.ribbon = ribbon;
	}

	/**
	 * @return the ribbon's shape and motion, or null for styles that aren't ribbons
	 */
	Ribbon getRibbon()
	{
		return ribbon;
	}

	/**
	 * The cross-section and motion of a swing ribbon.
	 */
	static final class Ribbon
	{
		/** Points across the ribbon: fractions of half the blade's length, or units when at the tip. */
		final double[] across;
		/** Pairs of points that make up the ribbon's strips. */
		final int[][] strips;
		/** Colour role of each strip. */
		final int[] roles;
		/** Colour role of the upright fin that keeps it readable edge-on, or -1 for none. */
		final int finRole;
		/** How long each slice lasts, in client ticks. */
		final int life;
		double fadePower = 0.7;
		/** Rise per tick of age. */
		double drift;
		/** Droop per tick of age, squared. */
		double sag;
		double waveAmplitude;
		double waveSpeed;
		/** Random shake applied every tick. */
		double jitter;
		/** Laid along the blade's tip at a fixed width instead of across the whole blade. */
		boolean atTip;

		Ribbon(double[] across, int[][] strips, int[] roles, int finRole, int life)
		{
			this.across = across;
			this.strips = strips;
			this.roles = roles;
			this.finRole = finRole;
			this.life = life;
		}

		Ribbon drift(double perTick)
		{
			drift = perTick;
			return this;
		}

		Ribbon sag(double perTickSquared)
		{
			sag = perTickSquared;
			return this;
		}

		Ribbon wave(double amplitude, double speed)
		{
			waveAmplitude = amplitude;
			waveSpeed = speed;
			return this;
		}

		Ribbon jitter(double amount)
		{
			jitter = amount;
			return this;
		}

		Ribbon fadePower(double power)
		{
			fadePower = power;
			return this;
		}

		Ribbon atTip()
		{
			atTip = true;
			return this;
		}
	}
}
